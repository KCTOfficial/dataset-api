"""Pancasila & Simbol Negara: the fact table (task 5.1) and the "Pancasila & Simbol Negara rules" scenarios."""

import random
import re
import unittest

from generators import pancasila as gen
from lib import pancasila as P
from lib.games import check_pancasila
from tests.fixtures import Dataset, messages, question as Q

PC = "pancasila"

# Pembukaan UUD 1945, alinea keempat (naskah asli, id.wikisource), the clause that states the five sila.
PEMBUKAAN_CLAUSE = ("berdasarkan kepada Ketuhanan Yang Maha Esa, Kemanusiaan Yang Adil dan Beradab, Persatuan Indonesia, "
                    "dan Kerakyatan yang dipimpin oleh hikmat kebijaksanaan dalam Permusyawaratan/Perwakilan, serta "
                    "dengan mewujudkan suatu Keadilan sosial bagi seluruh rakyat Indonesia.")


def words(text):
    return re.findall(r"[a-z]+(?:/[a-z]+)?", text.casefold())


def fact_q(seq, text, segment="sd-a", difficulty=1, **override):
    fact = P.FACT_BY_TEXT[text]
    q = Q(PC, segment, seq, {"instruction": "Pilih jawaban yang benar.", "text": text}, fact["answer"], difficulty,
          payload={"options": list(fact["options"])})
    q.update(override)
    return q


def sila_q(seq, shown, answer, options, segment="sd-b", difficulty=1):
    return Q(PC, segment, seq, {"instruction": "Bagaimana bunyi sila ini?", "text": shown}, answer, difficulty,
             payload={"options": options})


def validate(segment, questions):
    with Dataset() as ds:
        ds.add(PC, {segment: questions})
        return ds.validate()


def clean_sd_a():
    return [fact_q(1, "Apa nama bendera negara Indonesia?", difficulty=1),
            fact_q(2, "Pancasila terdiri dari berapa sila?", difficulty=2),
            fact_q(3, "Apa nama lambang negara Indonesia?", difficulty=3)]


class PancasilaTable(unittest.TestCase):
    def test_sila_text_is_word_for_word_from_the_pembukaan(self):
        clause = " ".join(words(PEMBUKAAN_CLAUSE))
        for sila in P.SILA:
            self.assertIn(" ".join(words(sila["text"])), clause, sila["text"])

    def test_sila_list_capitalization(self):
        self.assertEqual([s["text"] for s in P.SILA], [
            "Ketuhanan Yang Maha Esa",
            "Kemanusiaan yang adil dan beradab",
            "Persatuan Indonesia",
            "Kerakyatan yang dipimpin oleh hikmat kebijaksanaan dalam permusyawaratan/perwakilan",
            "Keadilan sosial bagi seluruh rakyat Indonesia",
        ])
        self.assertEqual([s["symbol"] for s in P.SILA],
                         ["bintang", "rantai", "pohon beringin", "kepala banteng", "padi dan kapas"])

    def test_every_fact_has_two_sources(self):
        for fact in P.FACT_LIST:
            self.assertGreaterEqual(len(set(fact["sources"])), 2, fact["text"])
            self.assertTrue(all(s in P.SOURCES for s in fact["sources"]), fact["text"])
            self.assertIn(fact["answer"], fact["options"])

    def test_garuda_feathers_and_state_symbols(self):
        answers = {f["text"]: f["answer"] for f in P.FACT_LIST}
        self.assertEqual(answers["Berapa helai bulu pada setiap sayap Garuda Pancasila?"], "17")
        self.assertEqual(answers["Berapa helai bulu pada ekor Garuda Pancasila?"], "8")
        self.assertEqual(answers["Berapa helai bulu pada pangkal ekor Garuda Pancasila?"], "19")
        self.assertEqual(answers["Berapa helai bulu pada leher Garuda Pancasila?"], "45")
        self.assertEqual(answers["Apa judul lagu kebangsaan Indonesia?"], "Indonesia Raya")

    def test_every_sila_has_behaviors(self):
        self.assertEqual(sorted({b["sila"] for b in P.BEHAVIORS}), [1, 2, 3, 4, 5])


