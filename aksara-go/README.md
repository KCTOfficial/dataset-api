# AksaraGo question bank

Static JSON questions and answers for the AksaraGo learning app (SD, SMP, SMA).
Everything here is generated or checked by the tools in [`../tools/aksara-go/`](../tools/aksara-go/);
run `python -I tools/aksara-go/validate.py` before publishing any change.

## Layout

```
aksara-go/
+-- manifest.json          <- start here: every game and file, with counts, SHA-256 and review status
+-- manifest-2.json        <- the same for client level 2 (adds the Jelajah Ilmu games, see "Manifests")
+-- <game-id>/
    +-- meta.json          <- title, instruction, interaction, colors, segments, review records
    +-- <segment>.json     <- one file per education segment the game supports
```

Segments follow Kurikulum Merdeka phases:

| segment | jenjang | grades |
|---|---|---|
| `sd-a` | SD | 1-2 (Fase A) |
| `sd-b` | SD | 3-4 (Fase B) |
| `sd-c` | SD | 5-6 (Fase C) |
| `smp` | SMP | 7-9 (Fase D) |
| `sma` | SMA | 10-12 (Fase E-F) |

A game that doesn't support a segment simply has no file for it.

## Question file

```json
{
  "schemaVersion": 1,
  "gameId": "hitung-cepat",
  "segment": "sd-c",
  "jenjang": "SD",
  "interaction": "NUMPAD",
  "questions": [ ... ]
}
```

Each question:

| field | required | meaning |
|---|---|---|
| `id` | yes | `<gameId>.<segment>.<NNNN>`, unique across the dataset. Never reused once published. |
| `difficulty` | yes | 1-5. Files are sorted by difficulty. |
| `prompt` | yes | Object with at least `text`, plus optional `instruction`, `hint`, `emoji`, `number`, `letters`, `sequence`, `left`, `right`. |
| `answer` | yes | String or integer, depending on the interaction. |
| `interaction` | no | Overrides the file's default interaction for this question. |
| `payload` | no | Interaction-specific data (`options`, `distractors`, `relation`, `rule`). |
| `explanation` | no | One short Indonesian sentence shown after answering. |

`prompt.instruction` (at most 80 characters) is the exact action for this question, e.g. `"Bendera negara manakah ini?"`. The app shows it instead of its own sentence. It is required in every game with `minClient` 2 or higher. `prompt.emoji` is one emoji shown large above the text, e.g. a flag.

The data never says *how* a level presents an answer (letter tiles, word tiles, or typing).
The app decides that, so one question can be reused across levels.

## Interactions

### `NUMPAD`: integer answer (optional 4 `options` for a multiple-choice fallback)
```json
{"id": "hitung-cepat.sd-c.0001", "difficulty": 2, "prompt": {"text": "2 + 4 × 5"}, "answer": 22, "payload": {"options": [22, 30, 21, 23]}}
```

### `TILE_BANK`: assemble the answer from tiles; `distractors` are extra tiles
```json
{"id": "tebak-angka.sd-b.0001", "difficulty": 4, "prompt": {"text": "2020", "number": 2020}, "answer": "dua ribu dua puluh", "payload": {"distractors": ["ratus", "tiga", "belas"]}}
```

### `FILL_GAP`: `_` marks each missing letter
```json
{"id": "lengkapi-kata.sd-a.0001", "difficulty": 2, "prompt": {"text": "H_RI_A_", "hint": "Hewan buas bergaris", "emoji": "🐯"}, "answer": "HARIMAU"}
```

### `MULTI_CHOICE`: pick one of 2-4 `options`
```json
{"id": "kata-baku.smp.0001", "difficulty": 1, "prompt": {"text": "Mana penulisan yang baku?"}, "answer": "apotek", "payload": {"options": ["apotek", "apotik"]}, "explanation": "Bentuk baku menurut KBBI adalah apotek."}
```

### `MATCH_PAIRS`: the matching word for `prompt.text`, with its `relation`
```json
{"id": "sinonim-antonim.sd-b.0001", "difficulty": 1, "prompt": {"text": "besar"}, "answer": "kecil", "payload": {"relation": "antonim", "options": ["kecil", "luas", "tinggi", "berat"]}}
```

### `COMPARE`: the answer is `<`, `>` or `=`
```json
{"id": "banding-angka.smp.0001", "difficulty": 2, "prompt": {"text": "3/4 ? 0,7", "left": "3/4", "right": "0,7"}, "answer": ">"}
```

## Game metadata

`<game-id>/meta.json` holds `gameId`, `title`, `description`, `category`, `contentKind` (`procedural` or `curated`), `interaction`, `instruction`, `emoji`, `colorToken`, `segments`, and optionally `minClient`, `sources`, and `review`.

| field | meaning |
|---|---|
| `category` | A core category shown on Home: `numerasi`, `literasi`, `budaya`. Or a Jelajah Ilmu topic: `dunia`, `ipa`, `ppkn`, `sejarah`, `kecakapan-hidup`, `logika`. |
| `minClient` | Lowest client level that can render the game (default 1). The Jelajah Ilmu wave uses 2. |
| `sources` | References the facts come from. Required for curated games with `minClient` 2 or higher. Each entry has a `title` and either an https `url` or a `citation` (e.g. `"UU No. 24 Tahun 2009"`). |
| `review` | Human review records per segment (`sha256`, `date`, `role`), for curated games. |

## Number formatting

- Display text uses Indonesian formatting: `.` for thousands from 10.000 upward (`1.250.000`), `,` for decimals (`3,25`).
- Four-digit numbers have no separator (`2020`), the way children see years.
- Operators in display text: `×`, `÷`, and `−` (U+2212). Never `*`, `x`, or ASCII `-`. Exponents are superscripts (`2³`); logarithms use Indonesian notation (`²log 8`).
- Machine-readable values (`answer`, `payload`) are plain JSON numbers.
- Arabic digits use only U+0660-U+0669 (`٠١٢٣٤٥٦٧٨٩`), never the Persian forms U+06F0-U+06F9.
- No string contains bidirectional control characters (U+061C, U+200E, U+200F, U+202A-U+202E, U+2066-U+2069). Display direction is the app's job.

## Manifests

```json
{
  "schemaVersion": 1,
  "datasetVersion": "1.0.0",
  "games": [
    {"gameId": "hitung-cepat", "meta": "hitung-cepat/meta.json", "metaSha256": "...",
     "files": [{"path": "hitung-cepat/sd-a.json", "gameId": "hitung-cepat", "segment": "sd-a",
                "jenjang": "SD", "questionCount": 120, "sha256": "...", "status": "reviewed"}]}
  ]
}
```

- `sha256` is computed over the file's exact bytes. A client whose cached copy has the same digest doesn't need to download again.
- `status` is `reviewed` or `draft`. Procedural games (answers recomputed by the validator) are `reviewed` once valid. Curated games stay `draft` until a human review is recorded in `meta.json` under `review.<segment>` (`sha256`, `date`, `role`), and they fall back to `draft` automatically if the file changes after review.
- `manifest.json` lists only the games a level-1 client can render (`minClient` 1), so installed apps never see games they cannot show. For each higher level N, `manifest-N.json` lists every game with `minClient` up to N. All manifests share one `datasetVersion` and point to the same files. A client reads only the manifest for its own level.
- Manifests are generated by `tools/aksara-go/build_manifest.py`; never edit them by hand.

All files are UTF-8 without BOM, with LF line endings and 2-space indentation (see `.gitattributes`).
