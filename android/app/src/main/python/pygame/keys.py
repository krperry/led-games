"""The key numbers of pygame, and how Android calls the same keys."""
F = 1 << 30                              # keys that make no character
K_BACKSPACE, K_TAB, K_RETURN, K_ESCAPE, K_SPACE = 8, 9, 13, 27, 32
K_QUOTE, K_COMMA, K_MINUS, K_PERIOD, K_SLASH = 39, 44, 45, 46, 47
KSCAN_GRAVE = 53                         # the place of the key above Tab
K_SEMICOLON, K_EQUALS, K_LEFTBRACKET, K_BACKSLASH = 59, 61, 91, 92
K_RIGHTBRACKET, K_BACKQUOTE, K_DELETE = 93, 96, 127
K_CAPSLOCK = F | 57
for _n in range(12):
    globals()[f"K_F{_n + 1}"] = F | (58 + _n)
K_INSERT, K_HOME, K_PAGEUP = F | 73, F | 74, F | 75
K_END, K_PAGEDOWN = F | 77, F | 78
K_RIGHT, K_LEFT, K_DOWN, K_UP = F | 79, F | 80, F | 81, F | 82
K_NUMLOCKCLEAR = F | 83
K_KP_DIVIDE, K_KP_MULTIPLY, K_KP_MINUS, K_KP_PLUS, K_KP_ENTER = (
    F | n for n in range(84, 89))
for _n in range(1, 10):
    globals()[f"K_KP{_n}"] = globals()[f"K_KP_{_n}"] = F | (88 + _n)
K_KP0 = K_KP_0 = F | 98
K_KP_PERIOD, K_KP_EQUALS = F | 99, F | 103
K_LCTRL, K_LSHIFT, K_LALT, K_LGUI = (F | n for n in range(224, 228))
K_RCTRL, K_RSHIFT, K_RALT, K_RGUI = (F | n for n in range(228, 232))
for _c in "abcdefghijklmnopqrstuvwxyz0123456789":
    globals()[f"K_{_c}"] = ord(_c)

KMOD_NONE, KMOD_SHIFT, KMOD_CTRL, KMOD_ALT = 0, 3, 0xC0, 0x300
KMOD_LSHIFT, KMOD_RSHIFT = 1, 2

NAMES = {K_RETURN: "return", K_ESCAPE: "escape", K_SPACE: "space",
         K_BACKSPACE: "backspace", K_TAB: "tab", K_DELETE: "delete",
         K_UP: "up", K_DOWN: "down", K_LEFT: "left", K_RIGHT: "right",
         K_HOME: "home", K_END: "end", K_KP_ENTER: "enter",
         **{ord(c): c for c in "abcdefghijklmnopqrstuvwxyz0123456789"},
         **{F | (58 + n): f"f{n + 1}" for n in range(12)}}

# Android's number for a key: ours.
FROM_ANDROID = {
    **{29 + n: ord("a") + n for n in range(26)},
    **{7 + n: ord("0") + n for n in range(10)},
    **{131 + n: F | (58 + n) for n in range(12)},
    **{145 + n: F | (88 + n) for n in range(1, 10)}, 144: K_KP0,
    19: K_UP, 20: K_DOWN, 21: K_LEFT, 22: K_RIGHT, 23: K_RETURN,
    55: K_COMMA, 56: K_PERIOD, 57: K_LALT, 58: K_RALT, 59: K_LSHIFT,
    60: K_RSHIFT, 61: K_TAB, 62: K_SPACE, 66: K_RETURN, 67: K_BACKSPACE,
    68: K_BACKQUOTE, 69: K_MINUS, 70: K_EQUALS, 71: K_LEFTBRACKET,
    72: K_RIGHTBRACKET, 73: K_BACKSLASH, 74: K_SEMICOLON, 75: K_QUOTE,
    76: K_SLASH, 92: K_PAGEUP, 93: K_PAGEDOWN, 111: K_ESCAPE,
    112: K_DELETE, 113: K_LCTRL, 114: K_RCTRL, 115: K_CAPSLOCK,
    117: K_LGUI, 118: K_RGUI, 122: K_HOME, 123: K_END, 124: K_INSERT,
    143: K_NUMLOCKCLEAR, 154: K_KP_DIVIDE, 155: K_KP_MULTIPLY,
    156: K_KP_MINUS, 157: K_KP_PLUS, 158: K_KP_PERIOD, 160: K_KP_ENTER,
    161: K_KP_EQUALS}
