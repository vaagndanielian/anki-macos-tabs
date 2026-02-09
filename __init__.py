"""Native macOS Tab Grouping for Anki.

Uses NSWindow.addTabbedWindow API via pure ctypes ObjC bridge.
Browser, AddCards, EditCurrent appear as native macOS tabs
alongside the main Anki window — like Finder/Terminal tabs.

macOS 10.13+ required (Anki Qt6 requires 10.14.4+, so always met).
No dependencies beyond stdlib.
"""

import sys

if sys.platform != "darwin":
    raise ImportError("This addon only works on macOS")

from . import objc_bridge as _objc
from aqt import mw, dialogs, gui_hooks
from aqt.qt import QTimer

_TAB_ID = "net.ankiweb.native-tabs"

# Only QMainWindow-based dialogs can be natively tabbed.
# QDialog-based ones (DeckStats, Preferences, etc.) use NSPanel
# which doesn't support tab grouping reliably.
_TABBABLE = {
    "Browser": "Browse",
    "AddCards": "Add",
    "EditCurrent": "Edit Current",
}

_main_nswin = None
_active = {}  # dialog_name -> nswindow_ptr


def _init_main():
    """Configure Anki's main window for native tab grouping."""
    global _main_nswin
    try:
        _main_nswin = _objc.get_nswindow(mw)
        if _main_nswin:
            _objc.configure_for_tabbing(_main_nswin, _TAB_ID)
            _objc.set_tab_title(_main_nswin, "Anki")
    except Exception as e:
        print(f"[native-tabs] main window init failed: {e}")


def _tab_window(name, widget):
    """Add a dialog window as a native macOS tab."""
    if not _main_nswin or name in _active:
        return
    try:
        nswin = _objc.get_nswindow(widget)
        if not nswin:
            return
        _objc.configure_for_tabbing(nswin, _TAB_ID)
        _objc.add_tab(_main_nswin, nswin)
        _objc.set_tab_title(nswin, _TABBABLE.get(name, name))
        _active[name] = nswin
    except Exception as e:
        print(f"[native-tabs] failed to tab {name}: {e}")


# --- Pre-show hooks (flash-free for Browser & AddCards) ---
# These fire BEFORE show(), so the window appears directly as a tab.
# winId() forces native window creation even before show().

def _on_browser_will_show(browser):
    _tab_window("Browser", browser)


def _on_addcards_did_init(addcards):
    _tab_window("AddCards", addcards)


# --- Post-show fallback (for EditCurrent and any missed windows) ---
# dialog_manager_did_open_dialog fires AFTER show().
# QTimer.singleShot(0) ensures native window is fully set up.

def _on_dialog_opened(mgr, name, instance):
    if name in _TABBABLE and name not in _active:
        QTimer.singleShot(0, lambda: _tab_window(name, instance))


# --- Cleanup on dialog close ---

_orig_mark_closed = dialogs.markClosed


def _hooked_mark_closed(name):
    result = _orig_mark_closed(name)
    _active.pop(name, None)
    return result


dialogs.markClosed = _hooked_mark_closed

# --- Register hooks ---

gui_hooks.profile_did_open.append(lambda *a: _init_main())
gui_hooks.browser_will_show.append(_on_browser_will_show)
gui_hooks.add_cards_did_init.append(_on_addcards_did_init)
gui_hooks.dialog_manager_did_open_dialog.append(_on_dialog_opened)
