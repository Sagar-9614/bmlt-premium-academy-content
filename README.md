# BMLT Premium Academy — Releases

This repository is the **release channel** for the BMLT Premium Academy
Android app. It no longer holds curriculum files, content versions or build
workflows.

The complete curriculum — 18 subjects, 112 chapters and 170 verified videos —
is bundled inside the APK, so every install works fully offline. Content
changes now arrive only with a new app version.

## What is here

```
app-release.json    the in-app updater manifest
mcqs/               one folder per chapter, each with questions + AI prompt
README.md           this file
Releases            the signed student APK, one asset per version
```

`mcqs/index.json` lists the 112 chapter folders. Each folder contains its own
`questions.json` and a README with a copy-paste AI prompt. The app downloads a
folder once, stores it locally, and then serves it offline. See `mcqs/README.md`
for the format and upload steps.

`app-release.json` tells an installed app:

- the newest `versionCode` and `versionName`,
- the APK download URL on this repository's Releases page,
- the APK's SHA-256 and size, which the app verifies before installing,
- short release notes.

Only the student APK (`com.antigem.bmlt`) is attached to a public release.
There is no admin app.

## How students update

Open the app → Home or Settings → **App updates** → **Update**. Android shows
its own install confirmation; nothing is installed silently.

## How the owner publishes

From the Android project:

```bash
bash tools/publish_student_release.sh
```

The script builds nothing by itself unless `--build` is passed, verifies the
package name, version code, version name, signature, size and SHA-256, uploads
exactly one APK, then commits the refreshed `app-release.json` here.
