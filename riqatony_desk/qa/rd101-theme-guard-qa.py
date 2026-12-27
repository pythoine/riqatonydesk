#!/usr/bin/env python3
"""RiqatonyDesk RD-1: frozen source, theme/UI contracts and Qt-like signal tests.

Qt-like doubles are intentionally NOT a substitute for native Qt/OS testing.
"""
from __future__ import annotations

import ast
import hashlib
import importlib.util
import json
import pathlib
import sys
import types
from enum import Enum

PKG = pathlib.Path(__file__).resolve().parents[1]
ROOT = PKG.parent
QA = PKG / "qa"
fixture = json.loads((QA / "rd101-predecessor-integrity.json").read_text())
sha = lambda data: hashlib.sha256(data).hexdigest()
protected = fixture['protected_sha256']
for name, digest in protected.items():
    path = ROOT / name
    assert path.is_file(), f"Removed protected predecessor file: {name}"
    assert sha(path.read_bytes()) == digest, f"Unexpected change to protected predecessor: {name}"
assert sha((PKG/'rtf_codec.py').read_bytes()) == fixture['frozen_codec_sha256']
assert sha((PKG/'rich_text_support.py').read_bytes()) == fixture['frozen_support_sha256']
all_files = {
    p.relative_to(ROOT).as_posix() for p in ROOT.rglob('*')
    if p.is_file() and '__pycache__' not in p.parts and p.suffix not in ('.pyc','.pyo')
}
assert all_files == (set(protected) | set(fixture['approved_changed']) |
                     set(fixture['approved_added'])), (sorted(all_files - set(protected) - set(fixture['approved_changed']) - set(fixture['approved_added']))[:10])
assert (ROOT / 'README.md').read_bytes() == (
    (QA/'github-readme-authority.txt').read_text().replace(
        'Current release: **1.0.0-x19.5**', 'Current release: **1.0.1**'
    ).replace('<p align="center">\n\nCurrent source edition: RiqatonyDesk 1.0.0-x19.5.\n',
              '<p align="center">\n',1)
).encode()

main = (PKG/'widgets/main_window.py').read_text()
editor = (PKG/'widgets/editor_commands_appearance.py').read_text()
theme_source = (PKG/'widgets/theme.py').read_text()
guard_source = (PKG/'widgets/appearance_theme_guard.py').read_text()
assert 'AppearanceThemeGuard(self)' in main
assert 'guard.shutdown()' in main
assert 'self._reapply_live_theme()' in main
assert 'state.editor_page.set_editor_app_theme(theme)' in main
assert 'state.editor_page.apply_theme()' in main
assert 'self.shell_ribbon.refresh_theme()' in main
assert 'self.editor_manager.dashboard.refresh_theme()' in main
assert 'folder_page.refresh_theme()' in main
assert 'from riqatony_desk.widgets.theme import effective_scheme' in editor
assert 'return effective_scheme(selected)' in editor
assert 'AppsUseLightTheme' in theme_source and 'hints.unsetColorScheme()' in theme_source
assert 'colorSchemeChanged.connect(self._system_scheme_changed)' in guard_source
assert 'application.aboutToQuit' not in guard_source # app is the local variable
assert 'app.aboutToQuit.connect(self.shutdown)' in guard_source
assert 'app.aboutToQuit.disconnect(self.shutdown)' in guard_source
assert 'app.removeEventFilter(self)' in guard_source
assert 'self._timer.stop()' in guard_source

# Protect the untouched explicit Light/Dark palette bodies: their assignments
# must remain AST-identical to the predecessor, except the System prelude.
# Protect all unrelated MainWindow and editor appearance methods by comparing
# stable AST digests of the baseline stored in the dedicated fixture.
method_hashes = json.loads((QA/'rd101-predecessor-methods.json').read_text())
for rel, methods in method_hashes.items():
    tree=ast.parse((PKG/rel).read_text())
    actual={n.name:sha(ast.dump(n,include_attributes=False).encode())
            for klass in tree.body if isinstance(klass,ast.ClassDef)
            for n in klass.body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))}
    for name, expected in methods.items():
        assert actual.get(name)==expected, f"Unexpected unrelated method change: {rel}:{name}"

