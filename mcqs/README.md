# Chapter-wise MCQ folders

Every chapter of the BMLT/DMLT curriculum has its own folder here:

```
mcqs/
  index.json                 lists every chapter pack
  m1-cell-biology/
    questions.json           that chapter's questions
    README.md                copy-paste AI prompt for this chapter
  m1-blood-circulation/
    questions.json
    README.md
  ... one folder per chapter ...
```

The app downloads these folders from GitHub, stores the questions on the phone
and keeps them **offline**. The bundled 281 questions that ship inside the APK
stay available even if the phone never connects.

`questions.json` in each folder starts with that chapter's questions copied from
the bundled bank. The app skips exact duplicates, so those starters are a
reference/backup — only **new** questions appear under *Downloaded MCQ packs*.

## Add questions to one chapter

1. Open that chapter's folder, for example `mcqs/m1-cell-biology/`.
2. Open `README.md` and copy the prompt inside the code block.
3. Paste the prompt into ChatGPT, Gemini, Claude or any AI. Change only
   `[NUMBER]` if you want a different number of questions.
4. The AI returns a JSON object. Copy its `questions` array into that folder's
   `questions.json` (keep `schema`, `chapter_id` and `title`).
5. Commit and push to the `main` branch.
6. In the app: **Exam Centre → Downloaded MCQ packs → Sync now**.

The app checks all chapter folders, imports the non-empty ones, and shows only
packs that contain questions. A failed download never deletes the last working
offline copy.

## `questions.json` format

```json
{
  "schema": 1,
  "chapter_id": "m1-cell-biology",
  "title": "Cell Biology",
  "questions": [
    {
      "id": "ai-01",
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

| Field | Required | Notes |
|---|---|---|
| `stem` | yes | The question text. `question` is accepted as an alias. |
| `options` | yes | 2–10 non-empty strings |
| `correct_index` | yes | Zero-based index into `options` |
| `id` | no | Unique inside the folder; the app prefixes it |
| `chapter_id` | no | Falls back to the folder/index chapter |
| `explanation` | no | Shown during solution review |
| `difficulty` | no | `easy`, `medium` or `hard` |
| `marks` | no | 1–10 (default `1`) |

## `index.json`

`index.json` already lists all 112 chapter folders with their `file` path and the
number of starter questions. You normally do **not** need to edit it. If you add
a new chapter folder, add one entry:

```json
{
  "id": "chapter-id",
  "title": "Chapter title · Subject",
  "file": "mcqs/chapter-id/questions.json",
  "subject_id": "subject-id",
  "chapter_id": "chapter-id"
}
```

## Limits and validation

- Maximum 200 packs, 500 questions per pack, 2 MB per file.
- Invalid questions are skipped; other packs still download.
- A complete successful sync replaces the downloaded questions. Removing all
  questions from a folder and syncing again removes that pack from the app
  (past attempt scores are kept).
- Before pushing, validate the repository:

```bash
python3 tools/validate_mcq_pack.py content-repo/mcqs/index.json
```

The `tools/scaffold_chapter_mcqs.py` script created this structure. Running it
again with `--force` overwrites the folder files, so do not use it after you
start editing questions.
