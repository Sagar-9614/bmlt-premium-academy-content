# BMLT Premium Academy — Content Repository

This repository is the live curriculum source for the **BMLT Premium Academy**
Android app. The app never needs a new APK when a chapter, lesson, MCQ or video
changes.

## Files

| File | Purpose |
|---|---|
| `curriculum.json` | The complete curriculum: 12 subjects, 83 chapters, lessons, MCQs, viva, practicals, 170 verified videos and mock exams. |
| `version.json` | A small manifest the app checks on every launch: version, download URL, SHA-256 and size. |
| `.github/workflows/update-manifest.yml` | Rebuilds `version.json` automatically whenever `curriculum.json` changes. |

## How the app updates

1. On launch the app downloads `version.json` (about 300 bytes).
2. If the published version is newer than the installed content, it downloads
   `curriculum.json` and verifies the SHA-256 checksum.
3. The new pack replaces only the content tables in the local Room database.
   Student progress, notes, bookmarks and exam history are never touched.
4. If the phone is offline, or GitHub is unavailable, the last good content
   stays active. A fresh install always has the bundled copy as a fallback.

## Editing content

### From the BMLT Admin app (recommended)

The owner-only admin app edits chapters and videos visually, bumps the
`content_version`, commits `curriculum.json` to this repository and writes
`version.json` in the same publish step. No computer is needed.

### Directly on GitHub

1. Edit `curriculum.json` in the GitHub web editor.
2. Change `content_version` to a higher number, for example
   `2026.12.8` → `2026.12.9`.
3. Commit to `main`.
4. The Action rebuilds `version.json` within a minute.

The version is compared numerically, so `2026.12.10` is newer than
`2026.12.9`.

## Manual manifest rebuild

```bash
python3 - <<'PY'
import hashlib, json
raw = open("curriculum.json", "rb").read()
data = json.loads(raw)
manifest = {
    "schema": 1,
    "version": data["content_version"],
    "downloadUrl": "https://raw.githubusercontent.com/Sagar-9614/bmlt-premium-academy-content/main/curriculum.json",
    "sha256": hashlib.sha256(raw).hexdigest(),
    "sizeBytes": len(raw),
}
open("version.json", "w").write(json.dumps(manifest, indent=2) + "\n")
PY
```

## Security

- This repository is public and read-only for students. Only the owner can
  push, and the admin app uses a **fine-grained GitHub token** limited to this
  repository with `Contents: Read and write`.
- The GitHub token is never placed in the student APK.
- If the repository is renamed, the default URL in the app must be updated in a
  new build. Keeping this repository name stable is recommended.
