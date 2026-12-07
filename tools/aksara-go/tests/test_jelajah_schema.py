"""Jelajah Ilmu schema scenarios: categories, minClient, sources, prompt.instruction, forbidden characters,
and client-level manifests (specs/question-dataset, specs/question-bank-content)."""

import os
import unittest

import build_manifest
from lib import catalog, jsonio, manifest, validator
from tests.fixtures import Dataset, has, messages, meta_for, question as Q

TB = "tebak-bendera"
FLAGS = {"check_catalog": False, "check_counts": False}


def flag_q(seq, difficulty=1, **prompt_extra):
    prompt = {"instruction": "Bendera negara manakah ini?", "text": "Tebak benderanya!", "emoji": "🇯🇵"}
    prompt.update(prompt_extra)
    return Q(TB, "sd-a", seq, prompt, "Jepang", difficulty,
             payload={"options": ["Jepang", "Korea Selatan", "Thailand", "Brasil"]})


def flag_file():
    return [flag_q(1, 1), flag_q(2, 2, emoji="🇮🇩", text="Bendera ini milik negara apa?"),
            flag_q(3, 3, text="Negara apa yang memakai bendera ini?")]


def fix_answers(questions):
    """flag_q always answers Jepang; give the 🇮🇩 question a consistent answer."""
    for q in questions:
        if q["prompt"].get("emoji") == "🇮🇩":
            q["answer"] = "Indonesia"
            q["payload"]["options"] = ["Indonesia", "Malaysia", "Thailand", "Filipina"]
    return questions


class CatalogScenarios(unittest.TestCase):
    def test_catalog_lists_twenty_games_fifteen_for_level_one(self):
        self.assertEqual(len(catalog.CATALOG), 20)
        self.assertEqual(len(catalog.games_for_client(1)), 15)
        self.assertEqual(catalog.games_for_client(2), set(catalog.CATALOG))
        self.assertEqual(catalog.MAX_CLIENT, 2)
        for game_id in ("ragam-angka", "tebak-bendera", "dunia-hewan", "pancasila", "rambu-keselamatan"):
            self.assertEqual(catalog.CATALOG[game_id]["minClient"], 2, game_id)

    def test_jelajah_categories(self):
        self.assertEqual(catalog.JELAJAH_CATEGORIES,
                         ["dunia", "ipa", "ppkn", "sejarah", "kecakapan-hidup", "logika"])
        self.assertEqual(catalog.CATALOG["ragam-angka"]["category"], "numerasi")


class MetaScenarios(unittest.TestCase):
    def test_jelajah_ilmu_category_accepted(self):
        with Dataset() as ds:
            ds.add(TB, {"sd-a": fix_answers(flag_file())})
            self.assertEqual(ds.validate().lines(), [])

    def test_unknown_category_rejected(self):
        with Dataset() as ds:
            ds.add(TB, {"sd-a": fix_answers(flag_file())}, meta=meta_for(TB, ["sd-a"], category="geografi"))
            self.assertTrue(has(ds.validate(), "meta.category 'geografi'"))

    def test_curated_general_knowledge_game_without_sources_rejected(self):
        meta = meta_for(TB, ["sd-a"])
        del meta["sources"]
        with Dataset() as ds:
            ds.add(TB, {"sd-a": fix_answers(flag_file())}, meta=meta)
            self.assertTrue(has(ds.validate(), "meta.sources is required"))

    def test_source_entries_are_checked(self):
        bad = [{"title": "Situs", "url": "http://contoh.id"}, {"title": "UU", "url": "https://a.id", "citation": "x"},
               {"title": "", "citation": "UU No. 24 Tahun 2009"}]
        with Dataset() as ds:
            ds.add(TB, {"sd-a": fix_answers(flag_file())}, meta=meta_for(TB, ["sd-a"], sources=bad))
            report = ds.validate()
        self.assertTrue(has(report, "meta.sources[0].url must be an https URL"))
        self.assertTrue(has(report, "meta.sources[1] needs exactly one of url or citation"))
        self.assertTrue(has(report, "meta.sources[2].title"))

    def test_citation_source_accepted(self):
        sources = [{"title": "Undang-Undang tentang Bendera, Bahasa, dan Lambang Negara",
                    "citation": "UU No. 24 Tahun 2009"}]
        with Dataset() as ds:
            ds.add(TB, {"sd-a": fix_answers(flag_file())}, meta=meta_for(TB, ["sd-a"], sources=sources))
            self.assertEqual(ds.validate().lines(), [])

    def test_min_client_must_match_catalog(self):
        with Dataset() as ds:
            ds.add(TB, {"sd-a": fix_answers(flag_file())}, meta=meta_for(TB, ["sd-a"], minClient=1))
            report = ds.validate(check_catalog=True)
        self.assertTrue(has(report, "meta.minClient 1 differs from the catalog (2)"))


