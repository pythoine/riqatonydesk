"""RiqatonyDesk palette: Rico brick accent with neutral Plus-family surfaces."""
from __future__ import annotations

import sys

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor, QPalette
from PyQt6.QtWidgets import QApplication


def _system_colour_variant(app: QApplication) -> str:
    """Resolve the host scheme; Windows applications prefer AppsUseLightTheme."""
    if sys.platform == "win32":
        try:
            import winreg
            key_path = r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path) as key:
                selected, _kind = winreg.QueryValueEx(key, "AppsUseLightTheme")
            return "light" if int(selected) else "dark"
        except (OSError, TypeError, ValueError):
            pass
    try:
        scheme = app.styleHints().colorScheme()
        if scheme == Qt.ColorScheme.Dark:
            return "dark"
        if scheme == Qt.ColorScheme.Light:
            return "light"
    except (AttributeError, RuntimeError):
        pass
    # Unknown Qt colour schemes retain native host palette interpretation.
    colour = app.palette().color(QPalette.ColorRole.Window)
    return "dark" if colour.lightness() < 128 else "light"


def apply_theme(app: QApplication, theme: str) -> None:
    """Apply RiqatonyDesk's canonical System/Dark/Light application palette."""
    theme = theme if theme in {"system", "dark", "light"} else "system"
    app.setStyleSheet("")
    hints = app.styleHints()
    if theme == "system":
        try:
            if sys.platform == "win32":
                desired = (Qt.ColorScheme.Dark if _system_colour_variant(app) == "dark"
                           else Qt.ColorScheme.Light)
                if hints.colorScheme() != desired:
                    hints.setColorScheme(desired)
            else:
                # Leave Linux/Desktop System controlled by Qt and the host.
                hints.unsetColorScheme()
        except (AttributeError, RuntimeError):
            pass
        app.setPalette(QPalette())
        return
    if sys.platform == "win32":
        try:
            desired = Qt.ColorScheme.Dark if theme == "dark" else Qt.ColorScheme.Light
            if hints.colorScheme() != desired:
                hints.setColorScheme(desired)
        except (AttributeError, RuntimeError):
            pass
    app.setPalette(app.style().standardPalette())
    if theme == "dark":
        palette = QPalette()
        palette.setColor(QPalette.ColorRole.Window, QColor("#202326"))
        palette.setColor(QPalette.ColorRole.WindowText, QColor("#F1F3F4"))
        palette.setColor(QPalette.ColorRole.Base, QColor("#151719"))
        palette.setColor(QPalette.ColorRole.AlternateBase, QColor("#202326"))
        palette.setColor(QPalette.ColorRole.ToolTipBase, QColor("#F1F3F4"))
        palette.setColor(QPalette.ColorRole.ToolTipText, QColor("#101214"))
        palette.setColor(QPalette.ColorRole.Text, QColor("#F1F3F4"))
        palette.setColor(QPalette.ColorRole.Button, QColor("#292D31"))
        palette.setColor(QPalette.ColorRole.ButtonText, QColor("#F1F3F4"))
        palette.setColor(QPalette.ColorRole.Highlight, QColor("#B24A3B"))
        try:
            palette.setColor(QPalette.ColorRole.Accent, QColor("#B24A3B"))
        except AttributeError:
            pass
        palette.setColor(QPalette.ColorRole.HighlightedText, QColor("#FFFFFF"))
        palette.setColor(QPalette.ColorRole.PlaceholderText, QColor("#8E969E"))
    else:
        # exp10: approved softer neutral light treatment.  The previous
        # near-white palette made the whole shell visually harsher than the
        # System-theme reference.  Keep the Rico brick accent, but align the
        # principal surfaces with that reference: window #D4D4D4, editable
        # base #F4F4F4 and buttons #E4E4E4.
        palette = app.style().standardPalette()
        palette.setColor(QPalette.ColorRole.Window, QColor("#D4D4D4"))
        palette.setColor(QPalette.ColorRole.WindowText, QColor("#2A2A2A"))
        palette.setColor(QPalette.ColorRole.Base, QColor("#F4F4F4"))
        palette.setColor(QPalette.ColorRole.AlternateBase, QColor("#E4E4E4"))
        palette.setColor(QPalette.ColorRole.ToolTipBase, QColor("#F4F4F4"))
        palette.setColor(QPalette.ColorRole.ToolTipText, QColor("#2A2A2A"))
        palette.setColor(QPalette.ColorRole.Text, QColor("#2A2A2A"))
        palette.setColor(QPalette.ColorRole.Button, QColor("#E4E4E4"))
        palette.setColor(QPalette.ColorRole.ButtonText, QColor("#2A2A2A"))
        palette.setColor(QPalette.ColorRole.Light, QColor("#F4F4F4"))
        palette.setColor(QPalette.ColorRole.Midlight, QColor("#D0D0D0"))
        palette.setColor(QPalette.ColorRole.Mid, QColor("#B2B2B2"))
        palette.setColor(QPalette.ColorRole.Dark, QColor("#767676"))
        palette.setColor(QPalette.ColorRole.Shadow, QColor("#545454"))
        palette.setColor(QPalette.ColorRole.Highlight, QColor("#B24A3B"))
        try:
            palette.setColor(QPalette.ColorRole.Accent, QColor("#B24A3B"))
        except AttributeError:
            pass
        palette.setColor(QPalette.ColorRole.HighlightedText, QColor("#FFFFFF"))
        palette.setColor(QPalette.ColorRole.PlaceholderText, QColor("#767676"))
        palette.setColor(QPalette.ColorRole.Link, QColor("#0068A6"))
        palette.setColor(QPalette.ColorRole.LinkVisited, QColor("#0068A6"))
    app.setPalette(palette)


def effective_scheme(theme: str) -> str:
    if theme in {"light", "dark"}:
        return theme
    app = QApplication.instance()
    return _system_colour_variant(app) if app is not None else "light"
