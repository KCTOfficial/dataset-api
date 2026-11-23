# Jurnal Guru dataset tools

Validation and manifest tool for the content in [`../../jurnal-guru/`](../../jurnal-guru/).
It uses only the **Python 3 standard library**. Run every command from the `dataset-api` repository root, with `python -I` (isolated mode).

## Layout

| Path | Purpose |
|---|---|
| `build.py` | Validates the dataset, normalizes the JSON format, writes `jurnal-guru/manifest.json`, and updates `ids.lock.json`. Exits non-zero on any violation. |
| `dataset.json` | `datasetVersion` and the review status (`draft` / `reviewed`) of each file. |
| `ids.lock.json` | Every id ever published, written by `build.py`. Do not edit by hand: it is how the build catches a removed id. |
| `test_build.py` | Tests for the validator (run on a temporary copy; never changes the real files). |

## Commands

```sh
# Validate, normalize, and rebuild the manifest (keeps the current version).
python -I tools/jurnal-guru/build.py

# Same, and bump the version. Only written when validation passes; must be strictly higher.
python -I tools/jurnal-guru/build.py --version 1.1.0

# Check only: fails when the manifest or a file's format is out of date. Writes nothing.
python -I tools/jurnal-guru/build.py --check

# Validator tests.
python -I tools/jurnal-guru/test_build.py
```

Violations are printed as `<file>: <message>`.

## What the build checks

- Both files exist, parse, are at most 1 MB, and have `schemaVersion` 1. Both have a status in `dataset.json`.
- Ids are lowercase letters, digits, and hyphens, unique, and never disappear: use `"retired": true` instead of deleting.
- Labels and names are present, at most 60 characters, without stray spaces, and unique (case-insensitive) among active items.
- At least one school level is active.
- Every subject has `kelompok` `umum` or `agama`, and a non-empty list of known level ids, none of them a level with `semua: true`.
- `--version` must be semver and strictly higher than the current version.

## Publishing changes

1. Edit `jurnal-guru/*.json`.
2. `python -I tools/jurnal-guru/build.py --version <next>` and `python -I tools/jurnal-guru/test_build.py`.
3. Commit and push to `main`.
4. Optional, to skip the jsDelivr cache (up to 12 hours): open `https://purge.jsdelivr.net/gh/KCTOfficial/dataset-api@main/jurnal-guru/manifest.json` and the same URL for each changed file.

Phones pick up the new version the next time the app checks (at most once a day, only with internet).