class InstructionScenarios(unittest.TestCase):
    def test_per_question_instruction(self):
        with Dataset() as ds:
            ds.add(TB, {"sd-a": fix_answers(flag_file())})
            self.assertEqual(ds.validate().lines(), [])

    def test_empty_or_long_instruction_rejected(self):
        questions = fix_answers(flag_file())
        questions[0]["prompt"]["instruction"] = "  "
        questions[1]["prompt"]["instruction"] = "x" * 81
        with Dataset() as ds:
            ds.add(TB, {"sd-a": questions})
            report = ds.validate()
        self.assertIn("prompt.instruction must be a non-empty string", messages(report, "tebak-bendera.sd-a.0001"))
        self.assertTrue(any("at most 80 characters" in m for m in messages(report, "tebak-bendera.sd-a.0002")))

    def test_missing_instruction_rejected(self):
        questions = fix_answers(flag_file())
        del questions[2]["prompt"]["instruction"]
        with Dataset() as ds:
            ds.add(TB, {"sd-a": questions})
            report = ds.validate()
        self.assertEqual(messages(report, "tebak-bendera.sd-a.0003"), ["prompt.instruction is required for this game"])

    def test_first_wave_games_need_no_instruction(self):
        q = Q("hitung-cepat", "sd-a", 1, {"text": "1 + 1"}, 2, 1)
        with Dataset() as ds:
            ds.add("hitung-cepat", {"sd-a": [q, Q("hitung-cepat", "sd-a", 2, {"text": "2 + 1"}, 3, 2),
                                             Q("hitung-cepat", "sd-a", 3, {"text": "3 + 1"}, 4, 3)]})
            self.assertEqual(ds.validate().lines(), [])


class ForbiddenCharacterScenarios(unittest.TestCase):
    def test_persian_digit_rejected(self):
        questions = fix_answers(flag_file())
        questions[0]["explanation"] = "Angka ۴ bukan angka Arab standar."
        with Dataset() as ds:
            ds.add(TB, {"sd-a": questions})
            report = ds.validate()
        self.assertTrue(any("Persian digits ['U+06F4']" in m for m in messages(report, "tebak-bendera.sd-a.0001")))

    def test_arabic_digits_accepted(self):
        questions = fix_answers(flag_file())
        questions[0]["explanation"] = "Angka ٤ sama dengan 4."
        with Dataset() as ds:
            ds.add(TB, {"sd-a": questions})
            self.assertEqual(ds.validate().lines(), [])

    def test_bidi_control_character_rejected(self):
        questions = fix_answers(flag_file())
        questions[1]["prompt"]["text"] = "Bendera‮ ini milik negara apa?"
        with Dataset() as ds:
            ds.add(TB, {"sd-a": questions})
            report = ds.validate()
        self.assertTrue(any("U+202E" in m for m in messages(report, "tebak-bendera.sd-a.0002")))

    def test_bidi_control_in_meta_rejected(self):
        with Dataset() as ds:
            ds.add(TB, {"sd-a": fix_answers(flag_file())}, meta=meta_for(TB, ["sd-a"], title="Tebak⁦ Bendera"))
            self.assertTrue(has(ds.validate(), "U+2066"))


