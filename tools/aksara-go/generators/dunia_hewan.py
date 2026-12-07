"""dunia-hewan: animal facts from `facts/animals.json`. Every fact asked was found in both the Indonesian and
the English Wikipedia article of that animal; facts that were not are never asked.

sd-a: diet and habitat. sd-b: reproduction and metamorphosis. sd-c: vertebrate or invertebrate, and Indonesian
fauna regions. smp: vertebrate classes and adaptation. Curated: files stay `draft` until a teacher's review."""

from lib import animals

GAME_ID = "dunia-hewan"
TARGETS = {"sd-a": 30, "sd-b": 30, "sd-c": 30, "smp": 30}

# segment -> difficulty -> (topic, emoji wanted: True = only animals with an emoji, False = only without, None = any)
PLAN = {
    "sd-a": {1: ("habitat", True), 2: ("diet", True), 3: ("diet", False)},
    "sd-b": {1: ("repro", True), 2: ("repro", None), 3: ("meta", None)},
    "sd-c": {1: ("vertebrata", True), 2: ("vertebrata", None), 3: ("region", None)},
    "smp": {1: ("cls", True), 2: ("cls", None), 3: ("adaptation", None)},
}

SOURCES = [
    {"title": "Wikipedia bahasa Indonesia: artikel tiap hewan (lihat facts/animals.json)", "url": "https://id.wikipedia.org/"},
    {"title": "Wikipedia bahasa Inggris: artikel tiap hewan (lihat facts/animals.json)", "url": "https://en.wikipedia.org/"},
    {"title": "Wikipedia bahasa Indonesia: Garis Wallace dan persebaran fauna Indonesia",
     "url": "https://id.wikipedia.org/wiki/Garis_Wallace"},
]


def _animal_question(rng, difficulty, topic, want_emoji):
    pool = [a for a in animals.ANIMALS if animals.fact(a, topic) is not None
            and (want_emoji is None or (a["emoji"] is not None) == want_emoji)]
    if not pool:
        return None
    animal = rng.choice(pool)
    answer = animals.fact(animal, topic)
    labels = animals.LABELS[topic]
    options = list(labels.values())
    if len(options) > 4:
        options = [answer] + rng.sample([o for o in options if o != answer], 3)
    rng.shuffle(options)
    prompt = {"instruction": animals.INSTRUCTIONS[topic], "text": animal["name"]}
    if animal["emoji"]:
        prompt["emoji"] = animal["emoji"]
    return {"difficulty": difficulty, "prompt": prompt, "answer": answer, "payload": {"options": options},
            "explanation": animals.explain(animal, topic)}


def _adaptation_question(rng, difficulty):
    item = rng.choice(animals.ADAPTATIONS)
    options = list(item["options"])
    rng.shuffle(options)
    return {"difficulty": difficulty,
            "prompt": {"instruction": animals.INSTRUCTIONS["adaptation"], "text": item["text"]},
            "answer": item["answer"], "payload": {"options": options}, "explanation": item["explanation"]}


def generate(rng, segment, difficulty):
    if difficulty not in PLAN[segment]:
        return None
    topic, want_emoji = PLAN[segment][difficulty]
    if topic == "adaptation":
        return _adaptation_question(rng, difficulty)
    return _animal_question(rng, difficulty, topic, want_emoji)
