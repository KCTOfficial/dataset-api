"""ragam-angka: convert between everyday digits, Arabic digits (U+0660-U+0669), and Roman numerals.

Every question shows Arabic digits. Directions and how they are answered:
  arab -> biasa   NUMPAD (4 options in sd-a)          "Angka Arab ini sama dengan angka berapa?"
  biasa -> arab   MULTI_CHOICE, 4 Arabic options
  romawi -> arab  MULTI_CHOICE, 4 Arabic options
  arab -> romawi  TILE_BANK, Roman letters as tiles
  compare         COMPARE between two different systems (sd-a: Arabic vs everyday; smp: any pair)
"""

from generators.common import numeric_options
from lib import arabic_digits, roman

GAME_ID = "ragam-angka"
TARGETS = {"sd-a": 100, "sd-b": 120, "sd-c": 120, "smp": 120}

INSTRUCTIONS = {
    ("arab", "biasa"): "Angka Arab ini sama dengan angka berapa? Ketik angkanya.",
    ("arab", "biasa", "sd-a"): "Angka Arab ini sama dengan angka berapa? Pilih jawabannya.",
    ("biasa", "arab"): "Pilih angka Arab yang sama dengan angka ini.",
    ("romawi", "arab"): "Pilih angka Arab yang sama dengan angka Romawi ini.",
    ("arab", "romawi"): "Tulis angka Arab ini dalam angka Romawi.",
    "compare": "Bandingkan kedua angka. Pilih tanda yang tepat: <, >, atau =.",
}

# (segment, difficulty) -> list of (direction, low, high); one entry is picked per candidate.
PLAN = {
    "sd-a": {1: [("arab>biasa", 0, 10)], 2: [("biasa>arab", 0, 10)], 3: [("arab>biasa", 11, 20)],
             4: [("biasa>arab", 11, 20)], 5: [("compare-ab", 0, 20)]},
    "sd-b": {1: [("arab>biasa", 0, 100)], 2: [("biasa>arab", 0, 100)], 3: [("romawi>arab", 1, 50)],
             4: [("arab>romawi", 1, 50)], 5: [("romawi>arab", 20, 50), ("arab>romawi", 20, 50)]},
    "sd-c": {1: [("arab>biasa", 0, 1000)], 2: [("biasa>arab", 0, 1000)], 3: [("romawi>arab", 1, 1000)],
             4: [("arab>romawi", 1, 1000)], 5: [("romawi>arab", 400, 1000), ("arab>romawi", 400, 1000)]},
    "smp": {1: [("arab>biasa", 100, 1000)], 2: [("biasa>arab", 100, 1000)], 3: [("romawi>arab", 100, 1000)],
            4: [("arab>romawi", 100, 1000)], 5: [("romawi>arab", 500, 1000), ("arab>romawi", 500, 1000)]},
}

# Comparisons are emitted first, interleaved with conversions and rotating < > =, so every prefix of a file
# keeps the sign balance (and, in smp, the 20-40% compare share).
# segment -> (difficulty, kind, low, high, questions per sign, conversions after each comparison, their difficulties)
# smp: 3 x 12 = 36 of 120 questions (30%); sd-a: 3 x 16 = 48, next to its 42 possible conversions.
FEATURED_COMPARE = {"sd-a": (5, "compare-ab", 0, 20, 16, 1, [1, 2, 3, 4]),
                    "smp": (5, "compare-any", 1, 1000, 12, 2, [1, 2, 3, 4, 5])}

SEGMENT_MAX = {"sd-a": 20, "sd-b": 100, "sd-c": 1000, "smp": 1000}
# Arabic digits that are easy to mix up: ٢/٣ (2/3) and ٧/٨ (7/8).
CONFUSABLE = {"2": "3", "3": "2", "7": "8", "8": "7"}


def _near_values(n, low, high):
    """Plausible wrong values for n: swapped or confused digits first, then small offsets."""
    digits = str(n)
    near = []
    if len(digits) > 1:
        near.append(int(digits[::-1]))
        for i in range(len(digits) - 1):
            swapped = digits[:i] + digits[i + 1] + digits[i] + digits[i + 2:]
            near.append(int(swapped))
    for i, d in enumerate(digits):
        if d in CONFUSABLE:
            near.append(int(digits[:i] + CONFUSABLE[d] + digits[i + 1:]))
    near += [n + d for d in (1, -1, 10, -10, 2, -2, 100, -100, 5, -5)]
    seen, out = {n}, []
    for v in near:
        if low <= v <= high and v not in seen:
            seen.add(v)
            out.append(v)
    return out


