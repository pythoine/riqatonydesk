#!/usr/bin/env python3
"""RD-2: source-preserving F9/F10 sidebar persistence QA without requiring PyQt6.

Headless substitutes test integration contracts, not real Qt visibility/layout.
"""
from __future__ import annotations
import ast
import hashlib
import json
import pathlib
import sys
import tempfile
import textwrap
from types import SimpleNamespace

PKG = pathlib.Path(__file__).resolve().parents[1]
ROOT = PKG.parent
fixture = json.loads((PKG/'qa/rd102-predecessor-integrity.json').read_text())
sha = lambda data: hashlib.sha256(data).hexdigest()
protected = fixture['protected_sha256']
for name,digest in protected.items():
    path=ROOT/name
    assert path.is_file() and sha(path.read_bytes())==digest, f'Unapproved predecessor change: {name}'
assert sha((PKG/'rtf_codec.py').read_bytes())==fixture['frozen_codec_sha256']
assert sha((PKG/'rich_text_support.py').read_bytes())==fixture['frozen_support_sha256']
actual={p.relative_to(ROOT).as_posix() for p in ROOT.rglob('*')
        if p.is_file() and '__pycache__' not in p.parts and p.suffix not in ('.pyc','.pyo')}
expected=set(protected)|set(fixture['allowed_changed'])|set(fixture['allowed_added'])
assert actual==expected, (sorted(actual-expected)[:10],sorted(expected-actual)[:10])
expected_readme=(PKG/'qa/github-readme-authority.txt').read_text().replace(
    'Current release: **1.0.0-x19.5**', 'Current release: **1.0.2**').replace(
    '<p align="center">\n\nCurrent source edition: RiqatonyDesk 1.0.0-x19.5.\n',
    '<p align="center">\n',1)
assert (ROOT/'README.md').read_text()==expected_readme
for rel,methods in fixture['untouched_methods'].items():
    tree=ast.parse((ROOT/rel).read_text())
    actual_methods={n.name:sha(ast.dump(n,include_attributes=False).encode())
        for cls in tree.body if isinstance(cls,ast.ClassDef)
        for n in cls.body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))}
    for name,digest in methods.items():
        assert actual_methods.get(name)==digest, f'Unrelated method changed: {rel}:{name}'

sys.path.insert(0,str(ROOT))
from riqatony_desk.services.config_service import ConfigService

with tempfile.TemporaryDirectory() as temp:
    path=pathlib.Path(temp)/'settings.json'
    cfg=ConfigService(path)
    assert cfg.get('show_sidebar') is True
    cfg.set('show_sidebar',False,save=True)
    assert ConfigService(path).get('show_sidebar') is False
    original={'show_sidebar':False,'sidebar_position':'right','editor_icon_set':'aero','splitter_sizes':[333,1001]}
    for bad in ('false',0,None,[],{},1):
        path.write_text(json.dumps({**original,'show_sidebar':bad}))
        fixed=ConfigService(path)
        assert fixed.get('show_sidebar') is True
        assert fixed.get('sidebar_position')=='right' and fixed.get('editor_icon_set')=='aero'
        assert json.loads(path.read_text())['show_sidebar'] is True
    path.write_text(json.dumps({k:v for k,v in original.items() if k!='show_sidebar'}))
    assert ConfigService(path).get('show_sidebar') is True
    # Preserve all other valid config fields through a migration.
    path.write_text(json.dumps(original))
    cfg=ConfigService(path)
    assert cfg.get('show_sidebar') is False

class FakeAction:
    def __init__(self, checked=False):self.checked=checked;self.enabled=True
    def blockSignals(self, blocking):pass
    def setChecked(self,value):self.checked=bool(value)
    def isChecked(self):return self.checked
    def setEnabled(self,value):self.enabled=bool(value)
class Panel:
    def __init__(self,root,shown=True):self.root=root;self.visible=shown
    def setVisible(self,visible):self.visible=bool(visible)
    def isVisible(self):return self.visible and self.root.shown
    def isHidden(self):return not self.visible
class Splitter:
    def __init__(self,w):self.w=w;self.widgets=[w.navigation,w.content_host];self.total=1300;self.raw=[260,1032]
    def indexOf(self,item):return self.widgets.index(item)
    def sizes(self):
        if not self.w.navigation.isVisible():
            n=self.indexOf(self.w.navigation);return [0,1292] if n==0 else [1292,0]
        return list(self.raw)
    def width(self):return self.total
    def handleWidth(self):return 8
    def setSizes(self,sizes):self.raw=list(sizes)
    def insertWidget(self,index,item):
        self.widgets.remove(item);self.widgets.insert(index,item)
        # Simulate layouts that explicitly show a reinserted child.
        item.setVisible(True)
    def setStretchFactor(self,*args):pass
    def setCollapsible(self,*args):pass
class Ribbon:
    def __init__(self):self._collapsed=False
    def set_collapsed(self,value,emit=True):self._collapsed=bool(value)
class Timer:
    queue=[]
    @classmethod
    def singleShot(cls,_ms,callback):cls.queue.append(callback)
    @classmethod
    def flush(cls):
        for _ in range(20):
            if not cls.queue:return
            pending=cls.queue;cls.queue=[]
            for cb in pending:cb()
        raise AssertionError('Unexpected timer recursion')

namespace={'SIDEBAR_MINIMUM_WIDTH':205,'EditorPage':type('EditorPage',(),{}),'QTimer':Timer}
def load_methods(path,klass,ns=namespace):
    tree=ast.parse(path.read_text());cl=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name==klass)
    new=ast.ClassDef(name=klass,bases=[],keywords=[],body=[n for n in cl.body if isinstance(n,ast.FunctionDef)],decorator_list=[])
    exec(compile(ast.fix_missing_locations(ast.Module(body=[new],type_ignores=[])),'<source>','exec'),ns)
    return ns[klass]
