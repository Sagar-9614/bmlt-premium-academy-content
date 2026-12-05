# BMLT Premium Academy — Releases

This repository is **release-only**. It exists for one purpose: to publish
student APK updates and the small manifest the installed app reads.

The curriculum is no longer stored here. Every APK contains the complete,
verified content: 18 subjects, 112 chapters and 170 videos, fully offline.

## Files

| File | Purpose |
|---|---|
| `app-release.json` | The update manifest read by the installed student app |
| GitHub Releases | The student APK for each version |

Everything else — `curriculum.json`, `subjects/`, `version.json`, workflows and
tools — has been removed. There are no remote content updates.

## Update manifest

```json
{
  "schema": 1,
  "versionCode": 13,
  "versionName": "2.5.0",
  "apkUrl": "https://github.com/.../releases/download/v2.5.0/bmlt-premium-academy-2.5.0.apk",
  "sha256": "…",
  "sizeBytes": 22308673,
  "publishedAt": "2026-12-05T10:24:08Z",
  "notes": "What changed in this version"
}
```

The app compares `versionCode` with the installed build. If the manifest is
newer, it downloads the APK, verifies the SHA-256 and size, then opens Android's
installer. There is no silent install.

## Publishing a new version

1. Build the student APK with a higher `versionCode`.
2. Create a GitHub Release tagged `v<versionName>`.
3. Attach **only** the student APK to that release.
4. Update `app-release.json` with the new version, URL, SHA-256 and size.
5. Commit and push `main`.

The owner's admin APK is never attached to a public release. It is built and
installed separately on the owner's phone.

## Privacy

The installed app writes one small presence document per account
(`users/{uid}`) so the owner can count signups and active students. It contains
email, display name, timestamps, sign-in count, app version and platform.
No lesson progress, notes, bookmarks or exam data is uploaded.
