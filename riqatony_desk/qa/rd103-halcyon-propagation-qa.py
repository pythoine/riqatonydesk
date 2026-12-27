#!/usr/bin/env python3
"""RD-3: precise Halcyon propagation and predecessor-integrity gate.

Exercise the production methods with Qt-free substitutes. This is static / model
validation only, NOT a claim of native Qt visual or live theme acceptance.
"""
from __future__ import annotations
import ast
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace, ModuleType

PKG=Path(__file__).resolve().parents[1]
ROOT=PKG.parent
sha=lambda data: hashlib.sha256(data).hexdigest()
fixture=json.loads((PKG/'qa/rd103-predecessor-integrity.json').read_text())
assert fixture['expected_version']=='1.0.3'
for rel,expected in fixture['protected_sha256'].items():
    path=ROOT/rel
    assert path.is_file() and sha(path.read_bytes())==expected, f'Unapproved change to predecessor: {rel}'
assert sha((PKG/'rtf_codec.py').read_bytes())==fixture['frozen_codec_sha256'], 'RTF codec modified'
assert sha((PKG/'rich_text_support.py').read_bytes())==fixture['frozen_support_sha256'], 'RTF support modified'
actual={p.relative_to(ROOT).as_posix() for p in ROOT.rglob('*')
    if p.is_file() and '__pycache__' not in p.parts and p.suffix not in ('.pyc','.pyo')
    and not (len(p.relative_to(ROOT).parts)>=2 and p.relative_to(ROOT).parts[:2] in [('riqatony_desk','build'),('riqatony_desk','dist')])}
expected=set(fixture['protected_sha256'])|set(fixture['allowed_changed'])|set(fixture['allowed_added'])
assert actual==expected, f'Added/removed outside R-04 scope: {sorted(actual-expected)[:8]}, {sorted(expected-actual)[:8]}'
for rel, methods in fixture['untouched_methods'].items():
    tree=ast.parse((ROOT/rel).read_text())
    found={f'{klass.name}.{node.name}':sha(ast.dump(node,include_attributes=False).encode())
      for klass in tree.body if isinstance(klass,ast.ClassDef)
      for node in klass.body if isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef))}
    for name,expected_hash in methods.items():
        assert found.get(name)==expected_hash, f'Unrelated production method changed: {rel}:{name}'
assert (ROOT/'README.md').read_text()==(PKG/'qa/github-readme-authority.txt').read_text().replace(
    'Current release: **1.0.0-x19.5**','Current release: **1.0.3**').replace(
    '<p align="center">\n\nCurrent source edition: RiqatonyDesk 1.0.0-x19.5.\n','<p align="center">\n',1), 'Root README modified outside version'

# Import production method bodies without loading PyQt6. This executes exact
# Python implementations, with Qt absent by design.
def methods_as_class(path,name,selected,globals_extra=None):
    tree=ast.parse(path.read_text()); klass=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name==name)
    subset=[n for n in klass.body if isinstance(n,ast.FunctionDef) and n.name in selected]
    assert len(subset)==len(selected),(name,selected,len(subset))
    definition=ast.ClassDef(name=name,bases=[],keywords=[],decorator_list=[],body=subset)
    namespace=dict(globals_extra or {})
    exec(compile(ast.fix_missing_locations(ast.Module(body=[definition],type_ignores=[])),str(path),'exec'),namespace)
    return namespace[name]

class Surface:
    def __init__(self):
        self.appimage_icon_set='new'
        self.appimage_icon_set_override='temporary'
        self.appimage_theme='system'
        self.appimage_theme_available=True
        self.refreshes=0
        self.preferences=0
    def refresh_portable_icons(self):self.refreshes+=1
    def apply_preferences(self):self.preferences+=1

Page=methods_as_class(PKG/'widgets/editor_page.py','EditorPage',
  {'set_editor_icon_set','_apply_managed_preferences'})

class Config:
    def __init__(self,icon_set='new'):self.data={'editor_icon_set':icon_set,'app_theme':'system'}
    def get(self,key,default=None):return self.data.get(key,default)
    def set(self,key,val,save=False):self.data[key]=val;self.saved=bool(save)

class ManagedPage(Page):
    def __init__(self,icon='new'):
        self._surface=Surface();self.config=Config(icon);self.status_calls=0;self.theme_calls=0
        self._status_visible=True
        self.dirty=False;self.undo=1;self.cursor_position=42;self.canvas_light=False
    def set_status_visible(self,val):self.status_calls+=1
    def apply_theme(self):self.theme_calls+=1;self._surface.refresh_portable_icons()

families={'new':'ribbon-icons','classic':'ribbon-icons-classic',
          'original':'ribbon-icons-original','aero':'ribbon-icons-aero'}
for key in families:
    page=ManagedPage()
    page.set_editor_icon_set(key)
    assert page._surface.appimage_icon_set==key, f'Selected family discarded: {key}'
    assert page._surface.appimage_icon_set_override is None
    assert page._surface.refreshes==1
    assert (page.dirty,page.undo,page.cursor_position,page.canvas_light)==(False,1,42,False)
    fresh=ManagedPage(key)
    fresh._apply_managed_preferences()
    assert fresh._surface.appimage_icon_set==key,f'Managed startup rejected: {key}'
    assert fresh._surface.appimage_theme=='system'
    assert (fresh._surface.preferences,fresh.status_calls,fresh.theme_calls)==(1,1,1)
    assert (fresh.dirty,fresh.undo,fresh.cursor_position,fresh.canvas_light)==(False,1,42,False)

class FakeAction:
    def __init__(self):self.checked=False
    def setChecked(self,value):self.checked=bool(value)
    def blockSignals(self,_):pass

