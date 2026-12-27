"""Coalesced live host-theme resilience for RiqatonyDesk's managed shell."""
from __future__ import annotations

import weakref

from PyQt6.QtCore import QEvent, QObject, QTimer
from PyQt6.QtGui import QPalette
from PyQt6.QtWidgets import QApplication

from riqatony_desk.widgets.theme import effective_scheme


class AppearanceThemeGuard(QObject):
    """Restore live System or explicit chrome without touching editor documents."""

    def __init__(self, window):
        super().__init__(window)
        self._window_ref = weakref.ref(window)
        self._active = True
        self._applying = False
        self._pending = False
        self._forced = False
        self._scheme_connected = False
        self._last_signature = None
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setInterval(0)
        self._timer.timeout.connect(self._restore)
        app = QApplication.instance()
        if app is None:
            self._active = False
            return
        app.installEventFilter(self)
        app.aboutToQuit.connect(self.shutdown)
        hints = app.styleHints()
        if hasattr(hints, "colorSchemeChanged"):
            hints.colorSchemeChanged.connect(self._system_scheme_changed)
            self._scheme_connected = True
        self.note_applied()

    def _window(self):
        return self._window_ref() if self._window_ref is not None else None

    def _signature(self):
        app = QApplication.instance()
        window = self._window()
        if app is None or window is None:
            return None
        selected = str(window.config.get("app_theme", "light"))
        palette = app.palette()
        roles = (QPalette.ColorRole.Window, QPalette.ColorRole.Base,
                 QPalette.ColorRole.Button, QPalette.ColorRole.WindowText)
        return (selected, effective_scheme(selected),
                tuple(palette.color(role).name() for role in roles),
                id(app.style()))

    def note_applied(self):
        """Suppress echoes from a deliberate theme-selection or palette update."""
        if not self._active:
            return
        self._last_signature = self._signature()
        self._pending = False
        self._forced = False
        self._timer.stop()

    def _system_scheme_changed(self, *_args):
        self._schedule(force=True)

    def eventFilter(self, watched, event):  # noqa: N802
        if not self._active or self._applying:
            return False
        app = QApplication.instance()
        window = self._window()
        if app is None or window is None or getattr(window, "_closing", False):
            return False
        if (watched is app or watched is window) and event.type() in (
            QEvent.Type.PaletteChange,
            QEvent.Type.ApplicationPaletteChange,
            QEvent.Type.StyleChange,
        ):
            self._schedule()
        return False

    def _explicit_palette_matches(self, app, selected):
        if selected not in ("light", "dark"):
            return False
        expected = "#202326" if selected == "dark" else "#d4d4d4"
        palette = app.palette()
        if palette.color(QPalette.ColorRole.Window).name().lower() != expected:
            return False
        accent = "#b24a3b"
        if palette.color(QPalette.ColorRole.Highlight).name().lower() != accent:
            return False
        try:
            if palette.color(QPalette.ColorRole.Accent).name().lower() != accent:
                return False
        except AttributeError:
            pass
        return True

    def _schedule(self, force=False):
        if not self._active or self._applying:
            return
        app = QApplication.instance()
        window = self._window()
        if app is None or window is None or getattr(window, "_closing", False):
            return
        selected = str(window.config.get("app_theme", "light"))
        if not force:
            if selected in ("light", "dark") and self._explicit_palette_matches(app, selected):
                return
            if selected == "system" and self._signature() == self._last_signature:
                return
        self._forced |= bool(force)
        if not self._pending:
            self._pending = True
            self._timer.start()

    def _restore(self):
        self._pending = False
        if not self._active or self._applying:
            return
        app = QApplication.instance()
        window = self._window()
        if app is None or window is None or getattr(window, "_closing", False):
            return
        force = self._forced
        self._forced = False
        selected = str(window.config.get("app_theme", "light"))
        if not force:
            if selected in ("light", "dark") and self._explicit_palette_matches(app, selected):
                return
            if selected == "system" and self._signature() == self._last_signature:
                return
        self._applying = True
        try:
            window._reapply_live_theme()
        finally:
            self._last_signature = self._signature() if self._active else None
            self._applying = False

    def shutdown(self):
        """Detach before Qt/SIP destroys the window and application wrappers."""
        if not self._active:
            return
        self._active = False
        self._pending = False
        self._forced = False
        self._timer.stop()
        app = QApplication.instance()
        if app is not None:
            try:
                app.removeEventFilter(self)
            except RuntimeError:
                pass
            if self._scheme_connected:
                try:
                    app.styleHints().colorSchemeChanged.disconnect(self._system_scheme_changed)
                except (AttributeError, RuntimeError, TypeError):
                    pass
            try:
                app.aboutToQuit.disconnect(self.shutdown)
            except (RuntimeError, TypeError):
                pass
        self._scheme_connected = False
        self._window_ref = None
