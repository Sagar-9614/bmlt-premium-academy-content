#!/usr/bin/env python3
"""Split and assemble the BMLT curriculum.

The split files are the source of truth. `curriculum.json` and `version.json`
are generated artifacts that the student app downloads.

Edit these files (one place per thing):

    _meta.json                                       top-level settings, mock exams, video order
    subjects/01-human-anatomy-physiology/
        subject.json                                 the subject itself
        chapters/01-cell-biology.json                one chapter per file
        videos.json                                  all videos for that subject

Then run:

    python3 tools/curriculum.py assemble

or let the GitHub Action do it when you edit the files on github.com.

Commands:
    split      curriculum.json  -> split files
    assemble   split files      -> curriculum.json + version.json
    verify     check the split files reproduce curriculum.json exactly
    status     print a short summary

All JSON is written as UTF-8, two-space indented, with a trailing newline.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from collections import OrderedDict
from datetime import datetime, timezone
from pathlib import Path

COLLECTION_KEYS = ("subjects", "chapters", "videos")
META_ORDER_KEY = "_video_order"
DEFAULT_DOWNLOAD_URL = (
    "https://raw.githubusercontent.com/Sagar-9614/"
    "bmlt-premium-academy-content/main/curriculum.json"
)

# Top-level key order of curriculum.json. The three collections are inserted
# between the settings and the notes so that assembly reproduces the file
# byte-for-byte. Any new key added to _meta.json is appended at the end.
TOP_LEVEL_ORDER = [
    "schema_version",
    "content_version",
    "published_at",
    "default_language",
    "medical_disclaimer",
    "subjects",
    "chapters",
    "videos",
    "video_verified_on",
    "video_verification_note",
    "mock_exams",
    "mock_exam_note",
]


class CurriculumError(Exception):
    pass


# ---------------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------------

def dump_json(value) -> str:
    return json.dumps(value, indent=2, ensure_ascii=False) + "\n"


def load_json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise CurriculumError("missing file: " + str(path))
    except json.JSONDecodeError as error:
        raise CurriculumError(
            "invalid JSON in {}: line {}, column {}: {}".format(
                path, error.lineno, error.colno, error.msg
            )
        )


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def utc_stamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def utc_date() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def number(value) -> int:
    if isinstance(value, bool):
        raise CurriculumError("expected a number, found a boolean")
    try:
        result = int(value)
    except (TypeError, ValueError):
        raise CurriculumError("expected a whole number, found {!r}".format(value))
    if result < 0:
        raise CurriculumError("expected a number >= 0, found {}".format(result))
    return result


def version_parts(value) -> list[int]:
    return [int(part) for part in re.findall(r"\d+", str(value or ""))]


def compare_versions(left, right) -> int:
    left_parts = version_parts(left)
    right_parts = version_parts(right)
    if not left_parts or not right_parts:
        return (str(left) > str(right)) - (str(left) < str(right))
    size = max(len(left_parts), len(right_parts))
    for index in range(size):
        a = left_parts[index] if index < len(left_parts) else 0
        b = right_parts[index] if index < len(right_parts) else 0
        if a != b:
            return -1 if a < b else 1
    return 0


def bump_version(value) -> str:
    text = str(value or "1.0.0").strip() or "1.0.0"
    parts = text.split(".")
    for index in range(len(parts) - 1, -1, -1):
        if re.fullmatch(r"\d+", parts[index]):
            parts[index] = str(int(parts[index]) + 1)
            return ".".join(parts)
    return text + ".1"


def safe_slug(value, label: str) -> str:
    slug = str(value or "").strip().lower()
    slug = re.sub(r"[^a-z0-9._-]+", "-", slug).strip("-")
    if not slug:
        raise CurriculumError(label + " has an empty slug")
    return slug


def numbered_name(order, slug: str) -> str:
    return "{:02d}-{}".format(number(order), safe_slug(slug, "item"))


def write_if_changed(path: Path, text: str) -> bool:
    if path.exists() and path.read_text(encoding="utf-8") == text:
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(text, encoding="utf-8")
    temporary.replace(path)
    return True


def rel(path: Path, root: Path) -> str:
    try:
        return str(path.relative_to(root))
    except ValueError:
        return str(path)


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------

def validate_curriculum(curriculum) -> list[str]:
    problems: list[str] = []
    if not isinstance(curriculum, dict):
        return ["curriculum.json must contain a JSON object"]

    if not str(curriculum.get("content_version", "")).strip():
        problems.append("content_version is empty")

    collections = {}
    for key in COLLECTION_KEYS:
        value = curriculum.get(key)
        if not isinstance(value, list):
            problems.append(key + " must be a list")
            collections[key] = []
        else:
            collections[key] = value

    subjects = collections["subjects"]
    chapters = collections["chapters"]
    videos = collections["videos"]

    subject_by_id = {}
    subject_orders = set()
    subject_slugs = set()
    for index, subject in enumerate(subjects):
        where = "subjects[{}]".format(index)
        if not isinstance(subject, dict):
            problems.append(where + " must be an object")
            continue
        sid = str(subject.get("id", "")).strip()
        if not sid:
            problems.append(where + " has no id")
        elif sid in subject_by_id:
            problems.append("duplicate subject id: " + sid)
        else:
            subject_by_id[sid] = subject
        slug = str(subject.get("slug", "")).strip()
        if not slug:
            problems.append(where + " has no slug")
        elif slug in subject_slugs:
            problems.append("duplicate subject slug: " + slug)
        else:
            subject_slugs.add(slug)
        try:
            order = number(subject.get("order"))
            if order in subject_orders:
                problems.append("duplicate subject order: {}".format(order))
            subject_orders.add(order)
        except CurriculumError as error:
            problems.append("{}: {}".format(where, error))

    chapter_by_id = {}
    chapter_slugs = set()
    chapter_orders = set()
    for index, chapter in enumerate(chapters):
        where = "chapters[{}]".format(index)
        if not isinstance(chapter, dict):
            problems.append(where + " must be an object")
            continue
        cid = str(chapter.get("id", "")).strip()
        if not cid:
            problems.append(where + " has no id")
        elif cid in chapter_by_id:
            problems.append("duplicate chapter id: " + cid)
        else:
            chapter_by_id[cid] = chapter
        sid = str(chapter.get("subject_id", "")).strip()
        if sid not in subject_by_id:
            problems.append(where + " points to unknown subject_id: " + repr(sid))
        slug = str(chapter.get("slug", "")).strip()
        if not slug:
            problems.append(where + " has no slug")
        elif (sid, slug) in chapter_slugs:
            problems.append("duplicate chapter slug in {}: {}".format(sid, slug))
        else:
            chapter_slugs.add((sid, slug))
        try:
            order = number(chapter.get("order"))
            if (sid, order) in chapter_orders:
                problems.append(
                    "duplicate chapter order {} in subject {}".format(order, sid)
                )
            chapter_orders.add((sid, order))
        except CurriculumError as error:
            problems.append("{}: {}".format(where, error))

    video_ids = set()
    for index, video in enumerate(videos):
        where = "videos[{}]".format(index)
        if not isinstance(video, dict):
            problems.append(where + " must be an object")
            continue
        vid = str(video.get("id", "")).strip()
        if not vid:
            problems.append(where + " has no id")
        elif vid in video_ids:
            problems.append("duplicate video id: " + vid)
        else:
            video_ids.add(vid)

        chapter_ids = video.get("chapter_ids")
        if not isinstance(chapter_ids, list) or not chapter_ids:
            single = video.get("chapter_id")
            chapter_ids = [single] if single else []
        if not chapter_ids:
            problems.append(where + " has no chapter_ids")
            continue
        subjects_for_video = set()
        for chapter_id in chapter_ids:
            chapter = chapter_by_id.get(str(chapter_id))
            if chapter is None:
                problems.append(
                    "{} references unknown chapter: {}".format(where, chapter_id)
                )
            else:
                subjects_for_video.add(str(chapter.get("subject_id", "")))
        if len(subjects_for_video) > 1:
            problems.append(
                "{} spans more than one subject: {}".format(
                    where, ", ".join(sorted(subjects_for_video))
                )
            )
        single = video.get("chapter_id")
        if single and str(single) not in {str(item) for item in chapter_ids}:
            problems.append(where + " chapter_id is not in chapter_ids")

    return problems


def require_valid(curriculum) -> None:
    problems = validate_curriculum(curriculum)
    if problems:
        raise CurriculumError(
            "curriculum validation failed:\n  - " + "\n  - ".join(problems)
        )


def video_subject_ids(video, chapters_by_id) -> set[str]:
    chapter_ids = video.get("chapter_ids")
    if not isinstance(chapter_ids, list) or not chapter_ids:
        single = video.get("chapter_id")
        chapter_ids = [single] if single else []
    found = set()
    for chapter_id in chapter_ids:
        chapter = chapters_by_id.get(str(chapter_id))
        if chapter:
            found.add(str(chapter.get("subject_id", "")))
    return found


def video_subject_id(video, chapters_by_id) -> str:
    found = video_subject_ids(video, chapters_by_id)
    if len(found) != 1:
        raise CurriculumError(
            "video {!r} must belong to exactly one subject, found {!r}".format(
                video.get("id"), sorted(found)
            )
        )
    return found.pop()


# ---------------------------------------------------------------------------
# Split files
# ---------------------------------------------------------------------------

def build_split(curriculum) -> dict[Path, str]:
    require_valid(curriculum)
    subject_by_id = {subject["id"]: subject for subject in curriculum["subjects"]}
    chapters_by_id = {chapter["id"]: chapter for chapter in curriculum["chapters"]}

    chapters_by_subject: dict[str, list] = {sid: [] for sid in subject_by_id}
    for chapter in curriculum["chapters"]:
        chapters_by_subject[chapter["subject_id"]].append(chapter)

    videos_by_subject: dict[str, list] = {sid: [] for sid in subject_by_id}
    for video in curriculum["videos"]:
        videos_by_subject[video_subject_id(video, chapters_by_id)].append(video)

    files: "OrderedDict[Path, str]" = OrderedDict()
    for subject in sorted(
        curriculum["subjects"], key=lambda item: (number(item["order"]), item["slug"])
    ):
        folder = Path("subjects") / numbered_name(subject["order"], subject["slug"])
        files[folder / "subject.json"] = dump_json(subject)
        for chapter in sorted(
            chapters_by_subject[subject["id"]],
            key=lambda item: (number(item["order"]), item["slug"]),
        ):
            name = numbered_name(chapter["order"], chapter["slug"]) + ".json"
            files[folder / "chapters" / name] = dump_json(chapter)
        files[folder / "videos.json"] = dump_json(videos_by_subject[subject["id"]])

    meta = OrderedDict()
    for key, value in curriculum.items():
        if key not in COLLECTION_KEYS:
            meta[key] = value
    meta[META_ORDER_KEY] = [video["id"] for video in curriculum["videos"]]
    files[Path("_meta.json")] = dump_json(meta)
    return files


def prune_split(root: Path, expected: set[Path]) -> list[Path]:
    removed: list[Path] = []
    subjects_dir = root / "subjects"
    if not subjects_dir.exists():
        return removed
    for path in sorted(subjects_dir.rglob("*.json"), reverse=True):
        relative = path.relative_to(root)
        if relative not in expected:
            path.unlink()
            removed.append(relative)
    for path in sorted(subjects_dir.rglob("*"), reverse=True):
        if path.is_dir():
            try:
                path.rmdir()
            except OSError:
                pass
    return removed


def check_split_files(root: Path, expected: dict[Path, str]) -> list[str]:
    problems = []
    for relative, text in expected.items():
        path = root / relative
        if not path.exists():
            problems.append("missing: " + str(relative))
        elif path.read_text(encoding="utf-8") != text:
            problems.append("out of date: " + str(relative))
    subjects_dir = root / "subjects"
    if subjects_dir.exists():
        for path in sorted(subjects_dir.rglob("*.json")):
            relative = path.relative_to(root)
            if relative not in expected:
                problems.append("unexpected file: " + str(relative))
    return problems


# ---------------------------------------------------------------------------
# Assembly
# ---------------------------------------------------------------------------

def load_split(root: Path):
    meta_path = root / "_meta.json"
    meta = load_json(meta_path)
    if not isinstance(meta, dict):
        raise CurriculumError("_meta.json must contain a JSON object")
    if META_ORDER_KEY in meta and not isinstance(meta[META_ORDER_KEY], list):
        raise CurriculumError("_meta.json {} must be a list".format(META_ORDER_KEY))

    subjects_dir = root / "subjects"
    if not subjects_dir.is_dir():
        raise CurriculumError("missing folder: " + str(subjects_dir))

    folder_notes = []
    entries = []
    for folder in subjects_dir.iterdir():
        if not folder.is_dir():
            continue
        subject_path = folder / "subject.json"
        if not subject_path.exists():
            continue
        subject = load_json(subject_path)
        if not isinstance(subject, dict):
            raise CurriculumError(str(subject_path) + " must contain an object")
        chapter_folder = folder / "chapters"
        chapter_files = (
            sorted(chapter_folder.glob("*.json")) if chapter_folder.is_dir() else []
        )
        chapters = []
        for chapter_path in chapter_files:
            chapter = load_json(chapter_path)
            if not isinstance(chapter, dict):
                raise CurriculumError(str(chapter_path) + " must contain an object")
            chapters.append((chapter_path, chapter))
        entries.append(
            {
                "folder": folder,
                "subject": subject,
                "chapters": chapters,
            }
        )
    entries.sort(
        key=lambda entry: (
            number(entry["subject"].get("order")),
            entry["folder"].name,
        )
    )

    subjects = []
    chapters = []
    videos = []
    positions: dict[str, tuple[str, int]] = {}
    chapter_by_id = {}
    seen_subject_orders = set()
    seen_subject_slugs = set()

    for entry in entries:
        folder = entry["folder"]
        subject = entry["subject"]
        sid = str(subject.get("id", "")).strip()
        if not sid:
            raise CurriculumError(str(folder / "subject.json") + " has no id")
        if sid in positions:
            raise CurriculumError("duplicate subject id: " + sid)
        slug = str(subject.get("slug", "")).strip()
        if not slug:
            raise CurriculumError(str(folder / "subject.json") + " has no slug")
        if slug in seen_subject_slugs:
            raise CurriculumError("duplicate subject slug: " + slug)
        seen_subject_slugs.add(slug)
        order = number(subject.get("order"))
        if order in seen_subject_orders:
            raise CurriculumError("duplicate subject order: {}".format(order))
        seen_subject_orders.add(order)
        expected_folder = numbered_name(order, slug)
        if folder.name != expected_folder:
            folder_notes.append(
                "note: folder {} is named {} but the subject order/slug suggests {}".format(
                    rel(folder, root), folder.name, expected_folder
                )
            )
        positions[sid] = ("subject", len(subjects))
        subjects.append(subject)

        chapter_orders = set()
        chapter_slugs = set()
        ordered_chapters = []
        for chapter_path, chapter in entry["chapters"]:
            cid = str(chapter.get("id", "")).strip()
            if not cid:
                raise CurriculumError(str(chapter_path) + " has no id")
            if cid in chapter_by_id:
                raise CurriculumError("duplicate chapter id: " + cid)
            if str(chapter.get("subject_id", "")).strip() != sid:
                raise CurriculumError(
                    "{} has subject_id {!r}, expected {!r}".format(
                        rel(chapter_path, root), chapter.get("subject_id"), sid
                    )
                )
            chapter_slug = str(chapter.get("slug", "")).strip()
            if not chapter_slug:
                raise CurriculumError(str(chapter_path) + " has no slug")
            if chapter_slug in chapter_slugs:
                raise CurriculumError(
                    "duplicate chapter slug in {}: {}".format(sid, chapter_slug)
                )
            chapter_slugs.add(chapter_slug)
            chapter_order = number(chapter.get("order"))
            if chapter_order in chapter_orders:
                raise CurriculumError(
                    "duplicate chapter order {} in {}".format(chapter_order, sid)
                )
            chapter_orders.add(chapter_order)
            chapter_by_id[cid] = chapter
            ordered_chapters.append(chapter)

        for chapter in sorted(
            ordered_chapters,
            key=lambda item: (number(item["order"]), str(item.get("slug", ""))),
        ):
            positions[str(chapter["id"])] = ("chapter", len(chapters))
            chapters.append(chapter)

        videos_path = folder / "videos.json"
        subject_videos = []
        if videos_path.exists():
            subject_videos = load_json(videos_path)
            if not isinstance(subject_videos, list):
                raise CurriculumError(str(videos_path) + " must contain a list")
        for video in subject_videos:
            if not isinstance(video, dict):
                raise CurriculumError(str(videos_path) + " must contain objects")
            found = video_subject_ids(video, chapter_by_id)
            if found != {sid}:
                raise CurriculumError(
                    "video {!r} in {} belongs to {!r}, expected {!r}".format(
                        video.get("id"), rel(videos_path, root), sorted(found), sid
                    )
                )
            vid = str(video.get("id", "")).strip()
            if not vid:
                raise CurriculumError(str(videos_path) + " contains a video with no id")
            if vid in positions:
                raise CurriculumError("duplicate video id: " + vid)
            positions[vid] = ("video", len(videos))
            videos.append(video)

    declared_order = meta.get(META_ORDER_KEY)
    if isinstance(declared_order, list):
        by_id = {video["id"]: video for video in videos}
        ordered = []
        seen = set()
        for vid in declared_order:
            vid = str(vid)
            if vid in by_id and vid not in seen:
                ordered.append(by_id[vid])
                seen.add(vid)
        for video in videos:
            if video["id"] not in seen:
                ordered.append(video)
                seen.add(video["id"])
        videos = ordered

    curriculum = OrderedDict()
    for key in TOP_LEVEL_ORDER:
        if key == "subjects":
            curriculum[key] = subjects
        elif key == "chapters":
            curriculum[key] = chapters
        elif key == "videos":
            curriculum[key] = videos
        elif key in meta:
            curriculum[key] = meta[key]
    for key, value in meta.items():
        if key not in curriculum and key not in COLLECTION_KEYS and key != META_ORDER_KEY:
            curriculum[key] = value

    return meta, curriculum, videos, folder_notes


def validate_assembled(curriculum) -> None:
    problems = validate_curriculum(curriculum)
    if problems:
        raise CurriculumError(
            "assembled curriculum is invalid:\n  - " + "\n  - ".join(problems)
        )


# ---------------------------------------------------------------------------
# Commands
# ---------------------------------------------------------------------------

def manifest_text(curriculum_text: str, version, existing, published_at: str) -> str:
    manifest = OrderedDict()
    manifest["schema"] = 1
    manifest["version"] = str(version)
    manifest["downloadUrl"] = (
        (existing or {}).get("downloadUrl") or DEFAULT_DOWNLOAD_URL
    )
    manifest["sha256"] = sha256_text(curriculum_text)
    manifest["sizeBytes"] = len(curriculum_text.encode("utf-8"))
    manifest["publishedAt"] = published_at
    return dump_json(manifest)


def command_split(root: Path, check_only: bool) -> int:
    artifact = root / "curriculum.json"
    curriculum = load_json(artifact)
    raw_text = artifact.read_text(encoding="utf-8")

    meta_path = root / "_meta.json"
    split_exists = meta_path.exists() and any(
        (root / "subjects").glob("*/subject.json")
    )
    existing_meta = load_json(meta_path) if meta_path.exists() else {}
    if not isinstance(existing_meta, dict):
        existing_meta = {}
    expected = build_split(curriculum)
    differences = check_split_files(root, expected) if split_exists else []

    bumped = False
    if differences and not check_only:
        old_version = existing_meta.get("content_version") or curriculum.get(
            "content_version"
        )
        new_version = curriculum.get("content_version")
        if compare_versions(new_version, old_version) <= 0:
            curriculum["content_version"] = bump_version(old_version)
            curriculum["published_at"] = utc_date()
            bumped = True
            print(
                "content changed without a newer version; using {}".format(
                    curriculum["content_version"]
                )
            )
            expected = build_split(curriculum)

    text = dump_json(curriculum)

    if check_only:
        problems = check_split_files(root, expected) if split_exists else []
        if text != raw_text:
            problems.append("curriculum.json is not canonical / up to date")
        if problems:
            print("Split check failed:", file=sys.stderr)
            for problem in problems[:40]:
                print("  - " + problem, file=sys.stderr)
            return 1
        print("Split files match curriculum.json.")
        return 0

    for relative, content in expected.items():
        write_if_changed(root / relative, content)
    removed = prune_split(root, set(expected))
    wrote_artifact = write_if_changed(artifact, text)

    manifest_path = root / "version.json"
    existing_manifest = load_json(manifest_path) if manifest_path.exists() else {}
    if not isinstance(existing_manifest, dict):
        existing_manifest = {}
    sha = sha256_text(text)
    if bumped:
        published_at = utc_stamp()
    elif existing_manifest.get("sha256") != sha:
        published_at = utc_stamp()
    else:
        published_at = existing_manifest.get("publishedAt") or utc_stamp()
    wrote_manifest = write_if_changed(
        manifest_path,
        manifest_text(text, curriculum["content_version"], existing_manifest, published_at),
    )

    print(
        "Split {} subjects, {} chapters, {} videos into {} files.".format(
            len(curriculum.get("subjects", [])),
            len(curriculum.get("chapters", [])),
            len(curriculum.get("videos", [])),
            len(expected),
        )
    )
    if bumped:
        print("Version: {}".format(curriculum["content_version"]))
    if removed:
        print("Removed {} stale JSON file(s).".format(len(removed)))
    if wrote_artifact or wrote_manifest:
        print("Updated: curriculum.json, version.json" if wrote_artifact else "Updated: version.json")
    return 0


def command_assemble(root: Path, check_only: bool) -> int:
    meta, curriculum, videos, folder_notes = load_split(root)
    validate_assembled(curriculum)

    artifact = root / "curriculum.json"
    old_text = artifact.read_text(encoding="utf-8") if artifact.exists() else ""
    old_curriculum = json.loads(old_text) if old_text else {}

    changed = dump_json(curriculum) != old_text
    version_bumped = False
    if changed and old_curriculum:
        old_version = old_curriculum.get("content_version")
        new_version = curriculum.get("content_version")
        if compare_versions(new_version, old_version) <= 0:
            next_version = bump_version(old_version)
            curriculum["content_version"] = next_version
            meta["content_version"] = next_version
            if "published_at" in curriculum:
                curriculum["published_at"] = utc_date()
            if "published_at" in meta:
                meta["published_at"] = utc_date()
            version_bumped = True
            print(
                "split content changed without a newer version; using {}".format(
                    next_version
                )
            )

    meta[META_ORDER_KEY] = [video["id"] for video in videos]
    meta_text = dump_json(meta)
    text = dump_json(curriculum)

    if check_only:
        problems = []
        if not old_text:
            problems.append("curriculum.json is missing")
        elif text != old_text:
            problems.append("curriculum.json does not match the split files")
        meta_path = root / "_meta.json"
        if meta_path.read_text(encoding="utf-8") != meta_text:
            problems.append(META_ORDER_KEY + " in _meta.json is out of date")
        manifest_path = root / "version.json"
        if manifest_path.exists():
            manifest = load_json(manifest_path)
            if manifest.get("version") != curriculum.get("content_version"):
                problems.append("version.json version is out of date")
            if manifest.get("sha256") != sha256_text(text):
                problems.append("version.json sha256 is out of date")
            if int(manifest.get("sizeBytes", -1)) != len(text.encode("utf-8")):
                problems.append("version.json sizeBytes is out of date")
        else:
            problems.append("version.json is missing")
        if problems:
            print("Assembly check failed:", file=sys.stderr)
            for problem in problems:
                print("  - " + problem, file=sys.stderr)
            return 1
        print("Split files assemble to curriculum.json exactly.")
        return 0

    wrote_meta = write_if_changed(root / "_meta.json", meta_text)
    wrote_artifact = write_if_changed(artifact, text)
    manifest_path = root / "version.json"
    existing_manifest = load_json(manifest_path) if manifest_path.exists() else {}
    if not isinstance(existing_manifest, dict):
        existing_manifest = {}
    content_changed = wrote_artifact or version_bumped
    published_at = (
        utc_stamp()
        if content_changed or existing_manifest.get("sha256") != sha256_text(text)
        else existing_manifest.get("publishedAt") or utc_stamp()
    )
    manifest = manifest_text(text, curriculum["content_version"], existing_manifest, published_at)
    wrote_manifest = write_if_changed(manifest_path, manifest)

    for note in folder_notes:
        print(note)

    print(
        "Assembled {} subjects, {} chapters, {} videos.".format(
            len(curriculum.get("subjects", [])),
            len(curriculum.get("chapters", [])),
            len(curriculum.get("videos", [])),
        )
    )
    if wrote_meta or wrote_artifact or wrote_manifest:
        changed_parts = []
        if wrote_meta:
            changed_parts.append("_meta.json")
        if wrote_artifact:
            changed_parts.append("curriculum.json")
        if wrote_manifest:
            changed_parts.append("version.json")
        print("Updated: " + ", ".join(changed_parts))
        print("Version: {}".format(curriculum["content_version"]))
    else:
        print("Nothing changed.")
    return 0


def command_verify(root: Path) -> int:
    problems = []
    try:
        meta, curriculum, videos, folder_notes = load_split(root)
        validate_assembled(curriculum)
        expected_files = build_split(curriculum)
    except CurriculumError as error:
        print("Verification failed: {}".format(error), file=sys.stderr)
        return 1

    expected = dump_json(curriculum)
    artifact = root / "curriculum.json"
    if not artifact.exists():
        problems.append("curriculum.json is missing")
    else:
        actual = artifact.read_text(encoding="utf-8")
        if actual != expected:
            problems.append("curriculum.json does not match the split files")
            try:
                actual_json = json.loads(actual)
            except json.JSONDecodeError:
                actual_json = None
            if actual_json is not None:
                for key in ("subjects", "chapters", "videos"):
                    if len(actual_json.get(key, [])) != len(curriculum.get(key, [])):
                        problems.append(
                            "{} count differs: artifact {} vs split {}".format(
                                key,
                                len(actual_json.get(key, [])),
                                len(curriculum.get(key, [])),
                            )
                        )

    manifest_path = root / "version.json"
    if not manifest_path.exists():
        problems.append("version.json is missing")
    else:
        manifest = load_json(manifest_path)
        if str(manifest.get("version", "")) != str(curriculum.get("content_version", "")):
            problems.append(
                "version.json version {} does not match {}".format(
                    manifest.get("version"), curriculum.get("content_version")
                )
            )
        if manifest.get("sha256") != sha256_text(expected):
            problems.append("version.json sha256 does not match curriculum.json")
        if int(manifest.get("sizeBytes", -1)) != len(expected.encode("utf-8")):
            problems.append("version.json sizeBytes does not match curriculum.json")

    problems.extend(check_split_files(root, expected_files))

    if problems:
        print("Verification failed:", file=sys.stderr)
        for problem in problems:
            print("  - " + problem, file=sys.stderr)
        return 1

    for note in folder_notes:
        print(note)
    print(
        "OK: {} subjects, {} chapters, {} videos; version {}; sha256 {}.".format(
            len(curriculum["subjects"]),
            len(curriculum["chapters"]),
            len(curriculum["videos"]),
            curriculum.get("content_version"),
            sha256_text(expected)[:12],
        )
    )
    return 0


def command_status(root: Path) -> int:
    meta = load_json(root / "_meta.json")
    subjects = 0
    chapters = 0
    videos = 0
    subjects_dir = root / "subjects"
    for folder in sorted(subjects_dir.iterdir()) if subjects_dir.is_dir() else []:
        if not folder.is_dir():
            continue
        subject_path = folder / "subject.json"
        if not subject_path.exists():
            continue
        subjects += 1
        chapter_folder = folder / "chapters"
        if chapter_folder.is_dir():
            chapters += len(list(chapter_folder.glob("*.json")))
        videos_path = folder / "videos.json"
        if videos_path.exists():
            value = load_json(videos_path)
            if isinstance(value, list):
                videos += len(value)
    print("version:  {}".format(meta.get("content_version", "?")))
    print("subjects: {}".format(subjects))
    print("chapters: {}".format(chapters))
    print("videos:   {}".format(videos))
    print("files:    {}".format(len(list((root / "subjects").rglob("*.json"))) + 1))
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "command", choices=("split", "assemble", "verify", "status")
    )
    parser.add_argument(
        "--root",
        default=str(Path(__file__).resolve().parents[1]),
        help="repository root (default: the folder above tools/)",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="for split/assemble: report differences without writing",
    )
    args = parser.parse_args(argv)
    root = Path(args.root).resolve()
    try:
        if args.command == "split":
            return command_split(root, args.check)
        if args.command == "assemble":
            return command_assemble(root, args.check)
        if args.command == "verify":
            return command_verify(root)
        return command_status(root)
    except CurriculumError as error:
        print("ERROR: {}".format(error), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
