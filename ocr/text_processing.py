import re

# Common Indian patterns (simplified, not exhaustive). Includes BH series and old formats.
PLATE_PATTERNS = [
    re.compile(r"^[A-Z]{2}[0-9]{1,2}[A-Z]{1,3}[0-9]{4}$"),  # Standard: MH12DE1433
    re.compile(r"^[A-Z]{2}[0-9]{1,2}[A-Z]{1,2}[0-9]{4}$"),  # DL8CAF1234-like
    re.compile(r"^[0-9]{2}BH[0-9]{4}[A-Z]{1,2}$"),           # BH series
    re.compile(r"^[A-Z]{2}[0-9]{1,2}[0-9]{4}$"),             # Older/simple
]


def normalize_text(text: str) -> str:
    if not text:
        return ""
    text = text.upper()
    text = re.sub(r"[^A-Z0-9]", "", text)
    return text


def contextual_format_correction(text: str) -> str:
    """Apply position-aware corrections only when the string looks like a standard Indian plate.
    Avoids blind global O->0 / I->1 replacements.
    """
    t = normalize_text(text)
    # Standard pattern: 2 letters, 1-2 digits, 1-3 letters, 4 digits.
    m = re.match(r"^([A-Z0-9]{2})([A-Z0-9]{1,2})([A-Z0-9]{1,3})([A-Z0-9]{4})$", t)
    if not m:
        return t
    p1, p2, p3, p4 = m.groups()

    def to_alpha(s):
        return s.replace("0", "O").replace("1", "I").replace("2", "Z").replace("5", "S").replace("8", "B")

    def to_digit(s):
        return s.replace("O", "0").replace("Q", "0").replace("D", "0").replace("I", "1").replace("L", "1").replace("Z", "2").replace("S", "5").replace("B", "8")

    p1c, p2c, p3c, p4c = to_alpha(p1), to_digit(p2), to_alpha(p3), to_digit(p4)
    cand = p1c + p2c + p3c + p4c
    if any(p.match(cand) for p in PLATE_PATTERNS):
        return cand
    return t
