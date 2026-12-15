"""Key-name helpers: convert human / Qt key sequences ("Ctrl+Alt+N") to pynput."""

ALIASES = {
    "ctrl": "ctrl", "control": "ctrl", "strg": "ctrl",
    "alt": "alt", "altgr": "alt_gr",
    "shift": "shift",
    "meta": "cmd", "win": "cmd", "windows": "cmd", "cmd": "cmd", "super": "cmd",
    "enter": "enter", "return": "enter",
    "esc": "esc", "escape": "esc",
    "space": "space", "spatie": "space",
    "tab": "tab",
    "backspace": "backspace", "bs": "backspace",
    "del": "delete", "delete": "delete",
    "ins": "insert", "insert": "insert",
    "home": "home", "end": "end",
    "pgup": "page_up", "pageup": "page_up",
    "pgdown": "page_down", "pgdn": "page_down", "pagedown": "page_down",
    "up": "up", "down": "down", "left": "left", "right": "right",
    "capslock": "caps_lock", "print": "print_screen", "printscreen": "print_screen",
    "menu": "menu", "pause": "pause", "numlock": "num_lock", "scrolllock": "scroll_lock",
}
for _i in range(1, 21):
    ALIASES[f"f{_i}"] = f"f{_i}"

MODIFIERS = {"ctrl", "alt", "alt_gr", "shift", "cmd"}


def split_combo(text: str):
    text = (text or "").strip()
    if not text:
        return []
    if text.endswith("++"):
        parts = text[:-2].split("+") + ["+"]
    else:
        parts = text.split("+")
    return [p.strip() for p in parts if p.strip()]


def _norm(part: str) -> str:
    if len(part) == 1:
        return part.lower()
    key = part.lower().replace(" ", "")
    if key not in ALIASES:
        raise ValueError(f"Onbekende toets: '{part}'")
    return ALIASES[key]


def to_pynput_hotkey(text: str) -> str:
    """'Ctrl+Alt+N' -> '<ctrl>+<alt>+n' (format of pynput.keyboard.GlobalHotKeys)."""
    parts = [_norm(p) for p in split_combo(text)]
    if not parts:
        raise ValueError("Lege sneltoets")
    return "+".join(p if len(p) == 1 else f"<{p}>" for p in parts)


def to_keys(text: str):
    from pynput.keyboard import Key, KeyCode
    keys = []
    for part in split_combo(text):
        name = _norm(part)
        keys.append(KeyCode.from_char(name) if len(name) == 1 else getattr(Key, name))
    return keys


def press_combo(controller, text: str):
    keys = to_keys(text)
    for k in keys:
        controller.press(k)
    for k in reversed(keys):
        controller.release(k)
