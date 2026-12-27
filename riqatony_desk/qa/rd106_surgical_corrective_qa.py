#!/usr/bin/env python3
"""1.0.6: loading-lifecycle corrective only; config identity remains unchanged."""
from __future__ import annotations

import ast
import json
from pathlib import Path

PKG = Path(__file__).resolve().parents[1]
ROOT = PKG.parent

loading = (PKG / "widgets/loading_indicator.py").read_text(encoding="utf-8")
runtime = (PKG / "services/runtime_paths.py").read_text(encoding="utf-8")
app = (PKG / "app.py").read_text(encoding="utf-8")

assert 'APP_VERSION = "1.0.6"' in (PKG / "__init__.py").read_text(encoding="utf-8")
assert 'Current release: **1.0.6**' in (ROOT / "README.md").read_text(encoding="utf-8")
for path in (ROOT / "suite-pythoine-component.json", PKG / "riqatonydesk.json"):
    assert json.loads(path.read_text(encoding="utf-8"))["version"] == "1.0.6"

# RiqatonyDesk storage identity is intentionally unchanged and already lowercase.
assert 'app.setApplicationName(APP_DISPLAY_NAME)' in app
assert 'QStandardPaths.StandardLocation.AppConfigLocation' not in runtime
assert ' / "brunonlinespace" / "riqatonydesk"' in runtime

loading_tree = ast.parse(loading)
start = next(
    node for node in ast.walk(loading_tree)
    if isinstance(node, ast.FunctionDef) and node.name == "start"
)
start_text = ast.get_source_segment(loading, start) or ""
assert "if self.isHidden():\n            self.show()" in start_text
assert start_text.count("self.show()") == 1
for forbidden in ("unpolish(", "polish(", "setPalette(", "unsetPalette(", "setStyleSheet("):
    assert forbidden not in start_text

print("PASS 1.0.6 surgical loading lifecycle corrective; config path unchanged")
