#!/usr/bin/env python3
"""Targeted source-execution checks for application accent and local AppMenu parity."""
from __future__ import annotations

import ast
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace

PKG = Path(__file__).resolve().parents[1]
ROOT = PKG.parent
WIDGETS = PKG / "widgets"
VERSION = '1.0.7'
APP = 'RiqatonyDesk'
COLOURS = {'light': '#b24a3b', 'dark': '#b24a3b'}
PRESERVED = {'app.py': 'c6001a0b6baa0d71b27e23180e6906b865271d408c357c343e9b728a6b5258f0', 'services/runtime_paths.py': '848097d4eb7e35a1c7e2339d7a5168c0adf727263974732c7518c431d3f63fb5', 'widgets/loading_indicator.py': '6968e7a66831daa46055e9f17ae9be0e7be37c54ef7522a675a2c2fff891f409'}
COMMAND_FILE = 'main_window.py'

assert f'APP_VERSION = "{VERSION}"' in (PKG / "__init__.py").read_text()
assert f'Current release: **{VERSION}**' in (ROOT / "README.md").read_text()
for path in (ROOT / "suite-pythoine-component.json", PKG / (APP.lower() + ".json")):
    assert json.loads(path.read_text())["version"] == VERSION
for path, digest in PRESERVED.items():
    assert hashlib.sha256((PKG / path).read_bytes()).hexdigest() == digest, path

def method(path, name):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    matches = [node for node in ast.walk(tree)
               if isinstance(node, ast.FunctionDef) and node.name == name]
    assert len(matches) == 1, (path, name)
    return matches[0]

def load(path, name, namespace):
    node = method(path, name)
    exec(compile(ast.Module(body=[node], type_ignores=[]), str(path), "exec"), namespace)
    return namespace[name]

class Colour:
    def __init__(self, value):
        self.value = str(value).lower()

    def name(self):
        return self.value

class Palette:
    class ColorRole:
        pass

    def __init__(self, previous=None):
        self.colors = dict(previous.colors) if previous else {}

    def setColor(self, role, color):
        self.colors[role] = color

    def color(self, role):
        return self.colors.get(role, Colour("#aa99cc"))

# Populate only roles provided by the simulated Qt version.
for role in ("Window", "WindowText", "Base", "AlternateBase", "ToolTipBase",
             "ToolTipText", "Text", "Button", "ButtonText", "Highlight",
             "HighlightedText", "PlaceholderText", "Light", "Midlight", "Mid",
             "Dark", "Shadow", "Link", "LinkVisited"):
    setattr(Palette.ColorRole, role, role)

class Application:
    def __init__(self):
        self.current = Palette()
        self.hints = SimpleNamespace(unsetColorScheme=lambda: None)

    def palette(self):
        return self.current

    def setPalette(self, palette):
        self.current = palette

    def style(self):
        return SimpleNamespace(standardPalette=Palette)

    def styleHints(self):
        return self.hints

    def setStyleSheet(self, value):
        pass

    def setProperty(self, key, value):
        pass

    @staticmethod
    def instance():
        return app

app = Application()
env = {"QApplication": Application, "QPalette": Palette, "QColor": Colour,
       "sys": SimpleNamespace(platform="linux")}
apply = load(WIDGETS / "theme.py", "apply_theme", env)
matches = load(WIDGETS / "appearance_theme_guard.py", "_explicit_palette_matches", env)
schedule = load(WIDGETS / "appearance_theme_guard.py", "_schedule", env)
restore = load(WIDGETS / "appearance_theme_guard.py", "_restore", env)

for modern_qt in (False, True):
    if modern_qt:
        Palette.ColorRole.Accent = "Accent"
    roles = ["Highlight"] + (["Accent"] if modern_qt else [])
    for selected, expected in COLOURS.items():
        apply(app, selected)
        assert matches(None, app, selected)
        for role in roles:
            key = getattr(Palette.ColorRole, role)
            assert app.palette().color(key).name() == expected
            # Simulate an isolated host accent/highlight overwrite.
            app.palette().setColor(key, Colour("#aa99cc"))
            assert not matches(None, app, selected), (selected, role)
            # Execute the existing coalesced recovery path, not a replacement.
            window = SimpleNamespace(config=SimpleNamespace(get=lambda *args: selected),
                                     _closing=False,
                                     _reapply_live_theme=lambda: apply(app, selected))
            timer = SimpleNamespace(starts=0)
            def start_timer():
                timer.starts += 1
            timer.start = start_timer
            guard = SimpleNamespace(_active=True, _applying=False, _forced=False,
                                    _pending=False, _window=lambda: window,
                                    _timer=timer, _signature=lambda: selected,
                                    _explicit_palette_matches=lambda application, theme:
                                        matches(None, application, theme))
            schedule(guard)
            schedule(guard)
            assert guard._pending and timer.starts == 1
            restore(guard)
            assert not guard._pending and not guard._applying
            assert matches(None, app, selected)
            schedule(guard)
            assert not guard._pending and timer.starts == 1
        if APP == "RiqatonyDesk":
            portable = load(WIDGETS / "editor_commands_appearance.py",
                            "_portable_rico_palette", env)
            alternate = portable(None, selected)
            for role in roles:
                assert alternate.color(getattr(Palette.ColorRole, role)).name() == expected
    apply(app, "system")
    assert not matches(None, app, "system")
    for role in roles:
        assert app.palette().color(getattr(Palette.ColorRole, role)).name() == "#aa99cc"

commands = WIDGETS / COMMAND_FILE
menu = ast.unparse(method(commands, "_build_menu_bar"))
assert "bar.setNativeMenuBar(True)" in menu
assert "bar.setVisible(False)" in menu
assert menu.index("bar.setNativeMenuBar(True)") < menu.index("bar.setVisible(False)")
assert "bar.show()" not in menu
assert "bar.clear()" not in menu and "setNativeMenuBar(False)" not in menu
create_command = ast.unparse(method(commands, "_command"))
assert "self.addAction(action)" in create_command
assert create_command.index("action.setShortcut(") < create_command.index("self.addAction(action)")
close = ast.unparse(method(WIDGETS / "main_window.py", "closeEvent"))
assert "self.menuBar().show()" not in close
assert "self.menuBar().hide()" in close
print(f"PASS {APP} {VERSION}: explicit roles, older Qt fallback, System, native-menu visibility, shortcuts and prior config/loading preservation (source execution/static)")