# Use actual production modules with headless Qt-like test doubles.
class Colour:
    def __init__(self, text='#eeeeee'):
        self._value=str(text).lower()
    def name(self): return self._value
    def lightness(self):
        h=self._value.lstrip('#')
        if len(h)==6:
            a=[int(h[i:i+2],16) for i in (0,2,4)]
            return (max(a)+min(a))//2
        return 220
class Palette:
    class ColorRole:
        Window='window'; Base='base'; Button='button'; WindowText='windowtext'
        AlternateBase='alternate'; ToolTipBase='tipbase'; ToolTipText='tiptext'
        Text='text'; ButtonText='buttontext'; Highlight='highlight'; HighlightedText='highlighted'
        PlaceholderText='placeholder'; Light='light'; Midlight='midlight'; Mid='mid'
        Dark='dark'; Shadow='shadow'; Link='link'; LinkVisited='visited'
    def __init__(self): self.colors={self.ColorRole.Window:Colour('#dddddd'),self.ColorRole.Base:Colour('#ffffff')}
    def setColor(self,role,colour):self.colors[role]=colour
    def color(self,role):return self.colors.get(role,Colour())
class Signal:
    def __init__(self):self.callbacks=[]
    def connect(self,callback):self.callbacks.append(callback)
    def disconnect(self,callback):self.callbacks.remove(callback)
    def emit(self,*args):
        for callback in tuple(self.callbacks): callback(*args)
class Timer:
    def __init__(self,parent):self.timeout=Signal();self.pending=False;self.starts=0
    def setSingleShot(self, value):pass
    def setInterval(self, value):pass
    def start(self):self.pending=True;self.starts+=1
    def stop(self):self.pending=False
    def flush(self):
        if self.pending:self.pending=False;self.timeout.emit()
class Object:
    def __init__(self,parent):pass
class QEventStub:
    class Type:
        PaletteChange='PaletteChange'; ApplicationPaletteChange='ApplicationPaletteChange'; StyleChange='StyleChange'
class Hints:
    def __init__(self):self.scheme='Light';self.colorSchemeChanged=Signal()
    def colorScheme(self):return self.scheme
    def setColorScheme(self,value):
        if self.scheme!=value:
            self.scheme=value;self.colorSchemeChanged.emit(value)
    def unsetColorScheme(self):self.setColorScheme('Unknown')
class App:
    current=None
    @staticmethod
    def instance():return App.current
    def __init__(self):
        App.current=self;self._palette=Palette();self.hints=Hints();self.aboutToQuit=Signal();self.filters=[];self.style_obj=object()
    def styleHints(self):return self.hints
    def style(self):return self
    def standardPalette(self):return Palette()
    def palette(self):return self._palette
    def setPalette(self,value):self._palette=value
    def setStyleSheet(self, value):self.sheet=value
    def installEventFilter(self,f):self.filters.append(f)
    def removeEventFilter(self,f):self.filters.remove(f)
class QtStub:
    class ColorScheme:
        Dark='Dark';Light='Light'

pyqt=types.ModuleType('PyQt6'); qtcore=types.ModuleType('PyQt6.QtCore');qtgui=types.ModuleType('PyQt6.QtGui');qtwidgets=types.ModuleType('PyQt6.QtWidgets')
qtcore.Qt=QtStub;qtcore.QObject=Object;qtcore.QTimer=Timer;qtcore.QEvent=QEventStub
qtgui.QPalette=Palette;qtgui.QColor=Colour;qtwidgets.QApplication=App
sys.modules.update({'PyQt6':pyqt,'PyQt6.QtCore':qtcore,'PyQt6.QtGui':qtgui,'PyQt6.QtWidgets':qtwidgets})

def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module
    spec.loader.exec_module(module)
    return module
