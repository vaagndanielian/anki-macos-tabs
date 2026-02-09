"""Pure ctypes bridge to macOS ObjC runtime for NSWindow tab grouping.

No dependencies beyond stdlib. Uses objc_msgSend directly.
Only works on macOS (darwin). Import guarded in __init__.py.
"""

import ctypes
import ctypes.util

# Load Objective-C runtime
_lib = ctypes.cdll.LoadLibrary(ctypes.util.find_library("objc"))

_lib.objc_getClass.restype = ctypes.c_void_p
_lib.objc_getClass.argtypes = [ctypes.c_char_p]

_lib.sel_registerName.restype = ctypes.c_void_p
_lib.sel_registerName.argtypes = [ctypes.c_char_p]


def _send(obj, sel, *args, argtypes=None, restype=ctypes.c_void_p):
    """Send an Objective-C message via objc_msgSend."""
    if not obj:
        return None
    s = _lib.sel_registerName(sel if isinstance(sel, bytes) else sel.encode())
    at = [ctypes.c_void_p, ctypes.c_void_p]
    if argtypes:
        at.extend(argtypes)
    _lib.objc_msgSend.argtypes = at
    _lib.objc_msgSend.restype = restype
    return _lib.objc_msgSend(ctypes.c_void_p(obj), s, *args)


def _nsstr(s):
    """Create an NSString from a Python string."""
    cls = _lib.objc_getClass(b"NSString")
    return _send(cls, b"stringWithUTF8String:", s.encode("utf-8"),
                 argtypes=[ctypes.c_char_p])


# --- Public API ---

def get_nswindow(widget):
    """Get NSWindow pointer from a QWidget. Returns int or None.

    Calls winId() which forces native window creation, then
    sends [NSView window] to get the parent NSWindow.
    """
    try:
        view_ptr = int(widget.winId())
        return _send(view_ptr, b"window")
    except Exception:
        return None


def configure_for_tabbing(nswin, tab_id):
    """Set tabbingIdentifier and tabbingMode=preferred on an NSWindow."""
    ns_id = _nsstr(tab_id)
    _send(nswin, b"setTabbingIdentifier:", ctypes.c_void_p(ns_id),
          argtypes=[ctypes.c_void_p], restype=None)
    # NSWindowTabbingModePreferred = 2
    _send(nswin, b"setTabbingMode:", ctypes.c_long(2),
          argtypes=[ctypes.c_long], restype=None)


def add_tab(primary, child, ordered=1):
    """Call [primary addTabbedWindow:child ordered:above].

    ordered: 1 = NSWindowAbove, -1 = NSWindowBelow
    """
    _send(primary, b"addTabbedWindow:ordered:",
          ctypes.c_void_p(child), ctypes.c_long(ordered),
          argtypes=[ctypes.c_void_p, ctypes.c_long], restype=None)


def set_tab_title(nswin, title):
    """Set NSWindowTab.title (macOS 10.13+)."""
    tab = _send(nswin, b"tab")
    if tab:
        ns_title = _nsstr(title)
        _send(tab, b"setTitle:", ctypes.c_void_p(ns_title),
              argtypes=[ctypes.c_void_p], restype=None)
