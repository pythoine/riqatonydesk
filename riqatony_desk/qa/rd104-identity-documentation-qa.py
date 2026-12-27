#!/usr/bin/env python3
"""RiqatonyDesk 1.0.4: approved identity/docs/logo-only and retirement gate.

The 1.0.3 predecessor is authoritative. Historical QA remains on disk for
historical runs, while this tests the current 1.0.4 release contract.
"""
from __future__ import annotations
import ast
import hashlib
import json
import re
from pathlib import Path

PKG = Path(__file__).resolve().parents[1]
ROOT = PKG.parent
read = lambda p: p.read_text(encoding="utf-8")
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
fixture = json.loads(read(PKG / 'qa/rd104-predecessor-integrity.json'))
assert fixture['version']=='1.0.4'

# Exact source preservation against the issued 1.0.3 predecessor.
for path, expected in fixture['protected_sha256'].items():
    target = ROOT / path
    assert target.is_file() and sha(target) == expected, f'Unapproved change or loss: {path}'
for path in fixture['allowed_removed']:
    assert not (ROOT/path).exists(), f'Retired packaging/build artifact still present: {path}'
assert not (PKG/'packaging').exists()
for path, expected in fixture['logo_replacement_sha256'].items():
    assert sha(ROOT/path)==expected, f'Wrong approved logo: {path}'
assert len(fixture['logo_replacement_sha256'])==11
assert sha(PKG/'rtf_codec.py')==fixture['frozen_codec_sha256'], 'RTF codec changed'
assert sha(PKG/'rich_text_support.py')==fixture['frozen_support_sha256'], 'RTF support changed'

actual = {p.relative_to(ROOT).as_posix() for p in ROOT.rglob('*') if p.is_file()
          and '__pycache__' not in p.parts and p.suffix not in ('.pyc','.pyo')
          and not (len(p.relative_to(ROOT).parts)>=2
                   and p.relative_to(ROOT).parts[:2] in [('riqatony_desk','build'),('riqatony_desk','dist')])}
expected = (set(fixture['protected_sha256']) | set(fixture['allowed_changed'])
            | set(fixture['allowed_added']))
assert actual == expected, f'Unexpected source additions/removals: {sorted(actual-expected)[:10]}, {sorted(expected-actual)[:10]}'

# Public links follow the new organisation. Publisher / QSettings identity stays stable.
repo='https://github.com/pythoine/riqatonydesk'
publisher='https://github.com/brunonlinespace/'
readme=read(ROOT/'README.md')
assert readme.count('Current release: **1.0.4**')==1
for fragment in [repo, repo+'/issues', 'https://github.com/pythoine/suite', publisher]:
    assert fragment in readme, fragment
assert readme.index('- RiqatonyDesk:')<readme.index('- RiqatonyDesk Issues:')<readme.index('- Suite Pythoine:')<readme.index('- Publisher:')
assert 'GitHub profile:' not in readme
assert '<a href="'+repo+'">' in readme
assert 'github.com/brunonlinespace/riqatonydesk' not in readme
for rel in ['docs/README.md','docs/PROJECT_MEMORY.md']:
    assert 'github.com/brunonlinespace/riqatonydesk' not in read(PKG/rel)
assert f'GITHUB_URL = "{repo}"' in read(PKG/'app_constants.py')
assert f'GITHUB_URL = "{repo}"' in read(PKG/'widgets/rtf_editor.py')
assert 'ORGANIZATION_NAME = "brunonlinespace"' in read(PKG/'app_constants.py')
assert 'ORGANIZATION_DOMAIN = "github.com/brunonlinespace"' in read(PKG/'app_constants.py')
assert 'APP_REVISION = APP_VERSION' in read(PKG/'app_constants.py')
for rel in ['riqatony_desk/riqatonydesk.json','suite-pythoine-component.json']:
    data=json.loads(read(ROOT/rel))
    assert data['version']=='1.0.4' and data['repository']==repo
    assert data.get('publisher_id')=='brunonlinespace'

about=read(PKG/'widgets/dialogs/about_dialog.py')
assert 'Copyright © 2026 Bruno Machado (<a href=\'https://github.com/brunonlinespace/\'>' in about
assert '"brunonlinespace</a>)<br>"' in about
assert 'Licensed under the GNU General Public License v3 or later.' in about
assert 'https://github.com/brunonlinespace/</a>]<br>' not in about
assert 'self.setMinimumSize(700, 470)' in about  # untouched layout
# No other behaviour or editor methods changed. Full unchanged-file hash set above enforces this.

# The bundled user guide is RiqatonyDesk-specific, current, and build-free.
guide=(PKG/'docs/Documentation.rtf').read_bytes()
assert guide.startswith(b'{\\rtf1') and guide.rstrip().endswith(b'}')
assert b'RiqatonyDesk' in guide and b'1.0.4' in guide
assert b'https://github.com/pythoine/riqatonydesk' in guide
assert b'https://github.com/pythoine/suite' in guide
assert b'https://github.com/brunonlinespace/' in guide
for item in (b'AppImage', b'PyInstaller', b'build-appimage', b'1.0.0-x', b'RiqatonyPad'):
    assert item not in guide, f'Legacy guide reference {item!r}'
for rel in ['README.md','riqatony_desk/docs/README.md','riqatony_desk/docs/BUILDING.md','riqatony_desk/docs/QA.md']:
    text=read(ROOT/rel)
    assert not re.search(r'AppImage|PyInstaller|build-appimage|packaging/(?:appimage|windows|fedora)',text,re.I), rel
# Current source checker no longer requires any retired builder.
checker=read(PKG/'qa/release_check.py')
assert '"packaging/appimage/' not in checker
assert 'build-appimage.sh").read_text' not in checker
assert 'rd104-identity-documentation-qa.py' in checker
print('PASS RiqatonyDesk 1.0.4: allowed changes only; frozen engine; approved logos; About; links; Desk guide; no packaging')
