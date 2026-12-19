# MLT Hub — Releases

This repository is the **release channel** for the **MLT Hub** Android app
(formerly BMLT Premium Academy; package `com.antigem.bmlt`). It holds release
metadata and optional chapter MCQ packs only — **no app source code** is
published here.

The complete curriculum — 18 subjects, 112 chapters and 170 verified videos —
is bundled inside the APK, so every install works fully offline. Content
changes arrive with a new app version.

## What is here

```
app-release.json    the in-app updater manifest (currently MLT Hub 2.15.0)
mcqs/               optional chapter folders, each with questions + AI prompt
README.md           this file
Releases            the signed student APK (currently mlt-hub-2.15.0.apk)
```

`mcqs/index.json` lists the chapter folders. Each folder contains its own
`questions.json` and a README with a copy-paste AI prompt. The app downloads a
folder once, stores it locally, and then serves it offline. See `mcqs/README.md`
for the format and upload steps.

`app-release.json` tells an installed app:

- the newest `versionCode` and `versionName`,
- the APK download URL on this repository's Releases page,
- the APK's SHA-256 and size, which the app verifies before installing,
- release notes.

Only the student APK (`com.antigem.bmlt`) is attached to a public release.
There is no admin app and no source archive.

## How students update

Open the app → Home or Settings → **App updates** → **Update**. Android shows
its own install confirmation; nothing is installed silently. The package id and
signing key are unchanged from earlier releases, so MLT Hub 2.15.0 installs
over older builds and keeps existing app data.

Students on a build without the in-app updater should install
`mlt-hub-2.15.0.apk` manually once.

## Release history

The previous BMLT Premium Academy commits, tags and releases were removed on
2026-12-19. The release channel now starts fresh from MLT Hub 2.15.0
(versionCode 25).

## How the owner publishes

From the Android project:

```bash
bash tools/publish_student_release.sh
```

The script builds nothing by itself unless `--build` is passed, verifies the
package name, version code, version name, signature, size and SHA-256, uploads
exactly one APK, then commits the refreshed `app-release.json` here.