sys.path.insert(0,str(ROOT))
theme=load('riqatony_desk.widgets.theme',PKG/'widgets/theme.py')
guard=load('riqatony_desk.widgets.appearance_theme_guard',PKG/'widgets/appearance_theme_guard.py')
app=App()
assert theme.effective_scheme('light')=='light' and theme.effective_scheme('dark')=='dark'
assert theme.effective_scheme('system')=='light'
app.hints.setColorScheme('Dark'); assert theme.effective_scheme('system')=='dark'
app.hints.setColorScheme('Light');assert theme.effective_scheme('system')=='light'
# The explicit palette model remains selected regardless of host changes.
theme.apply_theme(app,'dark'); assert app.palette().color(Palette.ColorRole.Window).name()=='#202326'
theme.apply_theme(app,'light'); assert app.palette().color(Palette.ColorRole.Window).name()=='#d4d4d4'
theme.apply_theme(app,'system'); assert app.palette().color(Palette.ColorRole.Window).name()=='#dddddd'

class Config:
    def __init__(self,theme='system'):self.mode=theme
    def get(self,key,default=None):return self.mode if key=='app_theme' else default
class Window:
    def __init__(self,app):self.config=Config();self._closing=False;self.refreshes=0;self.app=app
    def _reapply_live_theme(self):
        self.refreshes+=1
        theme.apply_theme(self.app,self.config.mode)
window=Window(app)
g=guard.AppearanceThemeGuard(window)
assert len(app.filters)==1 and len(app.aboutToQuit.callbacks)==1
# Signal coalescing: multiple host signals before next event loop tick => one refresh.
app.hints.setColorScheme('Dark');app.hints.setColorScheme('Light');assert g._timer.starts==1
g._timer.flush();assert window.refreshes==1
# Linux/System host transitions, including different document surfaces refreshed by
# the real MainWindow method (contract checked above), do not rewrite selection.
app.hints.setColorScheme('Dark');g._timer.flush();assert window.refreshes==2 and window.config.mode=='system'
app.hints.setColorScheme('Light');g._timer.flush();assert window.refreshes==3 and window.config.mode=='system'
# Palette event with unchanged state is ignored (prevents self-induced loops).
g.eventFilter(app,types.SimpleNamespace(type=lambda:QEventStub.Type.PaletteChange))
assert not g._timer.pending
# Explicit dark host changes cannot unlock palette; first changed palette restores.
window.config.mode='dark';theme.apply_theme(app,'dark');g.note_applied()
app.hints.setColorScheme('Light');g._timer.flush();assert app.palette().color(Palette.ColorRole.Window).name()=='#202326'
before=window.refreshes
app.setPalette(Palette());g.eventFilter(app,types.SimpleNamespace(type=lambda:QEventStub.Type.ApplicationPaletteChange))
assert g._timer.pending;g._timer.flush();assert window.refreshes==before+1
assert app.palette().color(Palette.ColorRole.Window).name()=='#202326'
# Explicit Light stays stable too.
window.config.mode='light';theme.apply_theme(app,'light');g.note_applied()
app.setPalette(Palette());g.eventFilter(app,types.SimpleNamespace(type=lambda:QEventStub.Type.StyleChange));g._timer.flush()
assert app.palette().color(Palette.ColorRole.Window).name()=='#d4d4d4'
# Late callbacks must be detached at shutdown and cannot reopen refresh.
app.hints.setColorScheme('Dark');assert g._timer.pending
g.shutdown();assert not app.filters and not app.aboutToQuit.callbacks
assert not app.hints.colorSchemeChanged.callbacks and not g._timer.pending
before=window.refreshes;g._system_scheme_changed();g._timer.flush();assert window.refreshes==before

# Windows setting has precedence over Qt colour-scheme (without needing Windows host).
old=sys.platform
try:
    sys.platform='win32'
    winreg=types.ModuleType('winreg');winreg.HKEY_CURRENT_USER=1
    class Key:
        def __enter__(self):return self
        def __exit__(self,*args):pass
    winreg.OpenKey=lambda *args:Key()
    winreg.QueryValueEx=lambda *args:(0,1)
    sys.modules['winreg']=winreg
    app.hints.setColorScheme('Light')
    assert theme.effective_scheme('system')=='dark'
    theme.apply_theme(app,'system')
    assert app.hints.colorScheme()=='Dark'
    winreg.QueryValueEx=lambda *args:(1,1)
    assert theme.effective_scheme('system')=='light'
    theme.apply_theme(app,'system')
    assert app.hints.colorScheme()=='Light'
finally:
    sys.platform=old
    sys.modules.pop('winreg',None)

