# GitHub MCQ packs

The app can load extra MCQs from this folder. The bundled 281 questions stay in
the APK; these packs are **extra** and are downloaded only when the student taps
**Sync now** (or automatically at most once every 6 hours).

After the first successful download the questions are stored in the app's local
database **and** in app-private storage, so they keep working with no internet
and survive app updates.

## Add a pack

1. Copy `_template.json` to a new file, for example `bmlt-extra-01.json`.
2. Fill in the questions. Every question must use an existing `chapter_id` from
   the bundled curriculum. The app reads `subject_id` from that chapter, so a
   wrong subject can never break the database.
3. Open `index.json` and add one entry:

```json
{
  "id": "bmlt-extra-01",
  "title": "BMLT Extra Practice — Haematology",
  "file": "mcqs/bmlt-extra-01.json",
  "chapter_id": "m1-cell-biology"
}
```

4. Commit and push to the `main` branch. The app fetches from:

```
https://raw.githubusercontent.com/Sagar-9614/bmlt-premium-academy-content/main/mcqs/index.json
```

Students tap **Exam Centre → Downloaded MCQ packs → Sync now**.

## `index.json` fields

| Field | Required | Meaning |
|---|---|---|
| `id` | yes | Unique pack id: letters, numbers, `-` or `_`, max 48 characters |
| `title` | yes | Shown on the MCQ library screen |
| `file` | yes | Path inside this repository, e.g. `mcqs/my-pack.json` |
| `subject_id` | no | Default subject (the chapter's real subject always wins) |
| `chapter_id` | no | Default chapter for questions that do not set one |

## Pack file

A pack file can be a JSON object with a `questions` array (recommended) or a
bare JSON array of questions.

```json
{
  "schema": 1,
  "pack_id": "bmlt-extra-01",
  "title": "BMLT Extra Practice — Haematology",
  "chapter_id": "m1-cell-biology",
  "questions": [
    {
      "id": "q1",
      "stem": "Which stain is used for reticulocyte counting?",
      "options": [
        "New methylene blue",
        "Leishman stain",
        "Ziehl–Neelsen stain",
        "Gram stain"
      ],
      "correct_index": 0,
      "explanation": "Reticulocytes are stained with new methylene blue or brilliant cresyl blue.",
      "difficulty": "easy",
      "marks": 1
    }
  ]
}
```

### Question fields

| Field | Required | Notes |
|---|---|---|
| `stem` | yes | The question text. `question` is accepted as an alias. |
| `options` | yes | 2–10 non-empty strings |
| `correct_index` | yes | Zero-based index into `options` |
| `id` | no | Unique inside the pack; the app prefixes it with `gh-<pack>-` |
| `chapter_id` | no | Falls back to the pack/index default |
| `subject_id` | no | Ignored when it conflicts with the chapter |
| `explanation` | no | Shown during solution review |
| `difficulty` | no | `easy`, `medium` or `hard` (default `medium`) |
| `number` | no | Custom number shown in the runner; `0` uses the position |
| `marks` | no | 1–10 (default `1`) |

## Limits and safety

- Maximum 50 packs, 500 questions per pack, 2 MB per pack file.
- Invalid questions are skipped; a pack with no valid questions is still shown
  with **0 questions** so the owner notices it.
- A failed download never deletes the working offline copy. Only a complete,
  successful sync replaces the downloaded questions.
- Removing a pack from `index.json` and syncing again removes its questions from
  the app (past attempt scores are kept).