class FakeApp:
    def __init__(self):self.properties={}
    def setProperty(self,key,val):self.properties[key]=val
class FakeQApplication:
    app=FakeApp()
    @classmethod
    def instance(cls):return cls.app

Shell=methods_as_class(PKG/'widgets/main_window.py','MainWindow',{'_set_icon_set'},
                       {'QApplication':FakeQApplication,'EditorPage':ManagedPage})
class ShellHost(Shell):
    def __init__(self,pages):
        self.config=Config()
        self.icon_actions={f:FakeAction() for f in families}
        self.icon_refreshes=0
        self.editor_manager=SimpleNamespace(dashboard=SimpleNamespace(refresh_theme=lambda:None),
                                            _folder_pages={})
        self.states=[(f'/docs/{n}.rtf',SimpleNamespace(editor_page=p)) for n,p in enumerate(pages)]
    def _refresh_action_icons(self):self.icon_refreshes+=1

pages=[ManagedPage('new'),ManagedPage('classic'),ManagedPage('original')]
shell=ShellHost(pages)
shell._set_icon_set('aero')
assert shell.config.get('editor_icon_set')=='aero' and shell.config.saved
assert FakeQApplication.app.properties['riqatony_desk_icon_set']=='aero'
assert shell.icon_refreshes==1
assert all(action.checked==(key=='aero') for key,action in shell.icon_actions.items())
assert all(p._surface.appimage_icon_set=='aero' and p._surface.refreshes==1 for p in pages)
new_page=ManagedPage(shell.config.get('editor_icon_set'))
new_page._apply_managed_preferences()
assert new_page._surface.appimage_icon_set=='aero'

# Persistent config is exercised with the actual dependency-light ConfigService.
sys.path.insert(0,str(ROOT))
from riqatony_desk.services.config_service import ConfigService
with tempfile.TemporaryDirectory() as folder:
    path=Path(folder)/'config.json'
    config=ConfigService(path)
    config.set('editor_icon_set','aero',save=True)
    config.set('show_sidebar',False,save=True)
    config.set('sidebar_position','right',save=True)
    saved=ConfigService(path)
    assert saved.get('editor_icon_set')=='aero'
    assert saved.get('show_sidebar') is False and saved.get('sidebar_position')=='right'
    reopened=ManagedPage(saved.get('editor_icon_set'));reopened._apply_managed_preferences()
    assert reopened._surface.appimage_icon_set=='aero'

# Existing embedded command: no KeyError and correct feedback for all four labels.
Appearance=methods_as_class(PKG/'widgets/editor_commands_appearance.py',
                             'EditorCommandsAppearanceMixin',
                             {'set_appimage_icon_set','custom_icon_variant',
                              'effective_appimage_icon_set','custom_icon'},
                             {'os':os})
class AppearanceHost(Appearance):
    def __init__(self):
        self.appimage_theme_available=True
        self.appimage_theme='system';self.appimage_icon_set='new'
        self.appimage_icon_set_override='ignored'
        self.appimage_icon_actions={k:FakeAction() for k in families}
        self.refreshed=0;self.saved=0;self.messages=[]
    def refresh_portable_icons(self):self.refreshed+=1
    def save_preferences(self):self.saved+=1
    def _show_status_message(self,message,timeout):self.messages.append((message,timeout))
    def effective_appimage_theme(self):return self.appimage_theme
host=AppearanceHost()
for key,label in [('new','Harmony'),('classic','Humility'),('original','Heritage'),('aero','Halcyon')]:
    host.set_appimage_icon_set(key)
    assert host.appimage_icon_set==key and host.appimage_icon_set_override is None
    assert host.messages[-1]==(f'Riqa icons: {label}.',4000),key
    assert all(act.checked==(name==key) for name,act in host.appimage_icon_actions.items())
assert host.refreshed==host.saved==4

# Exercise actual icon-family and light/dark resource resolution without Qt images.
import types
scheme_holder={'current':'light'}
module=ModuleType('riqatony_desk.widgets.theme')
module.effective_scheme=lambda _value:scheme_holder['current']
previous=sys.modules.get(module.__name__)
sys.modules[module.__name__]=module
class FakeIcon:
    def __init__(self,path=None):self.path=path
original_globals=Appearance.custom_icon.__globals__
original_globals.update({'QIcon':FakeIcon,
    'resource_path':lambda *parts:str(PKG/'assets'/Path(*parts))})
try:
    for family, directory in families.items():
        host.appimage_icon_set=family
        for mode in ('light','dark','system'):
            host.appimage_theme=mode
            for host_scheme in ('light','dark'):
                scheme_holder['current']=host_scheme
                expected_variant=host_scheme if mode=='system' else mode
                icon=host.custom_icon('app-icons')
                assert Path(icon.path)==PKG/'assets'/directory/expected_variant/'app-icons.png',(family,mode,host_scheme,icon.path)
                assert Path(icon.path).is_file()
                assert host.appimage_icon_set==family
finally:
    if previous is None:sys.modules.pop(module.__name__,None)
    else:sys.modules[module.__name__]=previous

# All eight icon directories, including Halcyon, are byte-preserved by the
# predecessor SHA fixture. Check their internal light/dark filename parity too.
for directory in families.values():
    light={p.name for p in (PKG/'assets'/directory/'light').glob('*.png')}
    dark={p.name for p in (PKG/'assets'/directory/'dark').glob('*.png')}
    assert light==dark and len(light)==144,(directory,len(light),len(dark))
print(f'PASS RD-3 Halcyon propagation, managed preference persistence, shell forwarding, '
      f'four-family variant resolution, frozen codec and {len(fixture["protected_sha256"])} protected files '
      f'({sum(map(len,fixture["untouched_methods"].values()))} untouched methods); native Qt not tested')
