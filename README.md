# anki-macos-tabs

Native macOS tab grouping for Anki. Browser, Add, and Edit Current appear as real macOS tabs — the same kind you see in Finder, Terminal, and Safari.

![macOS](https://img.shields.io/badge/macOS-only-black?logo=apple) ![Anki](https://img.shields.io/badge/Anki-Qt6-blue) ![License](https://img.shields.io/badge/license-MIT-green) ![Dependencies](https://img.shields.io/badge/dependencies-none-brightgreen)

## Why

Anki 2.1.50+ moved to Qt6, which broke the macOS system preference "Prefer tabs when opening documents." Since then, Browser, Add Cards, and Edit Current open as separate floating windows. Existing workarounds use fake Qt tab bars with synced window geometry — it works, but feels off (glitchy drag, no system shortcuts, no tab overview).

This addon uses the real `NSWindow.addTabbedWindow` API through a pure ctypes bridge to the Objective-C runtime. No PyObjC, no compiled extensions, no dependencies.

## What you get

- Native macOS tab bar (identical to Finder/Terminal)
- Keyboard shortcuts work out of the box: `Cmd+Shift+]` / `Cmd+Shift+[` to switch tabs
- Drag tabs to reorder or pull out into separate windows
- Tab overview with `Cmd+Shift+\`
- Each tab keeps its own toolbar and menu bar
- Zero-flash tab creation for Browser and Add Cards (pre-show hooks)
- Automatic cleanup when dialogs close

## Tabbed windows

| Dialog | Tab title | Hook |
|--------|-----------|------|
| Main window | Anki | profile load |
| Browser | Browse | `browser_will_show` (pre-show) |
| Add Cards | Add | `add_cards_did_init` (pre-show) |
| Edit Current | Edit Current | `dialog_manager_did_open_dialog` (post-show) |

Only `QMainWindow`-based dialogs are supported. `QDialog`-based windows (Stats, Preferences) use `NSPanel` under the hood, which doesn't support native tab grouping.

## Install

### Manual

1. Find your addons folder: Anki menu → Tools → Add-ons → View Files, or:
   ```
   ~/Library/Application Support/Anki2/addons21/
   ```
2. Create a folder (any name, e.g. `native_tabs`) and copy `__init__.py` and `objc_bridge.py` into it
3. Restart Anki

### From source

```bash
git clone https://github.com/vaagndanielian/anki-macos-tabs.git
ln -s "$(pwd)/anki-macos-tabs" ~/Library/Application\ Support/Anki2/addons21/native_tabs
```

> If you have the **Tabbed Anki** addon installed, disable it first — both addons manage the same windows and will conflict.

## Requirements

- macOS 10.13+ (High Sierra or later)
- Anki 2.1.50+ with Qt6

## How it works

The addon bridges Qt and AppKit through the Objective-C runtime:

1. `QWidget.winId()` returns a pointer to the underlying `NSView`
2. `[NSView window]` gives us the `NSWindow`
3. We set `tabbingIdentifier` and `tabbingMode` on each window
4. `[NSWindow addTabbedWindow:ordered:]` merges them into a native tab group

All ObjC calls go through `objc_msgSend` via Python's `ctypes` — no PyObjC or compiled C extensions needed. The bridge is ~80 lines of pure Python.

## Compatibility

This addon hooks into Anki's dialog system using official `gui_hooks` and a minimal `markClosed` wrapper for cleanup. It does not monkey-patch dialog classes or modify window creation.

## License

MIT
