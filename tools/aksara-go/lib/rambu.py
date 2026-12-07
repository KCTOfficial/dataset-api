"""The Rambu & Keselamatan fact table (`facts/rambu.json`)."""

import json
import os

FACTS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "facts")

with open(os.path.join(FACTS, "rambu.json"), encoding="utf-8") as _fh:
    DATA = json.load(_fh)

SOURCES = DATA["sources"]
GROUPS = DATA["groups"]
LIGHTS = DATA["lights"]
EMERGENCY = DATA["emergency"]
SIGNS = DATA["signs"]
SINGLES = {DATA[k]["text"]: DATA[k] for k in ("zebra", "lightCount", "petunjukJurusan")}
GROUP_LABELS = [g["label"] for g in GROUPS.values()]
BASE_COLORS = ["putih", "biru", "kuning", "hijau"]
FORBIDDEN_NUMBERS = {"119"}  # also an ambulance number, so never a distractor
# Groups whose base color is the same for every sign of the group. Rambu petunjuk is not one of them: besides
# green (jurusan), some petunjuk signs are blue and tourism ones brown (PM 13/2014, as listed on id.wikipedia).
UNIQUE_BASE_GROUPS_BASES = {"kuning", "putih", "biru"}
UMBRELLA_NUMBER = "112"  # reaches every service, so never a distractor and never asked "for whom"

INSTRUCTIONS = {
    "light>meaning": "Apa arti lampu lalu lintas ini?",
    "meaning>light": "Lampu lalu lintas warna apa yang berarti seperti ini?",
    "number>service": "Nomor darurat ini untuk menghubungi siapa?",
    "service>number": "Berapa nomor darurat untuk layanan ini?",
    "look>group": "Rambu dengan ciri ini termasuk rambu apa?",
    "group>base": "Apa warna dasar rambu ini?",
    "purpose>group": "Rambu apa yang digunakan untuk tujuan ini?",
    "group>purpose": "Untuk apa rambu ini digunakan?",
    "sign>group": "Rambu ini termasuk kelompok rambu apa?",
    "sign>base": "Apa warna dasar rambu ini?",
    "single": "Pilih jawaban yang benar.",
}


def capitalize(text):
    return text[:1].upper() + text[1:]
