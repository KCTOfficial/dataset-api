"""Ragam Angka scenarios (specs/question-bank-content "Ragam Angka rules")."""

import random
import unittest

from generators import ragam_angka
from lib import arabic_digits
from tests.fixtures import Dataset, messages, question as Q

RA = "ragam-angka"
INS = "Ikuti perintahnya."


def ar(n):
    return arabic_digits.to_arabic(n)


def numpad(seq, n, segment="sd-c", difficulty=1, **extra):
    q = Q(RA, segment, seq, {"instruction": INS, "text": ar(n)}, n, difficulty, **extra)
    if segment == "sd-a" and "payload" not in extra:
        q["payload"] = {"options": [n, n + 1, n + 2, n + 3]}
    return q


def choice(seq, text, n, options, segment="sd-c", difficulty=2):
    return Q(RA, segment, seq, {"instruction": INS, "text": text}, ar(n), difficulty,
             interaction="MULTI_CHOICE", payload={"options": options})


def tiles(seq, n, numeral, segment="sd-c", difficulty=3, distractors=("M",)):
    return Q(RA, segment, seq, {"instruction": INS, "text": ar(n)}, numeral, difficulty,
             interaction="TILE_BANK", payload={"distractors": list(distractors)})


def compare(seq, left, right, answer, segment="smp", difficulty=3):
    return Q(RA, segment, seq, {"instruction": INS, "text": f"{left} ? {right}", "left": left, "right": right},
             answer, difficulty, interaction="COMPARE")


def validate(segment, questions):
    with Dataset() as ds:
        ds.add(RA, {segment: questions})
        return ds.validate()


def clean_sd_c():
    return [numpad(1, 305), choice(2, "491", 491, [ar(491), ar(194), ar(591), ar(941)]),
            tiles(3, 678, "DCLXXVIII"), choice(4, "CDXXIII", 423, [ar(423), ar(243), ar(421), ar(324)], difficulty=3)]


class DirectionScenarios(unittest.TestCase):
    def test_clean_directions_pass(self):
        self.assertEqual(validate("sd-c", clean_sd_c()).lines(), [])

    def test_wrong_answer_rejected(self):
        report = validate("sd-c", [numpad(1, 305, answer_override=None)] if False else
                          [Q(RA, "sd-c", 1, {"instruction": INS, "text": ar(305)}, 350, 1)] + clean_sd_c()[1:])
        self.assertTrue(any("answer 350 but" in m for m in messages(report, "ragam-angka.sd-c.0001")))

    def test_direction_must_match_interaction(self):
        bad = Q(RA, "sd-c", 9, {"instruction": INS, "text": ar(12)}, ar(12), 4, interaction="MULTI_CHOICE",
                payload={"options": [ar(12), ar(21), ar(13), ar(11)]})
        report = validate("sd-c", clean_sd_c() + [bad])
        self.assertIn("MULTI_CHOICE questions convert everyday or Roman to Arabic", messages(report, "ragam-angka.sd-c.0009"))

    def test_every_question_shows_arabic_digits(self):
        report = validate("smp", [compare(1, "XII", "12", "=")])
        self.assertIn("every question must show Arabic digits", messages(report, "ragam-angka.smp.0001"))

    def test_roman_answer_checked(self):
        report = validate("sd-c", clean_sd_c()[:2] + [tiles(3, 678, "DCLXXVIIII")] + clean_sd_c()[3:])
        self.assertTrue(any("is 'DCLXXVIII' in Roman numerals" in m for m in messages(report, "ragam-angka.sd-c.0003")))

    def test_tiles_need_distractors(self):
        report = validate("sd-c", clean_sd_c()[:2] + [tiles(3, 678, "DCLXXVIII", distractors=())] + clean_sd_c()[3:])
        self.assertTrue(any("at least one distractor" in m for m in messages(report, "ragam-angka.sd-c.0003")))


