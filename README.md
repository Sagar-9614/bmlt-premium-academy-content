# BMLT Premium Academy — Content Repository

This repository is the live curriculum source for the **BMLT Premium Academy**
Android app. The app never needs a new APK when a chapter, lesson, MCQ or video
changes.

The curriculum is **not** one huge file any more. Each subject has its own
folder and each chapter is one small JSON file, so any lesson can be edited on
its own from a phone or a computer.

**Current content:** 18 subjects, 112 chapters and 170 verified videos
(content version `2026.12.14`). The reference-app coverage map is in
[`docs/REFERENCE-COVERAGE.md`](docs/REFERENCE-COVERAGE.md).

## Folder layout

```
_meta.json                                      top-level settings, disclaimers, mock exams
subjects/
  01-human-anatomy-physiology/
    subject.json                                the subject itself
    videos.json                                 verified videos for this subject
    chapters/
      01-cell-biology.json                      one complete chapter
      02-tissues.json
      ...
  02-clinical-biochemistry/
  ...
  18-clinical-laboratory-science-public-health/
curriculum.json                                 generated: the pack students download
version.json                                    generated: version, URL, SHA-256, size
app-release.json                                student APK manifest for the in-app updater
tools/curriculum.py                             split / assemble / verify
.github/workflows/auto-merge-publish.yml        validates admin publishes and merges them
.github/workflows/assemble-content.yml          rebuilds the JSON when folders are edited
```

`curriculum.json` is still the file the app downloads. It is generated from the
folders and must not be edited by hand unless you are doing an emergency repair
(see below). The split files are the source of truth.

## Editing content

### From the BMLT Admin app (recommended for quick changes)

The owner-only admin app (1.4.0) has a student-app-style interface with
**Content**, **Videos**, **Notes**, **History** and **More** screens. It can
edit any chapter or subject, replace any video link, open the full JSON of just
the selected chapter (sections, MCQs, exam questions, viva, practicals,
checklist, sources), and keep rich local notes. The notes stay on the owner's
phone and are not published.

Publishing now sends **only the JSON files that changed** to a short-lived
`publish/…` branch. The `auto-merge-publish.yml` Action validates the branch,
assembles `curriculum.json`, bumps the version, merges everything into `main`,
and rebuilds the split files. If a change adds, removes, renames or moves
chapters or subjects, the admin falls back to publishing the full
`curriculum.json` and `version.json`, so the same safety checks apply. No
computer is needed.

### Directly on GitHub (one chapter, one subject or one video)

1. Open the chapter file, for example
   `subjects/01-human-anatomy-physiology/chapters/01-cell-biology.json`.
2. Press the pencil button, change the text, and commit to `main`.
3. The `assemble-content.yml` Action rebuilds `curriculum.json` and
   `version.json` within a minute. If you forgot to raise the version, it raises
   the last number automatically (`2026.12.8` → `2026.12.9`).
4. Wait for the green Action, then reopen the student app.

The same applies to `subject.json`, `videos.json` and `_meta.json` (mock exams,
disclaimers, notes). You never need to touch `curriculum.json` for a normal
change.

### Emergency: edit curriculum.json directly

If the split files are unavailable or you need to restore a backup quickly:

1. Edit `curriculum.json` in the GitHub web editor.
2. Commit to `main`.
3. `assemble-content.yml` notices that only `curriculum.json` changed, splits it
   back into `subjects/` and rebuilds `version.json`.

Do not edit `curriculum.json` and the split files in the same commit. If both
change, the split files win and the Action assembles them.

### Version numbers

Versions are compared numerically, so `2026.12.10` is newer than `2026.12.9`.
The Action raises the last number when content changes without a newer version.
To set a version explicitly, edit `content_version` in `_meta.json` (or in
`curriculum.json` for an emergency edit).

## Restore / rollback

Open the admin app → **History**. It lists the last 30 commits that changed the
curriculum. Press **Restore** on any row:

1. The chosen `curriculum.json` is downloaded from that commit.
2. It is validated, given a new version number and published through the normal
   atomic branch + Action flow.
3. The current content is not deleted; it stays in GitHub history, so you can
   restore forward again later.

Students keep their notes, bookmarks and progress because only the content
tables are replaced. A direct Git revert works too, but the admin History button
is the easiest way from a phone.

## How the app updates

1. On launch the app downloads `version.json` (about 300 bytes).
2. If the published version is newer than the installed content, it downloads
   `curriculum.json` and verifies the SHA-256 checksum.
3. The new pack replaces only the content tables in the local Room database.
   Student progress, notes, bookmarks and exam history are never touched.
4. If the phone is offline, or GitHub is unavailable, the last good content
   stays active. A fresh install always has the bundled copy as a fallback.

## Local maintenance commands

Run these from the repository root:

```bash
# curriculum.json -> subjects/ folders (usually run by the Action)
python3 tools/curriculum.py split

# subjects/ folders -> curriculum.json + version.json
python3 tools/curriculum.py assemble

# strict check: split files must reproduce curriculum.json exactly
python3 tools/curriculum.py verify

# short counts
python3 tools/curriculum.py status
```

`assemble` is safe to run repeatedly. It only writes when something changed and
it never loses videos: `_meta.json` keeps the generated global video order.

Before building a student APK, sync the newest content into the bundled
fallback:

```bash
bash tools/sync_curriculum_asset.sh
```

The Gradle `preBuild` task does this automatically when a `content-repo` folder
exists next to the Android project.

## Student app releases

Content updates do not need a new APK. When the student app itself changes:

1. Raise `versionCode` and `versionName` in the Android project.
2. Build and test the release APK.
3. Publish it as a GitHub Release here and update `app-release.json` (the
   maintainer script `tools/publish_student_release.sh` does both).
4. On launch the app compares `versionCode`; a newer one shows an update card.
   The student taps once, the APK is downloaded inside the app, its size and
   SHA-256 are verified, and Android's installer opens.

Only the student APK (`com.antigem.bmlt`) is attached to a public release.
The owner admin APK (`com.antigem.bmlt.admin`) is never published here.

## Security

- This repository is public and read-only for students. Only the owner can
  push, and the admin app uses a **fine-grained GitHub token** limited to this
  repository with `Contents: Read and write`.
- The GitHub token is never placed in the student APK.
- The admin app never saves a Firebase session; opening it always requires the
  owner's password, and the email must be verified.
- The publish workflows only run for the owner's GitHub account.
- If the repository is renamed, the default URLs in the app must be updated in a
  new build. Keeping this repository name stable is recommended.
