"""Rambu & Keselamatan: the fact table (task 6.1) and the "Rambu & Keselamatan rules" scenarios."""

import random
import unittest

from generators import rambu_keselamatan as gen
from lib import rambu as R
from lib.games import check_rambu_keselamatan
from tests.fixtures import Dataset, messages, question as Q

RK = "rambu-keselamatan"


def q(seq, text, answer, options, segment="sd-b", difficulty=1, instruction="Pilih jawaban yang benar."):
    return Q(RK, segment, seq, {"instruction": instruction, "text": text}, answer, difficulty,
             payload={"options": options})


def validate(segment, questions):
    with Dataset() as ds:
        ds.add(RK, {segment: questions})
        return ds.validate()


def clean():
    return [q(1, "Nomor 110", "polisi", ["polisi", "pemadam kebakaran", "ambulans", "pencarian dan pertolongan (SAR)"]),
            q(2, "Lampu merah", "berhenti", ["berhenti", "hati-hati", "boleh jalan"], difficulty=2),
            q(3, "Larangan parkir", "rambu larangan", list(R.GROUP_LABELS), difficulty=3)]


class RambuTable(unittest.TestCase):
    def test_every_fact_has_two_agreeing_sources(self):
        data = R.DATA
        for key in ("groupSources", "lightSources", "emergencySources"):
            self.assertEqual(len(set(data[key])), 2, key)
            self.assertTrue(all(s in R.SOURCES for s in data[key]))
        for single in R.SINGLES.values():
            self.assertEqual(len(set(single["sources"])), 2)
        for sign in R.SIGNS:
            self.assertTrue(sign["idLabel"] and sign["enLabel"], sign["code"])
            self.assertTrue(sign["code"].startswith(sign["group"]))

    def test_known_numbers(self):
        numbers = {e["service"]: e["number"] for e in R.EMERGENCY}
        self.assertEqual(numbers["polisi"], "110")
        self.assertEqual(numbers["pemadam kebakaran"], "113")
        self.assertEqual(numbers["ambulans"], "118")
        self.assertNotIn("119", numbers.values())

    def test_group_colors(self):
        self.assertEqual({k: g["base"] for k, g in R.GROUPS.items()},
                         {"peringatan": "kuning", "larangan": "putih", "perintah": "biru", "petunjuk": "hijau"})


class RambuScenarios(unittest.TestCase):
    def test_clean_questions_pass(self):
        self.assertEqual(validate("sd-b", clean()).lines(), [])

    def test_emergency_number(self):
        police = q(4, "Polisi", "110", ["110", "113", "115", "118"], difficulty=3)
        wrong = q(5, "Polisi", "113", ["110", "113", "115", "118"], difficulty=3)
        report = validate("sd-b", clean() + [police, wrong])
        self.assertEqual(messages(report, "rambu-keselamatan.sd-b.0004"), [])
        self.assertTrue(any("the fact table says '110'" in m for m in messages(report, "rambu-keselamatan.sd-b.0005")))

    def test_umbrella_number_never_a_distractor_or_asked_for_whom(self):
        with_112 = q(4, "Polisi", "110", ["110", "112", "113", "118"], difficulty=3)
        for_whom = q(5, "Nomor 112", "polisi", ["polisi", "pemadam kebakaran", "ambulans", "pencarian dan pertolongan (SAR)"],
                     difficulty=3)
        report = validate("sd-b", clean() + [with_112, for_whom])
        self.assertTrue(any("same fact list" in m for m in messages(report, "rambu-keselamatan.sd-b.0004")))
        self.assertTrue(any("not a fact" in m for m in messages(report, "rambu-keselamatan.sd-b.0005")))

    def test_petunjuk_has_no_single_base_color(self):
        """Some rambu petunjuk are blue or brown, so only the specific 'petunjuk jurusan' is asked for green."""
        bad = q(4, "Rambu petunjuk", "hijau", list(R.BASE_COLORS), difficulty=3)
        good = q(5, R.DATA["petunjukJurusan"]["text"], "hijau", list(R.DATA["petunjukJurusan"]["options"]), difficulty=3)
        report = validate("sd-b", clean() + [bad, good])
        self.assertTrue(any("does not fit this prompt" in m for m in messages(report, "rambu-keselamatan.sd-b.0004")))
        self.assertEqual(messages(report, "rambu-keselamatan.sd-b.0005"), [])

    def test_119_never_an_option(self):
        bad = q(4, "Ambulans", "118", ["118", "119", "110", "113"], difficulty=3)
        report = validate("sd-b", clean() + [bad])
        self.assertIn("119 is also an ambulance number and must never be an option",
                      messages(report, "rambu-keselamatan.sd-b.0004"))

    def test_sign_described_in_words(self):
        """Signs are named in words, and their group is described by its sourced colors, never by an emoji."""
        look = q(4, "Warna dasar putih dengan garis tepi merah", "rambu larangan", list(R.GROUP_LABELS), difficulty=3)
        base = q(5, "Larangan parkir", "putih", list(R.BASE_COLORS), difficulty=3)
        wrong = q(6, "Perintah memilih lurus atau belok kiri", "putih", list(R.BASE_COLORS), difficulty=3)
        report = validate("sd-b", clean() + [look, base, wrong])
        self.assertEqual(messages(report, "rambu-keselamatan.sd-b.0004"), [])
        self.assertEqual(messages(report, "rambu-keselamatan.sd-b.0005"), [])
        self.assertTrue(any("the fact table says 'biru'" in m for m in messages(report, "rambu-keselamatan.sd-b.0006")))

    def test_generated_set_passes_and_meets_counts(self):
        total = 0
        for segment in gen.PLAN:
            qs = gen.questions(random.Random(2), segment)
            total += len(qs)
            self.assertGreaterEqual(len(qs), 20, segment)
            for item in qs:
                self.assertEqual(check_rambu_keselamatan(item, segment), [], item)
                self.assertNotIn("emoji", item["prompt"])
        self.assertGreaterEqual(total, 100)



class FactCheckReportCoversEveryRow(unittest.TestCase):
    def test_report_lists_every_table_row(self):
        import fact_check_report
        from lib import animals, countries, pancasila
        text = fact_check_report.build()
        for c in countries.COUNTRIES:
            self.assertIn(f"| {c['code']} |", text)
        for a in animals.ANIMALS:
            self.assertIn(f"| {a['name']} |", text)
        for item in animals.ADAPTATIONS + pancasila.FACT_LIST + pancasila.BEHAVIORS:
            self.assertIn(item["text"], text)
        for s in pancasila.SILA + R.SIGNS:
            self.assertIn(s.get("text", s.get("name")), text)
        for e in R.EMERGENCY:
            self.assertIn(f"| {e['number']} |", text)
        with open(fact_check_report.OUT, encoding="utf-8") as fh:
            self.assertEqual(fh.read(), text, "facts/FACT-CHECK.md is stale: run fact_check_report.py")


if __name__ == "__main__":
    unittest.main()
