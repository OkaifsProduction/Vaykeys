"""Global hotkey (works while Word or Outlook has the focus).

On Windows Vaykeys registers the hotkey with the operating system itself
(RegisterHotKey). That is the most reliable way, and Windows tells us when
another program already uses the same combination. Elsewhere pynput is used.

Callbacks run on a background thread; Vaykeys hands them to the Qt main
thread with a signal.
"""
import threading

from . import winapi
from .keys import split_combo, to_pynput_hotkey, _norm

WM_HOTKEY, WM_QUIT = 0x0312, 0x0012
MOD_ALT, MOD_CONTROL, MOD_SHIFT, MOD_WIN, MOD_NOREPEAT = 0x1, 0x2, 0x4, 0x8, 0x4000
ERROR_HOTKEY_ALREADY_REGISTERED = 1409

_MODS = {"ctrl": MOD_CONTROL, "alt": MOD_ALT, "shift": MOD_SHIFT, "cmd": MOD_WIN,
         "alt_gr": MOD_CONTROL | MOD_ALT}
_VK = {"enter": 0x0D, "esc": 0x1B, "space": 0x20, "tab": 0x09, "backspace": 0x08,
       "delete": 0x2E, "insert": 0x2D, "home": 0x24, "end": 0x23, "page_up": 0x21,
       "page_down": 0x22, "up": 0x26, "down": 0x28, "left": 0x25, "right": 0x27,
       "pause": 0x13, "print_screen": 0x2C, "menu": 0x5D, "caps_lock": 0x14,
       "num_lock": 0x90, "scroll_lock": 0x91}
_VK.update({f"f{i}": 0x6F + i for i in range(1, 25)})


def to_windows_hotkey(text):
    """'Ctrl+Alt+B' -> (modifiers, virtual key code) for RegisterHotKey."""
    mods, vk = 0, None
    for part in split_combo(text):
        name = _norm(part)
        if name in _MODS:
            mods |= _MODS[name]
        elif name in _VK:
            vk = _VK[name]
        elif len(name) == 1 and (name.isascii() and name.isalnum()):
            vk = ord(name.upper())
        elif len(name) == 1:
            import ctypes
            code = ctypes.windll.user32.VkKeyScanW(ord(name))
            if code == -1 or code & 0xFF == 0xFF:
                raise ValueError(f"Onbekende toets: '{part}'")
            vk = code & 0xFF
        else:
            raise ValueError(f"Onbekende toets: '{part}'")
    if vk is None:
        raise ValueError("Er ontbreekt een gewone toets (bv. de B in Ctrl+Alt+B).")
    return mods, vk


class _WindowsHotkey(threading.Thread):
    """Registers one hotkey and waits for it in its own Windows message loop."""

    def __init__(self, text, callback):
        super().__init__(daemon=True, name="Vaykeys-sneltoets")
        self.mods, self.vk = to_windows_hotkey(text)
        self.text, self.callback = text, callback
        self.ready = threading.Event()
        self.error = None
        self.thread_id = None

    def run(self):
        import ctypes
        from ctypes import wintypes
        user32 = ctypes.WinDLL("user32", use_last_error=True)
        kernel32 = ctypes.WinDLL("kernel32")
        user32.RegisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int, wintypes.UINT, wintypes.UINT]
        user32.GetMessageW.argtypes = [ctypes.POINTER(wintypes.MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT]
        self.thread_id = kernel32.GetCurrentThreadId()
        msg = wintypes.MSG()
        user32.PeekMessageW(ctypes.byref(msg), None, 0, 0, 0)  # make sure this thread has a message queue
        if not user32.RegisterHotKey(None, 1, self.mods | MOD_NOREPEAT, self.vk):
            code = ctypes.get_last_error()
            if code == ERROR_HOTKEY_ALREADY_REGISTERED:
                self.error = (f"⚠  {self.text} wordt al gebruikt door een ander programma (bv. AutoHotkey). "
                              "Sluit dat programma, of herstart de computer, en start Vaykeys opnieuw.")
            else:
                self.error = f"⚠  {self.text} kon niet ingesteld worden (Windows-foutcode {code})."
            self.ready.set()
            return
        self.ready.set()
        try:
            while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
                if msg.message == WM_HOTKEY:
                    try:
                        self.callback()
                    except Exception:
                        pass
        finally:
            user32.UnregisterHotKey(None, 1)

    def stop(self):
        if self.thread_id and self.is_alive():
            import ctypes
            ctypes.windll.user32.PostThreadMessageW(self.thread_id, WM_QUIT, 0, 0)
            self.join(1.0)


class HotkeyManager:
    def __init__(self):
        self.listener = None
        self.windows = []

    def apply(self, mapping):
        """mapping: {"Ctrl+Alt+B": callback}. Returns a list of error strings."""
        self.stop()
        errors = []
        if winapi.IS_WINDOWS:
            for human, callback in mapping.items():
                if not human:
                    continue
                try:
                    hk = _WindowsHotkey(human, callback)
                except ValueError as exc:
                    errors.append(f"⚠  {human}: {exc}")
                    continue
                hk.start()
                hk.ready.wait(3.0)
                if hk.error:
                    errors.append(hk.error)
                else:
                    self.windows.append(hk)
            return errors

        converted = {}
        for human, callback in mapping.items():
            if not human:
                continue
            try:
                key = to_pynput_hotkey(human)
            except ValueError as exc:
                errors.append(f"⚠  {human}: {exc}")
                continue
            converted.setdefault(key, callback)
        if converted:
            from pynput import keyboard
            self.listener = keyboard.GlobalHotKeys(converted)
            self.listener.daemon = True
            self.listener.start()
        return errors

    def stop(self):
        for hk in self.windows:
            hk.stop()
        self.windows = []
        if self.listener:
            self.listener.stop()
            self.listener = None
