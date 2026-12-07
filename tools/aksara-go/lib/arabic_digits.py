"""Arabic digits as used in the Qur'an and Arabic script (U+0660-U+0669), written left to right like
everyday digits: ٣٠٥ is 305. The Persian forms (U+06F0-U+06F9) are never used."""

DIGITS = "٠١٢٣٤٥٦٧٨٩"
_TO_ARABIC = str.maketrans("0123456789", DIGITS)
_FROM_ARABIC = str.maketrans(DIGITS, "0123456789")


def to_arabic(n):
    """Canonical Arabic-digit string of a non-negative integer."""
    if not isinstance(n, int) or isinstance(n, bool) or n < 0:
        raise ValueError(f"unsupported number: {n!r}")
    return str(n).translate(_TO_ARABIC)


def is_arabic(text):
    return isinstance(text, str) and text != "" and all(c in DIGITS for c in text)


def from_arabic(text):
    """Integer value of a canonical Arabic-digit string (no leading zeros), or None."""
    if not is_arabic(text):
        return None
    value = int(text.translate(_FROM_ARABIC))
    return value if to_arabic(value) == text else None


def contains_arabic(text):
    return isinstance(text, str) and any(c in DIGITS for c in text)
