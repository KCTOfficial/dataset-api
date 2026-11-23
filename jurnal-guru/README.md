# Jurnal Guru reference data

School levels and subject suggestions for the Jurnal Guru app (a personal teaching journal for teachers from primary school to university). Changing these files changes the app's **school level choices and subject suggestions without a new app release**. Teachers' journals are never sent anywhere; the app only downloads these public files.

**This folder is the only source.** Edit the JSON files here, then validate and rebuild the manifest from the `dataset-api` root (see [`tools/jurnal-guru/README.md`](../tools/jurnal-guru/README.md)):

```sh
python -I tools/jurnal-guru/build.py --version <strictly higher version>
```

The app repository (`mengajar`) keeps only a bundled snapshot, copied from here with `python -I tools/dataset/salin.py`.

## Layout

```
jurnal-guru/
+-- manifest.json   <- start here: every file with its SHA-256 and review status
+-- jenjang.json    <- school level options in the teacher profile
+-- mapel.json      <- subject suggestions, grouped (umum / agama) and labelled with school levels
```

## `jenjang.json`

```json
{ "schemaVersion": 1, "jenjang": [
  { "id": "sd-mi", "label": "SD/MI" },
  { "id": "lainnya", "label": "Lainnya", "semua": true }
] }
```

- `id`: stable id stored in the teacher profile.
- `label`: text shown in the app.
- `semua: true`: choosing this level shows every subject (for teachers whose level is not listed).

## `mapel.json`

```json
{ "schemaVersion": 1, "mapel": [
  { "id": "matematika", "nama": "Matematika", "kelompok": "umum", "jenjang": ["sd-mi", "smp-mts", "sma-smk-ma"] },
  { "id": "pai", "nama": "PAI", "kelompok": "agama", "jenjang": ["sd-mi", "smp-mts", "sma-smk-ma", "kuliah"] }
] }
```

- `nama`: exactly the text put into the subject field when chosen.
- `kelompok`: `umum` or `agama`; the app shows the groups in that order.
- `jenjang`: one or more level ids. A subject that exists at several levels is listed **once** with several labels. Do not use a level with `semua: true` as a label.
- Order in the file is the order shown in the app.

## Data rules

- **Stable ids.** A published `id` is never renamed or reused. To remove an item, set `"retired": true`; it stops appearing in the app. Journals store the subject **name as text**, so renaming or retiring a subject never changes saved journals.
- Names and labels are unique (case-insensitive), at most 60 characters, without leading, trailing, or double spaces.
- `datasetVersion` in the manifest is semver, and the app only adopts a **strictly higher** version, so every publish must bump it.
- `status` stays `draft` until a teacher has reviewed the file. The app uses the files regardless of status; the status is for editors.
- Checksums are computed over the exact bytes in this folder (2-space indent, UTF-8, LF, trailing newline).
