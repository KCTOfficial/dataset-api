"""Dunia Hewan: the animal fact table (task 4.1) and the "Dunia Hewan rules" / traceability scenarios."""

import random
import unittest

from generators import dunia_hewan
from lib import animals
from lib.games import check_dunia_hewan
from tests.fixtures import Dataset, messages, question as Q

DH = "dunia-hewan"


def animal_q(seq, name, topic, segment="sd-a", difficulty=1, answer=None, emoji="auto"):
    animal = animals.BY_NAME[name]
    prompt = {"instruction": animals.INSTRUCTIONS[topic], "text": name}
    if emoji == "auto" and animal["emoji"]:
        prompt["emoji"] = animal["emoji"]
    elif emoji not in ("auto", None):
        prompt["emoji"] = emoji
    return Q(DH, segment, seq, prompt, answer or animals.fact(animal, topic), difficulty,
             payload={"options": list(animals.LABELS[topic].values())})


def validate(segment, questions):
    with Dataset() as ds:
        ds.add(DH, {segment: questions})
        return ds.validate()


def clean():
    return [animal_q(1, "Gajah", "habitat", difficulty=1), animal_q(2, "Singa", "diet", difficulty=2),
            animal_q(3, "Jerapah", "diet", difficulty=3)]


class AnimalTable(unittest.TestCase):
    def test_every_fact_has_two_sources_or_is_self_evident(self):
        for a in animals.ANIMALS:
            self.assertTrue(a["idwiki"] and a["enwiki"], a["name"])
            for key in a["facts"]:
                evidence = a["evidence"][key]
                if "note" in evidence:
                    self.assertEqual((key, a["facts"][key]), ("habitat", "darat"), a["name"])
                else:
                    self.assertTrue(evidence["id"] and evidence["en"], (a["name"], key))
            self.assertFalse(set(a["facts"]) & set(a["excluded"]), a["name"])

    def test_adaptations_have_evidence_in_both_languages(self):
        for item in animals.ADAPTATIONS:
            self.assertTrue(item["evidence"]["id"] and item["evidence"]["en"], item["text"])
            self.assertIn(item["answer"], item["options"])

    def test_sources_listed_in_meta(self):
        titles = " ".join(s["title"] for s in dunia_hewan.SOURCES)
        self.assertIn("Wikipedia bahasa Indonesia", titles)
        self.assertIn("Wikipedia bahasa Inggris", titles)

    def test_no_emoji_newer_than_unicode_9(self):
        for a in animals.ANIMALS:
            self.assertNotIn(a["emoji"], animals.NEWER_THAN_UNICODE_9, a["name"])


class DuniaHewanScenarios(unittest.TestCase):
    def test_clean_questions_pass(self):
        self.assertEqual(validate("sd-a", clean()).lines(), [])

    def test_contested_fact_excluded(self):
        """Sapi's diet was not confirmed by both references, so it is never asked."""
        self.assertIn("diet", animals.BY_NAME["Sapi"]["excluded"])
        bad = animal_q(4, "Sapi", "diet", difficulty=3, answer="herbivora (pemakan tumbuhan)")
        report = validate("sd-a", clean() + [bad])
        self.assertTrue(any("no verified diet fact for Sapi" in m for m in messages(report, "dunia-hewan.sd-a.0004")))

    def test_emoji_only_when_exact(self):
        self.assertIsNone(animals.BY_NAME["Komodo"]["emoji"])
        bad = animal_q(4, "Komodo", "diet", difficulty=3, emoji="🦎")
        report = validate("sd-a", clean() + [bad])
        self.assertTrue(any("not the exact emoji for Komodo" in m for m in messages(report, "dunia-hewan.sd-a.0004")))

    def test_wrong_answer_rejected(self):
        bad = animal_q(4, "Singa", "diet", difficulty=3, answer="herbivora (pemakan tumbuhan)")
        report = validate("sd-a", clean() + [bad])
        self.assertTrue(any("the fact table says 'karnivora" in m for m in messages(report, "dunia-hewan.sd-a.0004")))

    def test_topics_follow_the_segment(self):
        bad = animal_q(4, "Ayam", "repro", difficulty=3)
        report = validate("sd-a", clean() + [bad])
        self.assertIn("topic repro is not used in sd-a", messages(report, "dunia-hewan.sd-a.0004"))

    def test_options_from_one_topic_only(self):
        bad = animal_q(4, "Singa", "diet", difficulty=3)
        bad["payload"]["options"] = ["karnivora (pemakan daging)", "darat", "air"]
        report = validate("sd-a", clean() + [bad])
        self.assertTrue(any("options must be diet labels" in m for m in messages(report, "dunia-hewan.sd-a.0004")))

    def test_generator_output_passes(self):
        rng = random.Random(5)
        for segment in dunia_hewan.TARGETS:
            for difficulty in range(1, 6):
                for _ in range(20):
                    q = dunia_hewan.generate(rng, segment, difficulty)
                    if q is not None:
                        self.assertEqual(check_dunia_hewan(q, segment), [], q)


if __name__ == "__main__":
    unittest.main()
