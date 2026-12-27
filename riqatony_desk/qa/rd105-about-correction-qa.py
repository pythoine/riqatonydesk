#!/usr/bin/env python3
"""1.0.5: exact About correction and complete 1.0.4 predecessor preservation."""
from __future__ import annotations
import ast,hashlib,json
from pathlib import Path
PKG=Path(__file__).resolve().parents[1]
ROOT=PKG.parent
fx=json.loads((PKG/'qa/rd105-predecessor-integrity.json').read_text())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert fx['released_version']=='1.0.5'
all_files={p.relative_to(ROOT).as_posix() for p in ROOT.rglob('*') if p.is_file()
           and '__pycache__' not in p.relative_to(ROOT).parts and p.suffix not in ('.pyc','.pyo')}
expected=((set(fx['protected_sha256'])|set(fx['allowed_changed'])|set(fx['allowed_added']))-{'desk-health-check.json','riqatony_desk/LICENSE'})|{'LICENSE'}
assert all_files==expected, (all_files-expected, expected-all_files)
for path,digest in fx['protected_sha256'].items():
    p=ROOT/('LICENSE' if path == 'riqatony_desk/LICENSE' else path)
    assert p.is_file() and sha(p)==digest, 'Changed protected file: '+path
assert sha(PKG/'rtf_codec.py')==fx['codec_sha256']
assert sha(PKG/'rich_text_support.py')==fx['rich_text_support_sha256']
assert sha(PKG/'docs/Documentation.rtf')==fx['manual_sha256']
prior=fx['about_predecessor_contents']
current=(PKG/'widgets/dialogs/about_dialog.py').read_text()
expected=prior.replace("powered by Ricopad's ","powered by RiqatonyPad's ").replace('self.setMinimumSize(700, 470)','self.setMinimumSize(760, 500)').replace('self.resize(700, 470)','self.resize(760, 500)')
assert current==expected, 'About dialog has unapproved edits'
assert ast.parse(current)
assert 'Licensed under the GNU General Public License v3 or later.' in current
assert 'Copyright © 2026 Bruno Machado (<a href=\'https://github.com/brunonlinespace/\'>' in current
assert 'APP_VERSION = "1.0.5"' in (PKG/'__init__.py').read_text()
assert 'Current release: **1.0.5**' in (ROOT/'README.md').read_text()
assert hashlib.sha256((ROOT/'README.md').read_text().replace('Current release: **1.0.5**','Current release: **1.0.4**').encode()).hexdigest()==fx['readme_predecessor_sha256'], 'Protected README changed outside release version'
# Guard prior requirements without executing the version-pinned historical QA.
assert not (PKG/'packaging').exists()
assert 'rd105-about-correction-qa.py' in (PKG/'qa/release_check.py').read_text()
print('PASS 1.0.5 About-only correction and frozen predecessor integrity')