def _arabic_options(rng, n, low, high):
    near = _near_values(n, low, high)
    picks = near[:2] + rng.sample(near[2:], min(1, len(near[2:])))
    if len(picks) < 3:
        rest = [v for v in range(low, high + 1) if v != n and v not in picks]
        picks += rng.sample(rest, 3 - len(picks))
    options = [arabic_digits.to_arabic(v) for v in picks + [n]]
    rng.shuffle(options)
    return options


def _explain(n, numeral=None):
    arabic = arabic_digits.to_arabic(n)
    if numeral:
        return f"{numeral} = {n} = {arabic}."
    if n < 10:
        return f"{arabic} dibaca {n}."
    parts = ", ".join(f"{arabic_digits.to_arabic(int(d))} = {d}" for d in str(n))
    return f"{arabic} dibaca {n}: {parts}."


def _show(system, n):
    if system == "arab":
        return arabic_digits.to_arabic(n)
    if system == "romawi":
        return roman.to_roman(n)
    return str(n)


def _convert(rng, segment, difficulty, direction, low, high):
    n = rng.randint(low, high)
    source, target = direction.split(">")
    max_value = SEGMENT_MAX[segment]
    numeral = roman.to_roman(n) if "romawi" in (source, target) else None
    q = {"difficulty": difficulty}
    if direction == "arab>biasa":
        key = ("arab", "biasa", "sd-a") if segment == "sd-a" else ("arab", "biasa")
        q["prompt"] = {"instruction": INSTRUCTIONS[key], "text": arabic_digits.to_arabic(n)}
        q["answer"] = n
        if segment == "sd-a":
            near = [v for v in _near_values(n, 0, max_value)][:2]
            q["payload"] = {"options": numeric_options(rng, n, near, nonneg=True)}
    elif direction in ("biasa>arab", "romawi>arab"):
        q["interaction"] = "MULTI_CHOICE"
        q["prompt"] = {"instruction": INSTRUCTIONS[(source, target)], "text": _show(source, n)}
        q["answer"] = arabic_digits.to_arabic(n)
        option_low = 1 if source == "romawi" else 0
        q["payload"] = {"options": _arabic_options(rng, n, option_low, max_value)}
    else:  # arab>romawi
        q["interaction"] = "TILE_BANK"
        q["prompt"] = {"instruction": INSTRUCTIONS[(source, target)], "text": arabic_digits.to_arabic(n)}
        q["answer"] = numeral
        unused = [letter for letter in roman.LETTERS if letter not in numeral]
        q["payload"] = {"distractors": rng.sample(unused, min(2, len(unused)))}
    q["explanation"] = _explain(n, numeral)
    return q


def _compare(rng, segment, difficulty, kind, low, high, sign=None):
    systems = ["arab", "biasa"] if kind == "compare-ab" else rng.sample(["arab", "biasa", "romawi"], 2)
    if "arab" not in systems:
        systems[rng.randrange(2)] = "arab"
    rng.shuffle(systems)
    sign = sign or rng.choice(["<", ">", "="])
    if "romawi" in systems:
        low = max(low, 1)
    span = max(1, (high - low) // 10)
    a = rng.randint(low, high)
    if sign == "=":
        b = a
    else:
        k = rng.randint(1, span)
        b = a + k if sign == "<" else a - k
        if not low <= b <= high:
            return None
    left, right = _show(systems[0], a), _show(systems[1], b)
    q = {
        "difficulty": difficulty,
        "interaction": "COMPARE",
        "prompt": {"instruction": INSTRUCTIONS["compare"], "text": f"{left} ? {right}", "left": left,
                   "right": right},
        "answer": sign,
    }
    word = {"<": "lebih kecil dari", ">": "lebih besar dari", "=": "sama dengan"}[sign]
    readings = [f"{text} = {value}" for text, value in ((left, a), (right, b)) if text != str(value)]
    q["explanation"] = f"{' dan '.join(readings)}, jadi {left} {word} {right}."
    return q


def featured(rng, segment):
    if segment not in FEATURED_COMPARE:
        return []
    difficulty, kind, low, high, per_sign, conversions, conversion_levels = FEATURED_COMPARE[segment]
    out, seen = [], set()
    level = 0
    for i in range(per_sign * 3):
        sign = ("<", ">", "=")[i % 3]
        while True:
            q = _compare(rng, segment, difficulty, kind, low, high, sign)
            if q is not None and q["prompt"]["text"] not in seen:
                seen.add(q["prompt"]["text"])
                out.append(q)
                break
        for _ in range(conversions):
            out.append(generate(rng, segment, conversion_levels[level % len(conversion_levels)]))
            level += 1
    return out


def generate(rng, segment, difficulty):
    direction, low, high = rng.choice(PLAN[segment][difficulty])
    if direction.startswith("compare"):
        return _compare(rng, segment, difficulty, direction, low, high)
    return _convert(rng, segment, difficulty, direction, low, high)
