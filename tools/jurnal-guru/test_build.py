"""Tes validator dataset Jurnal Guru. Jalankan dari akar dataset-api:

    python -I tools/jurnal-guru/test_build.py
"""
from __future__ import annotations

import importlib.util
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("build_jurnal_guru", HERE / "build.py")
build = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = build  # dataclass butuh modulnya terdaftar
_spec.loader.exec_module(build)


class TesValidator(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp())
        self.jalur = build.Jalur(self.tmp / "jurnal-guru", self.tmp / "tools")
        shutil.copytree(build.DEFAULT.src, self.jalur.src)
        self.jalur.tools.mkdir()
        shutil.copy(build.DEFAULT.config, self.jalur.config)
        if build.DEFAULT.lock.exists():
            shutil.copy(build.DEFAULT.lock, self.jalur.lock)

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp)

    def ubah(self, rel: str, fn) -> None:
        f = self.jalur.src / rel
        doc = json.loads(f.read_text(encoding="utf-8"))
        fn(doc)
        f.write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")

    def gagal_dengan(self, potongan: str, version: str | None = None) -> None:
        with self.assertRaises(build.Gagal) as ctx:
            build.validate(self.jalur, version)
        pesan = "\n".join(ctx.exception.items)
        self.assertIn(potongan, pesan)

    def test_dataset_asli_lolos_dan_check_bersih(self) -> None:
        build.validate(self.jalur)
        self.assertEqual([], build.jalankan(self.jalur, check=True, version=None))

    def test_id_ganda(self) -> None:
        self.ubah("mapel.json", lambda d: d["mapel"].append(dict(d["mapel"][0], nama="Lain")))
        self.gagal_dengan("id ganda: 'pancasila'")

    def test_jenjang_tidak_dikenal(self) -> None:
        self.ubah("mapel.json", lambda d: d["mapel"][0]["jenjang"].append("tk"))
        self.gagal_dengan("jenjang tidak dikenal: 'tk'")

    def test_label_semua_tidak_boleh_dipakai(self) -> None:
        self.ubah("mapel.json", lambda d: d["mapel"][0]["jenjang"].append("lainnya"))
        self.gagal_dengan("menampilkan semua mapel")

    def test_kelompok_salah(self) -> None:
        self.ubah("mapel.json", lambda d: d["mapel"][0].update(kelompok="olahraga"))
        self.gagal_dengan("kelompok harus salah satu dari")

    def test_nama_kosong_dan_nama_ganda(self) -> None:
        self.ubah("mapel.json", lambda d: d["mapel"][0].update(nama=" "))
        self.gagal_dengan("nama wajib diisi")

    def test_nama_ganda_tanpa_beda_huruf(self) -> None:
        self.ubah("mapel.json", lambda d: d["mapel"][1].update(nama="pendidikan pancasila"))
        self.gagal_dengan("nama ganda")

    def test_id_hilang_ditolak_retired_boleh(self) -> None:
        build.jalankan(self.jalur, check=False, version=None)
        self.ubah("mapel.json", lambda d: d["mapel"].pop())
        self.gagal_dengan("id hilang tanpa retired")

    def test_retired_lolos(self) -> None:
        build.jalankan(self.jalur, check=False, version=None)
        self.ubah("mapel.json", lambda d: d["mapel"][-1].update(retired=True))
        build.validate(self.jalur)

    def test_versi_tidak_naik(self) -> None:
        self.gagal_dengan("harus lebih tinggi", version="1.0.0")

    def test_versi_naik_menulis_manifest(self) -> None:
        build.jalankan(self.jalur, check=False, version="1.0.1")
        manifest = json.loads((self.jalur.src / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual("1.0.1", manifest["datasetVersion"])

    def test_schema_salah(self) -> None:
        self.ubah("jenjang.json", lambda d: d.update(schemaVersion=2))
        self.gagal_dengan("schemaVersion harus 1")


if __name__ == "__main__":
    unittest.main(verbosity=1)
