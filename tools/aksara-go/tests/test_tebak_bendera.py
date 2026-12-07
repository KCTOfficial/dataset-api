"""Tebak Bendera: the country table (task 3.1) and the "Tebak Bendera rules" scenarios."""

import random
import unittest

from generators import tebak_bendera
from lib import countries
from tests.fixtures import Dataset, messages, question as Q

TB = "tebak-bendera"


def flag_q(seq, code, option_codes, segment="sd-b", difficulty=1):
    c = countries.BY_CODE[code]
    return Q(TB, segment, seq, {"instruction": "Bendera negara manakah ini?", "text": "Tebak nama negaranya!",
                                "emoji": countries.flag(code)}, c["name"], difficulty,
             payload={"options": [countries.BY_CODE[o]["name"] for o in option_codes]})


def name_q(seq, code, option_codes, segment="sd-b", difficulty=2):
    return Q(TB, segment, seq, {"instruction": "Pilih bendera negara ini.", "text": countries.BY_CODE[code]["name"]},
             countries.flag(code), difficulty, payload={"options": [countries.flag(o) for o in option_codes]})


def continent_q(seq, code, answer, segment="smp", difficulty=3):
    c = countries.BY_CODE[code]
    return Q(TB, segment, seq, {"instruction": "Negara ini terletak di benua apa?", "text": c["name"],
                                "emoji": countries.flag(code)}, answer, difficulty,
             payload={"options": ["Asia", "Afrika", "Eropa", "Amerika Selatan"]})


def validate(segment, questions):
    with Dataset() as ds:
        ds.add(TB, {segment: questions})
        return ds.validate()


def clean(segment="sd-b"):
    return [flag_q(1, "JP", ["JP", "KR", "TH", "BR"], segment), name_q(2, "FR", ["FR", "DE", "ES", "GB"], segment),
            flag_q(3, "MY", ["MY", "SG", "PH", "VN"], segment, 3)]


class CountryTable(unittest.TestCase):
    def test_195_states_with_valid_unique_codes_and_names(self):
        self.assertEqual(len(countries.COUNTRIES), 195)
        codes = [c["code"] for c in countries.COUNTRIES]
        self.assertEqual(len(set(codes)), 195)
        self.assertTrue(all(len(c) == 2 and c.isascii() and c.isupper() for c in codes))
        self.assertEqual(len({c["name"] for c in countries.COUNTRIES}), 195)
        self.assertEqual(sorted(c["code"] for c in countries.COUNTRIES if c["un"] == "observer"), ["PS", "VA"])

    def test_every_name_comes_from_a_cited_source(self):
        """The chosen name is one the sources gave (Wikidata label, id.wikipedia title, UN page, ISO page)."""
        for c in countries.COUNTRIES:
            self.assertIn(c["name"], c["sourceNames"], c["code"])

    def test_familiar_states_and_known_names(self):
        self.assertEqual(countries.BY_CODE["JP"]["name"], "Jepang")
        self.assertEqual(countries.BY_CODE["MK"]["name"], "Makedonia Utara")
        self.assertEqual(countries.BY_CODE["CN"]["name"], "Tiongkok")
        self.assertEqual(countries.BY_CODE["ID"]["tier"], 1)
        self.assertEqual(sum(1 for c in countries.COUNTRIES if c["tier"] == 1), 35)

    def test_transcontinental_states_have_no_continent(self):
        for code in ("RU", "TR", "EG", "KZ"):
            self.assertIsNone(countries.BY_CODE[code]["continent"], code)
        self.assertEqual(countries.BY_CODE["ID"]["continent"], "Asia")
        self.assertTrue(all(c["continent"] in countries.CONTINENTS + [None] for c in countries.COUNTRIES))

    def test_flag_emoji_round_trip(self):
        for c in countries.COUNTRIES:
            self.assertEqual(countries.code_of_flag(countries.flag(c["code"])), c["code"])
        self.assertEqual(countries.flag("JP"), "\U0001F1EF\U0001F1F5")


class TebakBenderaScenarios(unittest.TestCase):
    def test_clean_questions_pass(self):
        self.assertEqual(validate("sd-b", clean()).lines(), [])

    def test_flag_to_name(self):
        bad = flag_q(4, "JP", ["JP", "KR", "TH", "BR"], difficulty=4)
        bad["answer"] = "Korea Selatan"
        report = validate("sd-b", clean() + [bad])
        self.assertTrue(any("is the flag of Jepang" in m for m in messages(report, "tebak-bendera.sd-b.0004")))

    def test_name_to_flag_answer_checked(self):
        bad = name_q(4, "FR", ["FR", "DE", "ES", "GB"], difficulty=4)
        bad["answer"] = countries.flag("DE")
        report = validate("sd-b", clean() + [bad])
        self.assertIn("answer is not the flag of Prancis", messages(report, "tebak-bendera.sd-b.0004"))

    def test_look_alike_flags_never_share_a_question(self):
        pairs = [("ID", "MC"), ("TD", "RO"), ("IE", "CI"), ("NL", "LU"), ("AU", "NZ"), ("SI", "SK"), ("SK", "RU")]
        for seq, (a, b) in enumerate(pairs, start=10):
            fillers = [c for c in ("BR", "KE", "JP", "CA") if c not in (a, b)][:2]
            report = validate("sd-c", clean("sd-c") + [flag_q(seq, a, [a, b] + fillers, "sd-c", 4)])
            self.assertTrue(any(f"look-alike flags" in m for m in messages(report, f"tebak-bendera.sd-c.{seq:04d}")),
                            (a, b))

    def test_easier_states_in_early_segments(self):
        report = validate("sd-a", clean("sd-a")[:2] + [flag_q(3, "MY", ["MY", "SG", "PH", "BT"], "sd-a", 3)])
        self.assertIn("sd-a uses only familiar (tier 1) states", messages(report, "tebak-bendera.sd-a.0003"))

    def test_transcontinental_states_excluded_from_continent_mode(self):
        report = validate("smp", [continent_q(1, "KE", "Afrika", difficulty=1), continent_q(2, "RU", "Eropa"),
                                  continent_q(3, "JP", "Asia", difficulty=4)])
        self.assertTrue(any("more than one defensible continent" in m for m in messages(report, "tebak-bendera.smp.0002")))
        self.assertEqual(messages(report, "tebak-bendera.smp.0001"), [])

    def test_continent_mode_only_from_smp(self):
        report = validate("sd-c", clean("sd-c") + [continent_q(9, "JP", "Asia", "sd-c", 4)])
        self.assertIn("continent questions are for smp and sma only", messages(report, "tebak-bendera.sd-c.0009"))

    def test_unknown_state_rejected(self):
        bad = Q(TB, "sd-b", 9, {"instruction": "Bendera negara manakah ini?", "text": "Tebak nama negaranya!",
                                "emoji": countries.flag("TW")}, "Taiwan", 4,
                payload={"options": ["Taiwan", "Jepang", "Brasil", "Kanada"]})
        report = validate("sd-b", clean() + [bad])
        self.assertTrue(any("not the flag of a state in the country table" in m
                            for m in messages(report, "tebak-bendera.sd-b.0009")))

    def test_generator_never_pairs_look_alikes(self):
        rng = random.Random(3)
        for segment in tebak_bendera.TARGETS:
            for difficulty in range(1, 6):
                for _ in range(30):
                    q = tebak_bendera.generate(rng, segment, difficulty)
                    if q is None:
                        continue
                    from lib.games import check_tebak_bendera
                    self.assertEqual(check_tebak_bendera(q, segment), [], q)


if __name__ == "__main__":
    unittest.main()