class SegmentRangeScenarios(unittest.TestCase):
    def test_sd_a_stays_within_twenty_without_roman(self):
        report = validate("sd-a", [numpad(1, 5, "sd-a"), numpad(2, 25, "sd-a", 2), tiles(3, 12, "XII", "sd-a")])
        self.assertTrue(any("outside the sd-a range 0-20" in m for m in messages(report, "ragam-angka.sd-a.0002")))
        self.assertIn("sd-a does not use Roman numerals", messages(report, "ragam-angka.sd-a.0003"))

    def test_sd_a_numpad_needs_options(self):
        q = Q(RA, "sd-a", 1, {"instruction": INS, "text": ar(5)}, 5, 1)
        report = validate("sd-a", [q, numpad(2, 6, "sd-a", 2), numpad(3, 7, "sd-a", 3)])
        self.assertIn("sd-a NUMPAD questions need 4 payload.options", messages(report, "ragam-angka.sd-a.0001"))

    def test_sd_b_ranges(self):
        report = validate("sd-b", [numpad(1, 150, "sd-b"), tiles(2, 60, "LX", "sd-b", 2), numpad(3, 99, "sd-b", 3)])
        self.assertTrue(any("outside the sd-b range 0-100" in m for m in messages(report, "ragam-angka.sd-b.0001")))
        self.assertTrue(any("Roman value 60 is outside the sd-b range 1-50" in m
                            for m in messages(report, "ragam-angka.sd-b.0002")))
        self.assertEqual(messages(report, "ragam-angka.sd-b.0003"), [])

    def test_full_range_in_sd_c(self):
        report = validate("sd-c", [numpad(1, 0), numpad(2, 1000, difficulty=2), tiles(3, 1000, "M", distractors=("D",))])
        self.assertEqual(report.lines(), [])


class CompareScenarios(unittest.TestCase):
    def smp_file(self, comparisons):
        conversions = [numpad(i, 100 + i, "smp", 1 if i < 4 else 2) for i in range(1, 8)]
        return conversions + comparisons

    def balanced(self, start=20):
        return [compare(start, "CDL", ar(450), "="), compare(start + 1, ar(417), "428", "<"),
                compare(start + 2, "D", ar(499), ">")]

    def test_cross_system_comparison_in_smp(self):
        self.assertEqual(validate("smp", self.smp_file(self.balanced())).lines(), [])

    def test_compare_share_outside_range_rejected(self):
        report = validate("smp", self.smp_file(self.balanced()[:1]))
        self.assertTrue(any("smp needs 20-40% COMPARE" in m for m in messages(report)))
        report = validate("smp", self.smp_file(self.balanced() + self.balanced(30) + self.balanced(40)))
        self.assertTrue(any("smp needs 20-40% COMPARE" in m for m in messages(report)))

    def test_each_sign_needs_twenty_percent(self):
        comparisons = [compare(20 + i, ar(400 + i), str(500 + i), "<") for i in range(3)]
        report = validate("smp", self.smp_file(comparisons))
        self.assertTrue(any("compare answer '>' appears in 0/3" in m for m in messages(report)))

    def test_wrong_sign_and_same_system_rejected(self):
        report = validate("smp", self.smp_file([compare(20, "CDL", ar(450), "<"), compare(21, ar(5), ar(6), "<"),
                                                compare(22, "D", ar(499), ">")]))
        self.assertTrue(any("but CDL ? ٤٥٠ is '='" in m for m in messages(report, "ragam-angka.smp.0020")))
        self.assertIn("COMPARE sides must use two different number systems", messages(report, "ragam-angka.smp.0021"))


class ZeroScenarios(unittest.TestCase):
    def test_zero_never_in_roman(self):
        report = validate("sd-c", clean_sd_c() + [tiles(9, 0, "N", difficulty=4)])
        self.assertIn("0 cannot be written as a Roman numeral", messages(report, "ragam-angka.sd-c.0009"))

    def test_zero_allowed_without_roman(self):
        q = choice(9, "0", 0, [ar(0), ar(1), ar(10), ar(2)], difficulty=4)
        self.assertEqual(validate("sd-c", clean_sd_c() + [q]).lines(), [])


class NearDistractorScenarios(unittest.TestCase):
    def test_options_for_305_are_close(self):
        options = ragam_angka._arabic_options(random.Random(1), 305, 0, 1000)
        values = sorted(arabic_digits.from_arabic(o) for o in options)
        self.assertEqual(values.count(305), 1)
        self.assertIn(503, values)  # digits reversed
        self.assertTrue(all(abs(v - 305) <= 300 for v in values))

    def test_exactly_one_correct_option(self):
        bad = choice(9, "12", 12, [ar(12), ar(21), ar(13), "١٢ "], difficulty=4)
        report = validate("sd-c", clean_sd_c() + [bad])
        self.assertIn("every option must be a canonical Arabic-digit number", messages(report, "ragam-angka.sd-c.0009"))

    def test_generated_files_follow_the_rules(self):
        for segment, target in ragam_angka.TARGETS.items():
            rng = random.Random(7)
            for difficulty in range(1, 6):
                for _ in range(20):
                    q = ragam_angka.generate(rng, segment, difficulty)
                    if q is None:
                        continue
                    self.assertIn("instruction", q["prompt"])
                    self.assertTrue(any(arabic_digits.contains_arabic(str(v))
                                        for v in (q["prompt"].get("text"), q["answer"],
                                                  *q.get("payload", {}).get("options", []))), q)


if __name__ == "__main__":
    unittest.main()
