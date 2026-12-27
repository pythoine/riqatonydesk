# Run and validate RiqatonyDesk from source

Use Python 3 and PyQt6. From the source root:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r riqatony_desk/requirements.txt
python main.py
```

For source-release validation:

```bash
python -m riqatony_desk.qa.release_check
```

The current release gate validates source architecture, identity, source manifest, assets, RTF contracts, and workspace behaviour. Qt-dependent suites require PyQt6 and an appropriate graphical environment. See `QA.md` and `RELEASE_CHECKLIST.md`.
