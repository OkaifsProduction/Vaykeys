"""Small Windows window-management helpers (ctypes, no extra dependencies)."""
import platform
import time

IS_WINDOWS = platform.system() == "Windows"


def _require_windows():
    if not IS_WINDOWS:
        raise RuntimeError("Vensterbeheer werkt alleen op Windows.")


def list_windows():
    """Return [(hwnd, title)] for visible top-level windows with a title."""
    _require_windows()
    import ctypes
    from ctypes import wintypes
    user32 = ctypes.windll.user32
    result = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def callback(hwnd, _):
        if user32.IsWindowVisible(hwnd):
            length = user32.GetWindowTextLengthW(hwnd)
            if length:
                buf = ctypes.create_unicode_buffer(length + 1)
                user32.GetWindowTextW(hwnd, buf, length + 1)
                result.append((hwnd, buf.value))
        return True

    user32.EnumWindows(callback, 0)
    return result


def find_window(title_part: str):
    needle = title_part.casefold().strip()
    for hwnd, title in list_windows():
        if needle in title.casefold():
            return hwnd, title
    return None, None


def activate(hwnd):
    """Bring *hwnd* to the front and give it the keyboard focus.

    Windows only lets the foreground thread hand over focus, so Vaykeys briefly
    attaches its input to that thread (no extra key presses are sent).
    """
    _require_windows()
    import ctypes
    from ctypes import wintypes
    user32, kernel32 = ctypes.windll.user32, ctypes.windll.kernel32
    user32.GetForegroundWindow.restype = wintypes.HWND
    user32.SetForegroundWindow.argtypes = [wintypes.HWND]
    user32.BringWindowToTop.argtypes = [wintypes.HWND]
    user32.IsIconic.argtypes = [wintypes.HWND]
    user32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
    user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.c_void_p]
    if user32.IsIconic(hwnd):
        user32.ShowWindow(hwnd, 9)  # SW_RESTORE
    fg = user32.GetForegroundWindow()
    fg_thread = user32.GetWindowThreadProcessId(fg, None) if fg else 0
    me = kernel32.GetCurrentThreadId()
    attached = bool(fg_thread and fg_thread != me and user32.AttachThreadInput(fg_thread, me, True))
    try:
        user32.BringWindowToTop(hwnd)
        return bool(user32.SetForegroundWindow(hwnd))
    finally:
        if attached:
            user32.AttachThreadInput(fg_thread, me, False)


def wait_window(title_part: str, timeout: float = 10.0, abort=None):
    deadline = time.time() + timeout
    while time.time() < deadline:
        if abort is not None and abort.is_set():
            return None, None
        hwnd, title = find_window(title_part)
        if hwnd:
            return hwnd, title
        time.sleep(0.2)
    return None, None


def foreground_window():
    if not IS_WINDOWS:
        return None
    import ctypes
    from ctypes import wintypes
    user32 = ctypes.windll.user32
    user32.GetForegroundWindow.restype = wintypes.HWND
    return user32.GetForegroundWindow()


def process_name(hwnd):
    """'OUTLOOK.EXE', 'olk.exe', 'WINWORD.EXE', ... for the program that owns *hwnd* ('' if unknown)."""
    if not (IS_WINDOWS and hwnd):
        return ""
    import ctypes
    from ctypes import wintypes
    user32, kernel32 = ctypes.WinDLL("user32"), ctypes.WinDLL("kernel32")  # own copies: own argtypes
    user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
    kernel32.OpenProcess.restype = wintypes.HANDLE
    pid = wintypes.DWORD()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    handle = kernel32.OpenProcess(0x1000, False, pid.value)  # PROCESS_QUERY_LIMITED_INFORMATION
    if not handle:
        return ""
    try:
        buf = ctypes.create_unicode_buffer(1024)
        size = wintypes.DWORD(len(buf))
        if kernel32.QueryFullProcessImageNameW(handle, 0, buf, ctypes.byref(size)):
            return buf.value.replace("/", "\\").rsplit("\\", 1)[-1]
        return ""
    finally:
        kernel32.CloseHandle(handle)