Mixin=load_methods(PKG/'widgets/window_parts/layout_controls.py','LayoutControlsMixin')
Ops=load_methods(PKG/'widgets/main_window.py','MainWindow')
class Window(Mixin):
    def __init__(self,config,shown=True):
        self.shown=shown;self.config=config;self.navigation=Panel(self);self.content_host=Panel(self)
        self.splitter=Splitter(self);self._restored_sidebar_width=260
        self.sidebar_action=FakeAction();self.sidebar_position_actions={'left':FakeAction(True),'right':FakeAction()}
        self.status_bar_action=FakeAction(True);self.file_header_action=FakeAction(True)
        self._status=Panel(self);self.states=[];self.shell_ribbon=Ribbon();self._collapsed_mode_restore=None
        self.icon_updates=0;self.maximized=False;self.size=(1350,850)
    def statusBar(self):return self._status
    def _sync_sidebar_position_icons(self):self.icon_updates+=1
    def resize(self,w,h):self.size=(w,h)
    def showMaximized(self):self.maximized=True
    def _defer_sidebar_geometry(self):Timer.singleShot(0,self._restore_splitter_geometry)
for name in ('_restore_window_state','_restore_splitter_geometry'):
    setattr(Window,name,getattr(Ops,name))

with tempfile.TemporaryDirectory() as temp:
    path=pathlib.Path(temp)/'config.json';cfg=ConfigService(path)
    w=Window(cfg,shown=False)
    w._restore_window_state(); assert w.sidebar_action.checked and w.navigation.visible
    w.shown=True;Timer.flush()
    assert w.navigation.isVisible() and w.sidebar_action.isChecked()
    # Drag to a custom width before hiding. QSplitter's hidden size becomes zero.
    w.splitter.setSizes([331,961])
    w._toggle_sidebar(False)
    assert cfg.get('show_sidebar') is False and not w.navigation.visible and not w.sidebar_action.isChecked()
    assert w._restored_sidebar_width==331 and w.splitter.sizes()==[0,1292]
    assert ConfigService(path).get('show_sidebar') is False
    # Hidden sidebar moves right without adopting zero width or switching visibility.
    w._toggle_sidebar_position()
    assert cfg.get('sidebar_position')=='right' and cfg.get('show_sidebar') is False
    assert w._restored_sidebar_width==331 and not w.navigation.visible
    # A second window starts hidden and retains right positioning + width.
    reloaded=Window(ConfigService(path),shown=False);reloaded._restore_window_state()
    assert not reloaded.navigation.visible and not reloaded.sidebar_action.isChecked()
    reloaded.shown=True;Timer.flush()
    assert not reloaded.navigation.visible and reloaded._restored_sidebar_width==331
    reloaded._toggle_sidebar(True);Timer.flush()
    assert reloaded.sidebar_action.isChecked() and reloaded.navigation.isVisible()
    assert reloaded.splitter.sizes()[reloaded.splitter.indexOf(reloaded.navigation)]==331
    assert ConfigService(path).get('show_sidebar') is True
    # F10 from shown: temporarily uncheck/disable F9; no persistent state write.
    reloaded._toggle_collapsed_mode(True)
    assert not reloaded.navigation.isVisible() and not reloaded.sidebar_action.enabled
    assert not reloaded.sidebar_action.isChecked() and ConfigService(path).get('show_sidebar') is True
    reloaded._toggle_sidebar(True)   # Even a direct invocation cannot bypass Focused Mode.
    assert not reloaded.navigation.isVisible() and ConfigService(path).get('show_sidebar') is True
    reloaded._toggle_collapsed_mode(False);Timer.flush()
    assert reloaded.navigation.isVisible() and reloaded.sidebar_action.enabled
    assert reloaded.sidebar_action.isChecked() and ConfigService(path).get('show_sidebar') is True
    # F10 from explicitly hidden: must remain hidden on exit.
    reloaded._toggle_sidebar(False)
    reloaded._toggle_collapsed_mode(True)
    reloaded._toggle_sidebar(True)
    reloaded._toggle_collapsed_mode(False);Timer.flush()
    assert not reloaded.navigation.isVisible() and not reloaded.sidebar_action.isChecked()
    assert ConfigService(path).get('show_sidebar') is False
    # After an F10 entry, previously saved normal visibility survives process exit.
    reloaded._toggle_collapsed_mode(True)
    assert reloaded._collapsed_mode_restore['sidebar'] is False
    assert not reloaded.sidebar_action.enabled
    assert ConfigService(path).get('show_sidebar') is False
    # Mimic construction with splitter not yet laid out; never rewrite width to 205.
    cold=Window(ConfigService(path),shown=False);cold.splitter.total=0
    cold._restore_window_state()
    assert cold._restored_sidebar_width==331 and not cold.navigation.visible

# Exercise the actual closeEvent snapshot statements without the Qt/dialog shutdown.
main=(PKG/'widgets/main_window.py').read_text()
start=main.index('        if self._collapsed_mode_restore is None:\n',main.index('    def closeEvent('))
end=main.index('        self.config.update(\n',start)
fragment=textwrap.indent(textwrap.dedent(main[start:end]),'    ')
exec('def snapshot(self):\n'+fragment+'    return splitter_sizes\n',namespace)
snapshot=namespace['snapshot']
assert snapshot(reloaded)[0]>0  # even while F10 hides navigation
reloaded._toggle_collapsed_mode(False)
assert snapshot(reloaded)[0]>0  # normal-mode hidden sidebar remains logical
print('PASS RD-2: predecessor + method protection, frozen RTF, migration, F9/F10, restart, docking, width, delayed layout, shutdown snapshot')