# Execute the actual (extracted) Desk refresh method against controlled surfaces.
def actual_method(path, klass, method, names):
    tree=ast.parse(path.read_text())
    node=next(n for c in tree.body if isinstance(c,ast.ClassDef) and c.name==klass
              for n in c.body if isinstance(n,ast.FunctionDef) and n.name==method)
    namespace=dict(names)
    exec(compile(ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[])),
                 str(path), 'exec'), namespace)
    return namespace[method]

class Action:
    def __init__(self): self.checked=None;self.blocked=[]
    def blockSignals(self,x):self.blocked.append(x)
    def setChecked(self,x):self.checked=x
class Refreshable:
    def __init__(self):self.calls=0
    def refresh_theme(self):self.calls+=1
    def update(self):self.calls+=1
class ManagedPage:
    def __init__(self):self.themes=[];self.refreshed=0;self.canvas_state='dark';self.dirty=False
    def set_editor_app_theme(self,theme):self.themes.append(theme)
    def apply_theme(self):self.refreshed+=1

class ManagedWindow:
    def __init__(self):
        self.config=Config('system')
        self.theme_actions={k:Action() for k in ('system','dark','light')}
        self.shell_ribbon=Refreshable()
        self.editor_manager=types.SimpleNamespace(dashboard=Refreshable(),_folder_pages={'f':Refreshable()})
        self.page=ManagedPage()
        self.states=[('doc',types.SimpleNamespace(editor_page=self.page))]
        self.icons=0;self.menu=Refreshable();self.status=Refreshable();self.repaint=0
    def _refresh_action_icons(self):self.icons+=1
    def menuBar(self):return self.menu
    def statusBar(self):return self.status
    def update(self):self.repaint+=1

real_refresh=actual_method(PKG/'widgets/main_window.py','MainWindow','_reapply_live_theme',
                           {'QApplication':App,'apply_theme':theme.apply_theme,'EditorPage':ManagedPage})
m=ManagedWindow()
for selected in ('system','dark','light','system'):
    m.config.mode=selected
    real_refresh(m)
    assert m.theme_actions[selected].checked is True
    assert all(action.blocked==[True,False]*m.icons for action in m.theme_actions.values())
assert m.icons==4 and m.shell_ribbon.calls==4 and m.editor_manager.dashboard.calls==4
assert m.editor_manager._folder_pages['f'].calls==4
assert m.page.themes==['system','dark','light','system'] and m.page.refreshed==4
assert m.page.canvas_state=='dark' and not m.page.dirty
assert m.menu.calls==4 and m.status.calls==4 and m.repaint==4

# Read the production icon-path and embedded variant methods: family selection
# must stay fixed while System changes light/dark variants.
real_icon_path=actual_method(PKG/'widgets/main_window.py','MainWindow','_toolbar_icon_path',
                             {'effective_scheme':theme.effective_scheme,'Path':pathlib.Path})
real_embedded_variant=actual_method(PKG/'widgets/editor_commands_appearance.py',
                         'EditorCommandsAppearanceMixin','custom_icon_variant',
                         {'QApplication':App,'QPalette':Palette})
class IconEngine:
    appimage_theme_available=True
    def __init__(self):self.appimage_theme='system'
    def effective_appimage_theme(self):return self.appimage_theme
engine=IconEngine()
app.hints.setColorScheme('Light')
for family, folder in (('new','ribbon-icons'),('classic','ribbon-icons-classic'),
                       ('original','ribbon-icons-original'),('aero','ribbon-icons-aero')):
    fake=types.SimpleNamespace(config=types.SimpleNamespace(get=lambda key,default=None: (
        'system' if key=='app_theme' else family)),package_root=PKG)
    assert f'/{folder}/light/' in str(real_icon_path(fake,'save'))
    assert real_embedded_variant(engine)=='light'
    app.hints.setColorScheme('Dark')
    assert f'/{folder}/dark/' in str(real_icon_path(fake,'save'))
    assert real_embedded_variant(engine)=='dark'
    app.hints.setColorScheme('Light')

print(f'PASS RD-1: {len(protected)} preserved predecessor files, guard coalescing/shutdown, system/explicit schemes, Windows registry priority, codec frozen')