class ClientManifestScenarios(unittest.TestCase):
    def add_two_games(self, ds):
        ds.add("hitung-cepat", {"sd-a": [Q("hitung-cepat", "sd-a", i, {"text": f"{i} + 1"}, i + 1, i)
                                         for i in (1, 2, 3)]})
        ds.add(TB, {"sd-a": fix_answers(flag_file())})

    def test_new_game_hidden_from_level_one_clients(self):
        with Dataset() as ds:
            self.add_two_games(ds)
            report, built = build_manifest.write_all(ds.root, version="1.3.0", **FLAGS)
            level1 = jsonio.read(ds.path("manifest.json"))
            level2 = jsonio.read(ds.path("manifest-2.json"))
            self.assertEqual([g["gameId"] for g in level1["games"]], ["hitung-cepat"])
            self.assertEqual([g["gameId"] for g in level2["games"]], ["hitung-cepat", TB])
            self.assertEqual(level1["datasetVersion"], level2["datasetVersion"])
            self.assertEqual(level1["games"][0], level2["games"][0])
            self.assertEqual(validator.validate(ds.root, **FLAGS).lines(), [])

    def test_missing_level_manifest_reported(self):
        with Dataset() as ds:
            self.add_two_games(ds)
            build_manifest.write_all(ds.root, version="1.3.0", **FLAGS)
            os.remove(ds.path("manifest-2.json"))
            self.assertTrue(has(validator.validate(ds.root, **FLAGS), "manifest-2.json is missing"))

    def test_manifests_must_share_one_version(self):
        with Dataset() as ds:
            self.add_two_games(ds)
            build_manifest.write_all(ds.root, version="1.3.0", **FLAGS)
            data = jsonio.read(ds.path("manifest-2.json"))
            data["datasetVersion"] = "1.4.0"
            jsonio.write(ds.path("manifest-2.json"), data)
            self.assertTrue(has(validator.validate(ds.root, **FLAGS), "share one datasetVersion"))

    def test_stale_level_manifest_removed_and_flagged(self):
        with Dataset() as ds:
            ds.add("hitung-cepat", {"sd-a": [Q("hitung-cepat", "sd-a", i, {"text": f"{i} + 1"}, i + 1, i)
                                             for i in (1, 2, 3)]})
            jsonio.write(ds.path("manifest-2.json"), {"schemaVersion": 1})
            self.assertTrue(has(validator.validate(ds.root, **FLAGS), "unexpected file at the dataset root"))
            build_manifest.write_all(ds.root, version="1.3.0", **FLAGS)
            self.assertFalse(os.path.exists(ds.path("manifest-2.json")))
            self.assertEqual(validator.validate(ds.root, **FLAGS).lines(), [])

    def test_first_wave_stays_visible_to_installed_apps(self):
        """A Jelajah game that claims level 1 ends up in manifest.json, which the catalog check rejects."""
        with Dataset() as ds:
            self.add_two_games(ds)
            jsonio.write(ds.path(f"{TB}/meta.json"), jsonio.canonical_meta(meta_for(TB, ["sd-a"], minClient=1)))
            build_manifest.write_all(ds.root, version="1.3.0", **FLAGS)
            report = validator.validate(ds.root, check_counts=False)
        self.assertTrue(has(report, f"lists {TB}, which needs a client level above 1"))
        self.assertTrue(has(report, "catalog game kata-baku (minClient <= 1) is not listed"))

    def test_level_of_a_dataset(self):
        with Dataset() as ds:
            self.add_two_games(ds)
            self.assertEqual(manifest.max_level(ds.root), 2)



class ReadmeDocumentsNewFields(unittest.TestCase):
    def test_every_new_field_is_documented(self):
        here = os.path.dirname(__file__)
        for rel in (("..", "..", "..", "aksara-go", "README.md"), ("..", "README.md")):
            with open(os.path.join(here, *rel), encoding="utf-8") as fh:
                text = fh.read()
            for word in ("minClient", "sources", "instruction", "manifest-2.json", "U+06F0"):
                self.assertIn(word, text, f"{rel[-2]}/README.md should mention {word}")
        with open(os.path.join(here, "..", "..", "..", "aksara-go", "README.md"), encoding="utf-8") as fh:
            text = fh.read()
        for category in catalog.JELAJAH_CATEGORIES:
            self.assertIn(f"`{category}`", text)


if __name__ == "__main__":
    unittest.main()
