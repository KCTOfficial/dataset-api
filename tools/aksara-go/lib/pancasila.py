"""The Pancasila & Simbol Negara fact table (`facts/pancasila.json`)."""

import json
import os

FACTS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "facts")

with open(os.path.join(FACTS, "pancasila.json"), encoding="utf-8") as _fh:
    _DATA = json.load(_fh)

SOURCES = _DATA["sources"]
SILA = _DATA["sila"]
FACT_LIST = _DATA["facts"]
BEHAVIORS = _DATA["behaviors"]
BY_NUMBER = {s["number"]: s for s in SILA}
BY_TEXT = {s["text"]: s for s in SILA}
BY_ORDINAL = {s["ordinal"]: s for s in SILA}
BY_SYMBOL = {s["symbol"]: s for s in SILA}
FACT_BY_TEXT = {f["text"]: f for f in FACT_LIST}
BEHAVIOR_BY_TEXT = {b["text"]: b for b in BEHAVIORS}

INSTRUCTIONS = {
    "symbol>ordinal": "Lambang ini milik sila ke berapa?",
    "ordinal>symbol": "Apa lambang sila ini?",
    "ordinal>text": "Bagaimana bunyi sila ini?",
    "text>ordinal": "Kalimat ini adalah bunyi sila ke berapa?",
    "symbol>text": "Lambang ini melambangkan sila apa?",
    "text>symbol": "Apa lambang sila ini?",
    "behavior": "Perilaku ini sesuai dengan sila ke berapa?",
    "fact": "Pilih jawaban yang benar.",
}


def capitalize(text):
    return text[:1].upper() + text[1:]
