"""tebak-bendera: flag to name, name to flag, and (smp, sma) country to continent, built from
`facts/countries.json` (195 states: 193 UN members plus the observer states Palestina and Vatikan).

Options never include two look-alike flags (`facts/flag_lookalikes.json`), and sd-a uses only familiar
(tier 1) states. Curated content: files stay `draft` until a teacher's review is recorded."""

from lib import countries

GAME_ID = "tebak-bendera"
TARGETS = {"sd-a": 30, "sd-b": 35, "sd-c": 35, "smp": 40, "sma": 40}

INSTRUCTIONS = {
    "flag": "Bendera negara manakah ini?",
    "name": "Pilih bendera negara ini.",
    "continent": "Negara ini terletak di benua apa?",
}
FLAG_TEXT = "Tebak nama negaranya!"

ASEAN = {"ID", "MY", "SG", "BN", "TH", "PH", "VN", "KH", "LA", "MM", "TL"}


def _pool(tiers, only=None, exclude=None):
    return [c for c in countries.COUNTRIES if c["tier"] in tiers
            and (only is None or c["code"] in only) and (exclude is None or c["code"] not in exclude)]


# (segment, difficulty) -> (mode, answer pool, distractor tiers)
PLAN = {
    "sd-a": {1: ("flag", _pool({1}, only=ASEAN), {1}), 2: ("flag", _pool({1}, exclude=ASEAN), {1}),
             3: ("name", _pool({1}), {1})},
    "sd-b": {1: ("flag", _pool({1}), {1}), 2: ("flag", _pool({2}), {1, 2}), 3: ("name", _pool({1}), {1, 2}),
             4: ("name", _pool({2}), {1, 2})},
    "sd-c": {2: ("flag", _pool({2}), {2}), 3: ("name", _pool({2}), {2}), 4: ("flag", _pool({3}), {2, 3})},
    "smp": {2: ("flag", _pool({3}), {3}), 3: ("name", _pool({3}), {3}), 4: ("continent", _pool({1, 2}), None),
            5: ("continent", _pool({3}), None)},
    "sma": {3: ("flag", _pool({3}), {3}), 4: ("name", _pool({3}), {3}), 5: ("continent", _pool({3}), None)},
}

SOURCES = [
    {"title": "Wikidata: kode ISO 3166-1 alpha-2 (P297), label bahasa Indonesia, dan benua (P30)",
     "url": "https://www.wikidata.org/wiki/Property:P297"},
    {"title": "Wikipedia bahasa Indonesia: ISO 3166-1", "url": "https://id.wikipedia.org/wiki/ISO_3166-1"},
    {"title": "Wikipedia bahasa Indonesia: Negara anggota Perserikatan Bangsa-Bangsa",
     "url": "https://id.wikipedia.org/wiki/Negara_anggota_Perserikatan_Bangsa-Bangsa"},
    {"title": "Wikipedia: Member states of the United Nations",
     "url": "https://en.wikipedia.org/wiki/Member_states_of_the_United_Nations"},
    {"title": "United Nations: Member States", "url": "https://www.un.org/en/about-us/member-states"},
    {"title": "Unicode Technical Standard #51: flag emoji sequences", "url": "https://unicode.org/reports/tr51/#Flags"},
    {"title": "Unicode CLDR: nama wilayah bahasa Indonesia dan wilayah UN M49 (validasi silang nama dan benua)",
     "url": "https://github.com/unicode-org/cldr-json/blob/main/cldr-json/cldr-localenames-full/main/id/territories.json"},
]


def _distractors(rng, answer, tiers):
    """3 states from `tiers`, none a look-alike of the answer or of each other."""
    pool = [c for c in countries.COUNTRIES if c["tier"] in tiers and c["code"] != answer["code"]]
    rng.shuffle(pool)
    picks = []
    for c in pool:
        if all(not countries.lookalikes(c["code"], p["code"]) for p in picks + [answer]):
            picks.append(c)
            if len(picks) == 3:
                return picks
    return None


def _explain(country):
    if country["continent"]:
        return f"Ini bendera {country['name']}, negara di benua {country['continent']}."
    return f"Ini bendera {country['name']}."


def generate(rng, segment, difficulty):
    if difficulty not in PLAN[segment]:
        return None
    mode, pool, tiers = PLAN[segment][difficulty]
    country = rng.choice(pool)
    flag = countries.flag(country["code"])
    if mode == "continent":
        if country["continent"] is None:
            return None
        others = rng.sample([c for c in countries.CONTINENTS if c != country["continent"]], 3)
        options = others + [country["continent"]]
        rng.shuffle(options)
        return {"difficulty": difficulty,
                "prompt": {"instruction": INSTRUCTIONS["continent"], "text": country["name"], "emoji": flag},
                "answer": country["continent"], "payload": {"options": options},
                "explanation": f"{country['name']} terletak di benua {country['continent']}."}
    picks = _distractors(rng, country, tiers)
    if picks is None:
        return None
    group = picks + [country]
    rng.shuffle(group)
    if mode == "flag":
        return {"difficulty": difficulty,
                "prompt": {"instruction": INSTRUCTIONS["flag"], "text": FLAG_TEXT, "emoji": flag},
                "answer": country["name"], "payload": {"options": [c["name"] for c in group]},
                "explanation": _explain(country)}
    return {"difficulty": difficulty,
            "prompt": {"instruction": INSTRUCTIONS["name"], "text": country["name"]},
            "answer": flag, "payload": {"options": [countries.flag(c["code"]) for c in group]},
            "explanation": _explain(country)}
