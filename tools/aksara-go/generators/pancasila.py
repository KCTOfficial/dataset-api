"""pancasila: the five sila (exact text from the Pembukaan UUD 1945), their symbols, the state symbols, and the
history of Pancasila, from `facts/pancasila.json`. Every question of a segment is emitted (a fixed, curated set);
only the option order is random. Curated: files stay `draft` until a teacher's review is recorded."""

from lib import pancasila as P

GAME_ID = "pancasila"

# segment -> list of (kind, difficulty); "fact" means every fact listed for that segment.
PLAN = {
    "sd-a": [("symbol>ordinal", 1), ("ordinal>symbol", 2), ("fact", 1), ("ordinal>text:3", 3)],
    "sd-b": [("ordinal>text", 1), ("text>ordinal", 2), ("symbol>text", 3), ("fact", 3)],
    "sd-c": [("text>symbol", 1), ("behavior", 2), ("fact", 3)],
    "smp": [("text>ordinal", 1), ("ordinal>text", 2), ("symbol>text", 2), ("fact", 3)],
}

SOURCES = [dict(source) for source in P.SOURCES.values()]


# Sila texts are long sentences: 3 options keep a question on one screen without scrolling.
SILA_TEXT_OPTIONS = 3


def _options(rng, answer, pool, count=4):
    others = [o for o in pool if o != answer]
    options = rng.sample(others, min(count - 1, len(others))) + [answer]
    rng.shuffle(options)
    return options


def _sila_question(rng, kind, sila, difficulty):
    source, target = kind.split(">")
    show = {"symbol": P.capitalize(sila["symbol"]), "ordinal": P.capitalize(sila["ordinal"]), "text": sila["text"]}
    pools = {"symbol": [s["symbol"] for s in P.SILA], "ordinal": [s["ordinal"] for s in P.SILA],
             "text": [s["text"] for s in P.SILA]}
    answer = sila[target]
    return {"difficulty": difficulty,
            "prompt": {"instruction": P.INSTRUCTIONS[kind], "text": show[source]},
            "answer": answer,
            "payload": {"options": _options(rng, answer, pools[target], SILA_TEXT_OPTIONS if target == "text" else 4)},
            "explanation": f"{P.capitalize(sila['ordinal'])}, {sila['text']}, dilambangkan dengan {sila['symbol']}."}


def questions(rng, segment):
    out = []
    for kind, difficulty in PLAN[segment]:
        if kind == "fact":
            for fact in P.FACT_LIST:
                if segment in fact["segments"]:
                    options = list(fact["options"])
                    rng.shuffle(options)
                    out.append({"difficulty": difficulty,
                                "prompt": {"instruction": P.INSTRUCTIONS["fact"], "text": fact["text"]},
                                "answer": fact["answer"], "payload": {"options": options},
                                "explanation": fact["explanation"]})
        elif kind == "behavior":
            for item in P.BEHAVIORS:
                sila = P.BY_NUMBER[item["sila"]]
                out.append({"difficulty": difficulty,
                            "prompt": {"instruction": P.INSTRUCTIONS["behavior"], "text": item["text"]},
                            "answer": sila["ordinal"],
                            "payload": {"options": _options(rng, sila["ordinal"], [s["ordinal"] for s in P.SILA])},
                            "explanation": f"Perilaku ini sesuai dengan {sila['ordinal']}: {sila['text']}."})
        else:
            base, _, only = kind.partition(":")
            for sila in P.SILA:
                if not only or sila["number"] == int(only):
                    out.append(_sila_question(rng, base, sila, difficulty))
    return out


TARGETS = {segment: len(questions(__import__("random").Random(0), segment)) for segment in PLAN}


def featured(rng, segment):
    return questions(rng, segment)


def generate(rng, segment, difficulty):
    return None
