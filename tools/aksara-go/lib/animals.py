"""The Dunia Hewan fact table (`facts/animals.json`): only facts found in two references are present."""

import json
import os

FACTS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "facts")

with open(os.path.join(FACTS, "animals.json"), encoding="utf-8") as _fh:
    _DATA = json.load(_fh)

ANIMALS = _DATA["animals"]
ADAPTATIONS = _DATA["adaptations"]
BY_NAME = {a["name"]: a for a in ANIMALS}
ADAPTATION_BY_TEXT = {a["text"]: a for a in ADAPTATIONS}

# topic -> {fact value: option label shown to players}
LABELS = {
    "diet": {"herbivora": "herbivora (pemakan tumbuhan)", "karnivora": "karnivora (pemakan daging)",
             "omnivora": "omnivora (pemakan segala)"},
    "habitat": {"darat": "darat", "air": "air", "darat dan air": "darat dan air"},
    "repro": {"bertelur": "bertelur", "melahirkan": "melahirkan", "bertelur dan melahirkan": "bertelur dan melahirkan"},
    "meta": {"sempurna": "metamorfosis sempurna", "tidak sempurna": "metamorfosis tidak sempurna"},
    "vertebrata": {"vertebrata": "vertebrata (bertulang belakang)",
                   "invertebrata": "invertebrata (tidak bertulang belakang)"},
    "region": {"asiatis": "Asiatis (Indonesia bagian barat)", "peralihan": "Peralihan (Indonesia bagian tengah)",
               "australis": "Australis (Indonesia bagian timur)"},
    "cls": {"mamalia": "mamalia", "aves": "aves (burung)", "reptilia": "reptilia", "amfibia": "amfibia",
            "pisces": "pisces (ikan)"},
}

INSTRUCTIONS = {
    "diet": "Hewan ini termasuk pemakan apa?",
    "habitat": "Di mana hewan ini hidup?",
    "repro": "Bagaimana hewan ini berkembang biak?",
    "meta": "Metamorfosis apa yang dialami hewan ini?",
    "vertebrata": "Hewan ini termasuk vertebrata atau invertebrata?",
    "region": "Hewan khas Indonesia ini termasuk fauna daerah mana?",
    "cls": "Hewan ini termasuk kelompok apa?",
    "adaptation": "Pilih jawaban yang benar.",
}

# Emoji added after Unicode 9 can show as empty boxes on Android 7 (minSdk 24), so they are never used.
NEWER_THAN_UNICODE_9 = {"🦒", "🦓", "🦘", "🦟", "🦗", "🪲", "🪳", "🪱", "🦧", "🪼", "🪰"}


def fact(animal, topic):
    """The option label for an animal's fact in `topic`, or None when that fact is not in the table."""
    facts = animal["facts"]
    if topic == "vertebrata":
        cls = facts.get("cls")
        if cls is None:
            return None
        return LABELS["vertebrata"]["invertebrata" if cls == "invertebrata" else "vertebrata"]
    if topic == "cls":
        cls = facts.get("cls")
        return LABELS["cls"][cls] if cls and cls != "invertebrata" else None
    value = facts.get(topic)
    return LABELS[topic][value] if value is not None else None


def explain(animal, topic):
    name, value = animal["name"], fact(animal, topic)
    return {
        "diet": f"{name} termasuk {value}.",
        "habitat": f"{name} hidup di {value}.",
        "repro": f"{name} berkembang biak dengan cara {value}.",
        "meta": f"{name} mengalami {value}.",
        "vertebrata": f"{name} termasuk hewan {value}.",
        "region": f"{name} termasuk fauna {value}.",
        "cls": f"{name} termasuk kelompok {value}.",
    }[topic]
