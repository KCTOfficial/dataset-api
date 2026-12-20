"""The Tebak Bendera fact table (`facts/countries.json`) and look-alike flag groups.

Each row: ISO 3166-1 alpha-2 `code`, Indonesian `name`, `continent` (None when it has more than one
defensible answer), familiarity `tier` (1 = familiar, used from sd-a), and the names each source gave."""

import json
import os

FACTS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "facts")
CONTINENTS = ["Asia", "Afrika", "Eropa", "Amerika Utara", "Amerika Selatan", "Australia dan Oseania"]


def _load(name):
    with open(os.path.join(FACTS, name), encoding="utf-8") as fh:
        return json.load(fh)


COUNTRIES = _load("countries.json")
BY_CODE = {c["code"]: c for c in COUNTRIES}
BY_NAME = {c["name"]: c for c in COUNTRIES}
LOOKALIKE_GROUPS = [frozenset(g) for g in _load("flag_lookalikes.json")["groups"]]


def flag(code):
    """The regional-indicator emoji for an ISO alpha-2 code, e.g. JP -> 🇯🇵."""
    if not (isinstance(code, str) and len(code) == 2 and code.isascii() and code.isupper()):
        raise ValueError(f"bad code {code!r}")
    return "".join(chr(0x1F1E6 + ord(c) - ord("A")) for c in code)


def code_of_flag(emoji):
    """ISO code for a flag emoji, or None."""
    if not isinstance(emoji, str) or len(emoji) != 2:
        return None
    letters = [ord(c) - 0x1F1E6 for c in emoji]
    if not all(0 <= n < 26 for n in letters):
        return None
    return "".join(chr(ord("A") + n) for n in letters)


BY_FLAG = {flag(c["code"]): c for c in COUNTRIES}


def lookalikes(code_a, code_b):
    return any(code_a in g and code_b in g for g in LOOKALIKE_GROUPS)
