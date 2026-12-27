# RiqatonyDesk — developer documentation

RiqatonyDesk **1.0.7** is the workspace-oriented Rich Text Format editor. It uses ordinary `.rtf` files in registered folders, not a private document format. This is **RiqatonyDesk documentation**, not RiqatonyPad documentation.

## Application

- Registered workspaces, recursive file/folder navigation, folder and workspace Dashboards.
- Separate **Import File into Workspace…** and **Open External File…** workflows.
- Managed editor sessions with Tabs Enabled / Tabs Disabled, Locked Mode, and temporary Focused Mode.
- Rich-text Ribbon, native AppMenu, four Riqa command-icon families (Harmony, Humility, Heritage, Halcyon), and System / Light / Dark appearance.
- File-safety operations, atomic saves, external-change protection, and RTF editing.
- **Help → Documentation** opens the bundled `Documentation.rtf` as a transient document in a separate RiqatonyDesk window.

## Run from source

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r riqatony_desk/requirements.txt
python main.py
```

Useful options: `python main.py --version`, `python main.py --setup`, `python main.py document.rtf`, `python main.py --open-file document.rtf`.

## Source validation

```bash
python -m riqatony_desk.qa.release_check
```

`QA.md`, `RELEASE_CHECKLIST.md`, and `ARCHITECTURE.md` describe development and verification. The user-facing help document is `Documentation.rtf`.

## Links

- RiqatonyDesk: https://github.com/pythoine/riqatonydesk
- RiqatonyDesk Issues: https://github.com/pythoine/riqatonydesk/issues
- Suite Pythoine: https://github.com/pythoine/suite
- Publisher: https://github.com/brunonlinespace/

## License

GNU General Public License v3 or later; see `riqatony_desk/LICENSE`.
