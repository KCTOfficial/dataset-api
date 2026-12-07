"""Validasi dan buat manifest dataset Jurnal Guru (sumber satu-satunya: jurnal-guru/ di repo ini).

File:
  jurnal-guru/jenjang.json            pilihan tingkat sekolah di profil guru
  jurnal-guru/mapel.json              daftar saran mapel dengan kelompok dan label jenjang
  jurnal-guru/manifest.json           dibuat oleh skrip ini (checksum SHA-256 dan status)
  tools/jurnal-guru/dataset.json      versi dataset dan status draft/reviewed per file
  tools/jurnal-guru/ids.lock.json     semua id yang pernah terbit (dibuat skrip ini, jangan diedit manual)

Pemakaian (dari akar repo dataset-api):
  python -I tools/jurnal-guru/build.py                   validasi, rapikan format, tulis manifest
  python -I tools/jurnal-guru/build.py --version 1.1.0   sama, sekaligus menaikkan versi
  python -I tools/jurnal-guru/build.py --check           hanya memeriksa; gagal kalau ada yang belum diperbarui
Format file: indent 2, UTF-8 tanpa BOM, LF, baris baru di akhir (sama dengan dataset Sambung Titik).
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SUPPORTED_SCHEMA = 1
MAX_FILE_BYTES = 1024 * 1024
FILES = ("jenjang.json", "mapel.json")
KELOMPOK = ("umum", "agama")
MAKS_TEKS = 60
ID_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
SEMVER_RE = re.compile(r"^\d+\.\d+\.\d+$")


@dataclass(frozen=True)
class Jalur:
    """Letak sumber dan alat; bisa diarahkan ke folder lain untuk tes."""
    src: Path
    tools: Path

    @property
    def config(self) -> Path:
        return self.tools / "dataset.json"

    @property
    def lock(self) -> Path:
        return self.tools / "ids.lock.json"


DEFAULT = Jalur(ROOT / "jurnal-guru", ROOT / "tools" / "jurnal-guru")


class Gagal(Exception):
    """Dataset tidak lolos validasi; [items] berisi pesan '<file>: <pesan>'."""

    def __init__(self, items: list[str]) -> None:
        super().__init__("\n".join(items))
        self.items = items


class Problems:
    def __init__(self) -> None:
        self.items: list[str] = []

    def add(self, where: str, msg: str) -> None:
        self.items.append(f"{where}: {msg}")

    def raise_if_any(self) -> None:
        if self.items:
            raise Gagal(self.items)


def semver(v: str) -> tuple[int, ...]:
    return tuple(int(x) for x in v.split("."))


def teks(p: Problems, where: str, nilai, nama: str) -> str | None:
    if not isinstance(nilai, str) or not nilai.strip():
        p.add(where, f"{nama} wajib diisi")
        return None
    if nilai != nilai.strip() or "  " in nilai:
        p.add(where, f"{nama} tidak boleh berspasi di awal/akhir atau ganda: '{nilai}'")
    if len(nilai) > MAKS_TEKS:
        p.add(where, f"{nama} lebih dari {MAKS_TEKS} karakter")
    return nilai


def check_ids(p: Problems, rel: str, items: list) -> list[str]:
    ids: list[str] = []
    for i, x in enumerate(items):
        if not isinstance(x, dict):
            p.add(rel, f"item {i + 1} harus objek")
            continue
        iid = x.get("id")
        if not isinstance(iid, str) or not ID_RE.match(iid):
            p.add(rel, f"item {i + 1}: id tidak sah: {iid!r} (huruf kecil, angka, tanda hubung)")
            continue
        if iid in ids:
            p.add(rel, f"id ganda: '{iid}'")
        ids.append(iid)
        if "retired" in x and not isinstance(x["retired"], bool):
            p.add(rel, f"'{iid}': retired harus true/false")
    return ids


def check_unik_nama(p: Problems, rel: str, items: list, kunci: str) -> None:
    dilihat: dict[str, str] = {}
    for x in items:
        if not isinstance(x, dict) or x.get("retired") is True or not isinstance(x.get(kunci), str):
            continue
        k = x[kunci].strip().lower()
        if k in dilihat:
            p.add(rel, f"{kunci} ganda: '{x[kunci]}' ('{dilihat[k]}' dan '{x.get('id')}')")
        dilihat[k] = x.get("id")


def check_jenjang(p: Problems, doc: dict) -> dict[str, dict]:
    rel = "jenjang.json"
    items = doc.get("jenjang")
    if not isinstance(items, list) or not items:
        p.add(rel, "jenjang harus daftar yang tidak kosong")
        return {}
    check_ids(p, rel, items)
    hasil: dict[str, dict] = {}
    for x in items:
        if not isinstance(x, dict) or not isinstance(x.get("id"), str):
            continue
        teks(p, f"{rel} '{x['id']}'", x.get("label"), "label")
        if "semua" in x and not isinstance(x["semua"], bool):
            p.add(rel, f"'{x['id']}': semua harus true/false")
        hasil[x["id"]] = x
    check_unik_nama(p, rel, items, "label")
    if not any(x.get("retired") is not True for x in hasil.values()):
        p.add(rel, "harus ada paling sedikit satu jenjang yang aktif")
    return hasil


def check_mapel(p: Problems, doc: dict, jenjang: dict[str, dict]) -> None:
    rel = "mapel.json"
    items = doc.get("mapel")
    if not isinstance(items, list) or not items:
        p.add(rel, "mapel harus daftar yang tidak kosong")
        return
    check_ids(p, rel, items)
    for x in items:
        if not isinstance(x, dict) or not isinstance(x.get("id"), str):
            continue
        where = f"{rel} '{x['id']}'"
        teks(p, where, x.get("nama"), "nama")
        if x.get("kelompok") not in KELOMPOK:
            p.add(where, f"kelompok harus salah satu dari {', '.join(KELOMPOK)}: {x.get('kelompok')!r}")
        label = x.get("jenjang")
        if not isinstance(label, list) or not label:
            p.add(where, "jenjang harus daftar id jenjang yang tidak kosong")
            continue
        if len(set(label)) != len(label):
            p.add(where, "jenjang berisi id ganda")
        for j in label:
            if j not in jenjang:
                p.add(where, f"jenjang tidak dikenal: {j!r}")
            elif jenjang[j].get("semua") is True:
                p.add(where, f"jenjang '{j}' menampilkan semua mapel; tidak perlu dipakai sebagai label")
    check_unik_nama(p, rel, items, "nama")


def check_lock(p: Problems, jalur: Jalur, ids: dict[str, list[str]]) -> dict[str, list[str]]:
    """Id yang pernah terbit tidak boleh hilang; pakai retired untuk menyembunyikan."""
    if not jalur.lock.exists():
        return ids
    old = json.loads(jalur.lock.read_text(encoding="utf-8"))
    merged: dict[str, list[str]] = {}
    for ns in sorted(set(old) | set(ids)):
        before, now = old.get(ns, []), ids.get(ns, [])
        missing = [i for i in before if i not in now]
        if missing:
            p.add("ids.lock.json", f"{ns}: id hilang tanpa retired: {', '.join(missing)}")
        merged[ns] = before + [i for i in now if i not in before]
    return merged


def validate(jalur: Jalur = DEFAULT, version: str | None = None) -> tuple[dict[str, dict], dict[str, list[str]], dict]:
    cfg = json.loads(jalur.config.read_text(encoding="utf-8"))
    p = Problems()
    if version is not None:
        if not SEMVER_RE.match(version):
            p.add("--version", f"harus semver, misalnya 1.1.0: {version!r}")
        elif semver(version) <= semver(cfg["datasetVersion"]):
            p.add("--version", f"harus lebih tinggi dari {cfg['datasetVersion']}: aplikasi hanya mengambil versi yang lebih baru")
        else:
            cfg["datasetVersion"] = version
    if not SEMVER_RE.match(cfg.get("datasetVersion", "")):
        p.add("dataset.json", "datasetVersion harus semver, misalnya 1.0.0")
    status = cfg.get("status", {})
    for rel in FILES:
        if status.get(rel) not in ("draft", "reviewed"):
            p.add("dataset.json", f"status {rel} harus draft atau reviewed")
    for rel in status:
        if rel not in FILES:
            p.add("dataset.json", f"{rel} tidak dikenal")
    data: dict[str, dict] = {}
    for rel in FILES:
        f = jalur.src / rel
        if not f.exists():
            p.add(rel, "file tidak ada")
            continue
        raw = f.read_bytes()
        if len(raw) > MAX_FILE_BYTES:
            p.add(rel, "lebih dari 1 MB")
        try:
            data[rel] = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as e:
            p.add(rel, f"JSON tidak sah: {e}")
            continue
        if not isinstance(data[rel], dict) or data[rel].get("schemaVersion") != SUPPORTED_SCHEMA:
            p.add(rel, f"schemaVersion harus {SUPPORTED_SCHEMA}")
    p.raise_if_any()
    jenjang = check_jenjang(p, data["jenjang.json"])
    check_mapel(p, data["mapel.json"], jenjang)
    ids = {
        "jenjang": [x["id"] for x in data["jenjang.json"].get("jenjang", []) if isinstance(x, dict) and "id" in x],
        "mapel": [x["id"] for x in data["mapel.json"].get("mapel", []) if isinstance(x, dict) and "id" in x],
    }
    merged = check_lock(p, jalur, ids)
    p.raise_if_any()
    return data, merged, cfg


def canonical(doc: dict) -> bytes:
    """Bentuk terbit: indent 2, UTF-8 tanpa BOM, LF, baris baru di akhir. Checksum dihitung dari bentuk ini."""
    return (json.dumps(doc, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def build_outputs(data: dict[str, dict], cfg: dict) -> dict[str, bytes]:
    outputs: dict[str, bytes] = {}
    entries = []
    for rel in sorted(data):
        body = canonical(data[rel])
        entries.append({"path": rel, "sha256": hashlib.sha256(body).hexdigest(), "status": cfg["status"][rel]})
        outputs[rel] = body
    manifest = {"schemaVersion": SUPPORTED_SCHEMA, "datasetVersion": cfg["datasetVersion"], "files": entries}
    outputs["manifest.json"] = canonical(manifest)
    return outputs


def jalankan(jalur: Jalur, check: bool, version: str | None) -> list[str]:
    """Validasi lalu tulis (atau periksa) semua keluaran. Mengembalikan daftar file yang (perlu) diperbarui."""
    data, merged, cfg = validate(jalur, version)
    stale: list[str] = []
    if version is not None and not check:
        jalur.config.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
        stale.append(jalur.config.name)
    for rel, body in build_outputs(data, cfg).items():
        f = jalur.src / rel
        if not f.exists() or f.read_bytes() != body:
            stale.append(rel)
            if not check:
                f.write_bytes(body)
    lock_body = json.dumps(merged, ensure_ascii=False, indent=2) + "\n"
    if not jalur.lock.exists() or jalur.lock.read_text(encoding="utf-8") != lock_body:
        stale.append(jalur.lock.name)
        if not check:
            jalur.lock.write_text(lock_body, encoding="utf-8", newline="\n")
    return stale


def parse_args(argv: list[str]) -> tuple[bool, str | None]:
    check, version = False, None
    it = iter(argv)
    for a in it:
        if a == "--check":
            check = True
        elif a == "--version":
            version = next(it, "")
        else:
            raise SystemExit(f"Argumen tidak dikenal: {a}")
    if check and version:
        raise SystemExit("--check tidak bisa dipakai bersama --version")
    return check, version


def main() -> None:
    check, version = parse_args(sys.argv[1:])
    try:
        stale = jalankan(DEFAULT, check, version)
    except Gagal as g:
        print("Dataset tidak lolos validasi:", file=sys.stderr)
        for i in g.items:
            print(f"  - {i}", file=sys.stderr)
        sys.exit(1)
    cfg = json.loads(DEFAULT.config.read_text(encoding="utf-8"))
    if check:
        if stale:
            print("Manifest atau format belum diperbarui. Jalankan: python -I tools/jurnal-guru/build.py", file=sys.stderr)
            for x in stale:
                print(f"  - {x}", file=sys.stderr)
            sys.exit(1)
        print(f"Dataset {cfg['datasetVersion']} valid dan manifest sudah terbaru.")
        return
    print(f"Dataset {cfg['datasetVersion']}: {len(FILES)} file. Diperbarui: {len(stale)}.")
    for x in stale:
        print(f"  - {x}")
    print("Berikutnya: commit dan push, lalu purge jsDelivr (lihat tools/jurnal-guru/README.md).")


if __name__ == "__main__":
    main()