class PancasilaScenarios(unittest.TestCase):
    def test_clean_questions_pass(self):
        self.assertEqual(validate("sd-a", clean_sd_a()).lines(), [])

    def test_exact_sila_text(self):
        good = sila_q(1, "Sila kedua", "Kemanusiaan yang adil dan beradab",
                      ["Kemanusiaan yang adil dan beradab", "Persatuan Indonesia", "Ketuhanan Yang Maha Esa",
                       "Keadilan sosial bagi seluruh rakyat Indonesia"])
        bad = sila_q(2, "Sila kedua", "Kemanusiaan Yang Adil dan Beradab",
                     ["Kemanusiaan Yang Adil dan Beradab", "Persatuan Indonesia", "Ketuhanan Yang Maha Esa",
                      "Keadilan sosial bagi seluruh rakyat Indonesia"], difficulty=2)
        report = validate("sd-b", [good, bad, sila_q(3, "Sila ketiga", "Persatuan Indonesia",
                                                     ["Persatuan Indonesia", "Ketuhanan Yang Maha Esa"], difficulty=3)])
        self.assertEqual(messages(report, "pancasila.sd-b.0001"), [])
        self.assertTrue(any("must be written exactly 'Kemanusiaan yang adil dan beradab'" in m
                            for m in messages(report, "pancasila.sd-b.0002")))

    def test_civic_content_allowed(self):
        q = Q(PC, "sd-a", 4, {"instruction": "Lambang ini milik sila ke berapa?", "text": "Pohon beringin"},
              "sila ketiga", 3, payload={"options": ["sila ketiga", "sila pertama", "sila kedua", "sila kelima"]})
        self.assertEqual(validate("sd-a", clean_sd_a() + [q]).lines(), [])

    def test_wrong_symbol_rejected(self):
        q = Q(PC, "sd-a", 4, {"instruction": "Apa lambang sila ini?", "text": "Sila keempat"},
              "pohon beringin", 3, payload={"options": ["pohon beringin", "bintang", "rantai", "kepala banteng"]})
        report = validate("sd-a", clean_sd_a() + [q])
        self.assertTrue(any("has symbol 'kepala banteng'" in m for m in messages(report, "pancasila.sd-a.0004")))

    def test_behavior_matches_one_sila(self):
        good = Q(PC, "sd-c", 1, {"instruction": "Perilaku ini sesuai dengan sila ke berapa?",
                                 "text": "Memilih ketua kelas dengan musyawarah."}, "sila keempat", 1,
                 payload={"options": ["sila keempat", "sila pertama", "sila kedua", "sila kelima"]})
        bad = dict(good, id="pancasila.sd-c.0002", difficulty=2, answer="sila ketiga",
                   payload={"options": ["sila ketiga", "sila pertama", "sila kedua", "sila kelima"]})
        report = validate("sd-c", [good, bad, fact_q(3, "Siapa pencipta lagu kebangsaan Indonesia Raya?", "sd-c", 3)])
        self.assertEqual(messages(report, "pancasila.sd-c.0001"), [])
        self.assertIn("answer 'sila ketiga' but this behavior matches sila keempat", messages(report, "pancasila.sd-c.0002"))

    def test_fact_answer_and_segment_checked(self):
        bad = fact_q(4, "Pancasila terdiri dari berapa sila?", difficulty=3, answer="4")
        wrong_segment = fact_q(5, "Panitia yang merumuskan Piagam Jakarta dikenal dengan nama apa?", difficulty=3)
        report = validate("sd-a", clean_sd_a() + [bad, wrong_segment])
        self.assertTrue(any("the fact table says '5'" in m for m in messages(report, "pancasila.sd-a.0004")))
        self.assertTrue(any("listed for ['smp']" in m for m in messages(report, "pancasila.sd-a.0005")))

    def test_generated_set_passes_and_meets_counts(self):
        total = 0
        for segment in gen.PLAN:
            qs = gen.questions(random.Random(1), segment)
            total += len(qs)
            self.assertGreaterEqual(len(qs), 20, segment)
            for q in qs:
                self.assertEqual(check_pancasila(q, segment), [], q)
        self.assertGreaterEqual(total, 100)


if __name__ == "__main__":
    unittest.main()
