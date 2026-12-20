"""rambu-keselamatan: traffic lights, Indonesian traffic sign groups (color and purpose), signs by name,
national emergency numbers, and pedestrian crossings, from `facts/rambu.json`. Every question of a segment is
emitted (a fixed, curated set); only option order is random. Curated: stays `draft` until a teacher's review."""

from lib import rambu as R

GAME_ID = "rambu-keselamatan"

EASY_NUMBERS = ["110", "113", "118", "112"]

PLAN = {
    "sd-a": [("light>meaning", 1), ("meaning>light", 1), ("single:lightCount", 1), ("number>service:easy", 2),
             ("service>number:easy", 2), ("single:zebra", 2), ("look>group", 3), ("sign>group:easy", 3)],
    "sd-b": [("number>service", 1), ("service>number", 2), ("look>group", 2), ("group>base", 3), ("single:petunjukJurusan", 3),
             ("purpose>group", 3), ("group>purpose", 4), ("sign>base:easy", 4)],
    "sd-c": [("look>group", 1), ("group>base", 2), ("single:petunjukJurusan", 2), ("purpose>group", 2), ("group>purpose", 3),
             ("sign>group:hard", 3), ("sign>base:hard", 4)],
}

SOURCES = [dict(source) for source in R.SOURCES.values()]


def _options(rng, answer, pool):
    others = [o for o in pool if o != answer]
    options = rng.sample(others, min(3, len(others))) + [answer]
    rng.shuffle(options)
    return options


def _q(rng, difficulty, kind, text, answer, pool, explanation):
    return {"difficulty": difficulty, "prompt": {"instruction": R.INSTRUCTIONS[kind], "text": text},
            "answer": answer, "payload": {"options": _options(rng, answer, pool)}, "explanation": explanation}


def questions(rng, segment):
    out = []
    groups = list(R.GROUPS.values())
    for spec, d in PLAN[segment]:
        kind, _, only = spec.partition(":")
        if kind == "single":
            item = R.DATA[only]
            options = list(item["options"])
            rng.shuffle(options)
            out.append({"difficulty": d, "prompt": {"instruction": R.INSTRUCTIONS["single"], "text": item["text"]},
                        "answer": item["answer"], "payload": {"options": options}, "explanation": item["explanation"]})
        elif kind in ("light>meaning", "meaning>light"):
            for light in R.LIGHTS:
                explanation = f"Lampu {light['color']} berarti {light['meaning']}."
                if kind == "light>meaning":
                    out.append(_q(rng, d, kind, f"Lampu {light['color']}", light["meaning"],
                                  [l["meaning"] for l in R.LIGHTS], explanation))
                else:
                    out.append(_q(rng, d, kind, R.capitalize(light["meaning"]), light["color"],
                                  [l["color"] for l in R.LIGHTS], explanation))
        elif kind in ("number>service", "service>number"):
            for item in R.EMERGENCY:
                if only == "easy" and item["number"] not in EASY_NUMBERS:
                    continue
                explanation = f"Nomor {item['number']} adalah nomor darurat untuk {item['service']}."
                umbrella = item["number"] == R.UMBRELLA_NUMBER
                if kind == "number>service":
                    if umbrella:
                        continue  # 112 also reaches every other service: no single defensible answer
                    out.append(_q(rng, d, kind, f"Nomor {item['number']}", item["service"],
                                  [e["service"] for e in R.EMERGENCY if e["number"] != R.UMBRELLA_NUMBER],
                                  explanation))
                else:
                    pool = [e["number"] for e in R.EMERGENCY if umbrella or e["number"] != R.UMBRELLA_NUMBER]
                    out.append(_q(rng, d, kind, R.capitalize(item["service"]), item["number"], pool, explanation))
        elif kind in ("look>group", "group>base", "purpose>group", "group>purpose"):
            for g in groups:
                if kind == "look>group":
                    out.append(_q(rng, d, kind, R.capitalize(g["look"]), g["label"], R.GROUP_LABELS,
                                  f"{R.capitalize(g['label'])} memiliki {g['look']}."))
                elif kind == "group>base":
                    if g["base"] not in R.UNIQUE_BASE_GROUPS_BASES:
                        continue  # rambu petunjuk can also be blue or brown: no single defensible base color
                    out.append(_q(rng, d, kind, R.capitalize(g["label"]), g["base"], R.BASE_COLORS,
                                  f"{R.capitalize(g['label'])} memiliki {g['look']}."))
                elif kind == "purpose>group":
                    out.append(_q(rng, d, kind, R.capitalize(g["purpose"]), g["label"], R.GROUP_LABELS,
                                  f"{R.capitalize(g['label'])} digunakan untuk {g['purpose']}."))
                else:
                    out.append(_q(rng, d, kind, R.capitalize(g["label"]), g["purpose"],
                                  [x["purpose"] for x in groups],
                                  f"{R.capitalize(g['label'])} digunakan untuk {g['purpose']}."))
        else:  # sign>group, sign>base
            for sign in R.SIGNS:
                if sign["level"] != only:
                    continue
                g = R.GROUPS[sign["group"]]
                explanation = f"Rambu \"{sign['name']}\" termasuk {g['label']}, dengan {g['look']}."
                if kind == "sign>group":
                    out.append(_q(rng, d, kind, sign["name"], g["label"], R.GROUP_LABELS, explanation))
                else:
                    out.append(_q(rng, d, kind, sign["name"], g["base"], R.BASE_COLORS, explanation))
    return out


TARGETS = {segment: len(questions(__import__("random").Random(0), segment)) for segment in PLAN}


def featured(rng, segment):
    return questions(rng, segment)


def generate(rng, segment, difficulty):
    return None
