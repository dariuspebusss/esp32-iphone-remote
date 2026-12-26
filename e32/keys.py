"""US HID keyboard usages. Validate an entire string before sending its first key."""
NAMES = dict(enter=40, escape=41, backspace=42, tab=43, space=44, right=79,
             left=80, down=81, up=82, delete=76)
US = {c: (0, n) for n, c in enumerate("abcdefghijklmnopqrstuvwxyz", 4)}
US.update({c.upper(): (2, n) for n, c in enumerate("abcdefghijklmnopqrstuvwxyz", 4)})
for offset, normal, shifted in [
    (30, "1234567890", "!@#$%^&*()"),
    (45, "-=[]\\", "_+{}|"),
    (51, ";'\x60,./", ':"~<>?'),
]:
    for mod, row in [(0, normal), (2, shifted)]:
        US.update({c: (mod, i) for i, c in enumerate(row, offset)})
US[" "] = (0, 44)


def encode(text):
    if not isinstance(text, str) or not 1 <= len(text) <= 500 or any(c not in US for c in text):
        raise ValueError("Use 1–500 printable US ASCII characters. Send Enter separately.")
    return [US[c] for c in text]
