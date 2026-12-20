#!/usr/bin/env python3
"""
Safely migrate Monster Hunter Field Guide artwork to local files.

Run from the repository root:
  python scripts/migrate_artwork.py              # dry run; downloads nothing
  python scripts/migrate_artwork.py --apply      # download, back up data, update JS databases

Only valid PNG, WebP, or JPEG files are saved. The script does not bypass
access controls. If a host returns 403/429 or blocks automated downloads,
that candidate is skipped and reported.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import urlparse, unquote

ROOT = Path(__file__).resolve().parents[1]
DATASETS = [
    ("monster-data.js", "MONSTER_DATA", "large"),
    ("small-monster-data.js", "SMALL_MONSTER_DATA", "small"),
]
USER_AGENT = "MonsterHunterFieldGuideArtworkMigrator/1.0 (personal project; contact repository owner)"
MAX_BYTES = 15 * 1024 * 1024
TIMEOUT = 18
PAUSE_SECONDS = 0.2
MAX_CANDIDATES_PER_MONSTER = 12

MAGIC = [
    (b"\x89PNG\r\n\x1a\n", ".png"),
    (b"RIFF", ".webp"),  # additionally verify WEBP marker below
    (b"\xff\xd8\xff", ".jpg"),
    (b"GIF87a", ".gif"),
    (b"GIF89a", ".gif"),
]


def extract_records(path: Path, variable: str):
    source = path.read_text(encoding="utf-8")
    pattern = re.compile(
        rf"(?P<prefix>(?:window\.)?{re.escape(variable)}\s*=\s*)"
        rf"(?P<json>\[[\s\S]*?\])(?P<suffix>\s*;?\s*)$"
    )
    match = pattern.search(source)
    if not match:
        raise ValueError(f"Could not locate {variable} JSON array in {path}")
    records = json.loads(match.group("json"))
    if not isinstance(records, list):
        raise ValueError(f"{variable} is not a JSON array")
    return source, match, records


def image_extension(data: bytes) -> str | None:
    for signature, extension in MAGIC:
        if data.startswith(signature):
            if extension == ".webp" and data[8:12] != b"WEBP":
                continue
            return extension
    return None


def safe_slug(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return slug or "monster"


def candidates_for(record: dict) -> list[str]:
    urls = []
    for url in (record.get("art_urls") or []):
        if isinstance(url, str) and url.startswith(("https://", "http://")):
            urls.append(url)
    url = record.get("art_url")
    if isinstance(url, str) and url.startswith(("https://", "http://")):
        urls.append(url)
    # Preserve order while removing duplicates.
    return list(dict.fromkeys(urls))[:MAX_CANDIDATES_PER_MONSTER]


def fetch_image(url: str) -> tuple[bytes, str]:
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "image/avif,image/webp,image/png,image/jpeg,*/*;q=0.5",
        },
    )
    with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
        status = getattr(response, "status", 200)
        if status != 200:
            raise RuntimeError(f"HTTP {status}")
        data = response.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise RuntimeError(f"image exceeds {MAX_BYTES // (1024 * 1024)} MB limit")
    ext = image_extension(data)
    if not ext:
        raise RuntimeError("response is not a supported image (PNG/WebP/JPEG/GIF)")
    return data, ext


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--apply",
        action="store_true",
        help="actually download images and update the database files",
    )
    args = parser.parse_args()

    mode = "APPLY" if args.apply else "DRY RUN"
    print(f"Mode: {mode}")
    print(f"Repository: {ROOT}")
    if not args.apply:
        print("Dry run only: no images or database files will be changed.")
        print("Run again with --apply after reviewing the plan.\n")

    reports = []
    total_ok = total_fail = total_existing = 0
    planned_updates = []

    for filename, variable, group in DATASETS:
        data_path = ROOT / filename
        if not data_path.exists():
            print(f"[SKIP] Missing {filename}")
            continue

        source, match, records = extract_records(data_path, variable)
        changed = False
        saved = failed = existing = 0
        output_dir = ROOT / "assets" / "monsters" / group

        for record in records:
            name = record.get("name")
            if not name:
                continue

            # Reuse an existing local file if the record already points to one.
            local_values = []
            for value in [record.get("art_url"), *(record.get("art_urls") or [])]:
                if isinstance(value, str) and value.startswith("assets/monsters/"):
                    local_values.append(value)

            existing_local = next(
                (ROOT / value for value in local_values if (ROOT / value).is_file()),
                None,
            )
            if existing_local:
                local_rel = existing_local.relative_to(ROOT).as_posix()
                existing += 1
                if args.apply:
                    old_urls = candidates_for(record)
                    record["art_url"] = local_rel
                    record["art_urls"] = list(dict.fromkeys([local_rel, *old_urls]))
                    changed = True
                continue

            urls = candidates_for(record)
            if not urls:
                failed += 1
                print(f"[NO URL] {group}: {name}")
                continue

            if not args.apply:
                print(f"[PLAN] {group}: {name} — {len(urls)} candidate URL(s)")
                continue

            image_data = None
            extension = None
            errors = []
            for url in urls:
                try:
                    image_data, extension = fetch_image(url)
                    break
                except Exception as exc:
                    errors.append(f"{type(exc).__name__}: {exc}")
                    time.sleep(PAUSE_SECONDS)

            if image_data is None:
                failed += 1
                print(f"[FAILED] {group}: {name} — {'; '.join(errors[-3:])}")
                continue

            output_dir.mkdir(parents=True, exist_ok=True)
            target = output_dir / f"{safe_slug(name)}{extension}"
            if target.exists():
                # Never overwrite an existing asset automatically.
                stem = target.stem
                counter = 2
                while target.exists():
                    target = output_dir / f"{stem}-{counter}{extension}"
                    counter += 1

            target.write_bytes(image_data)
            local_rel = target.relative_to(ROOT).as_posix()
            old_urls = candidates_for(record)
            record["art_url"] = local_rel
            record["art_urls"] = list(dict.fromkeys([local_rel, *old_urls]))
            changed = True
            saved += 1
            print(f"[SAVED] {name} -> {local_rel} ({len(image_data) / 1024:.1f} KB)")
            time.sleep(PAUSE_SECONDS)

        if args.apply and changed:
            backup_dir = ROOT / "backups" / "artwork-migration"
            backup_dir.mkdir(parents=True, exist_ok=True)
            backup = backup_dir / f"{filename}.before-migration.bak"
            if not backup.exists():
                shutil.copy2(data_path, backup)

            new_json = json.dumps(records, ensure_ascii=False, separators=(",", ":"))
            new_source = (
                source[:match.start("json")]
                + new_json
                + source[match.end("json"):]
            )
            data_path.write_text(new_source, encoding="utf-8")
            print(f"[UPDATED] {filename}; backup: {backup.relative_to(ROOT)}")

        reports.append((group, len(records), saved, failed, existing))
        total_ok += saved
        total_fail += failed
        total_existing += existing

    print("\nSummary")
    print("Group    Records  Downloaded  Failed  Already local")
    for row in reports:
        print(f"{row[0]:<8} {row[1]:>7} {row[2]:>11} {row[3]:>7} {row[4]:>14}")
    print(f"TOTAL downloaded={total_ok}, failed={total_fail}, already-local={total_existing}")

    if not args.apply:
        print("\nNo changes made. To perform the migration, run:")
        print("  python scripts/migrate_artwork.py --apply")
    elif total_fail:
        print("\nSome artwork could not be downloaded. Check the FAILED lines.")
        print("The original external URLs were retained as fallback candidates.")
    else:
        print("\nMigration finished. Test locally before committing or pushing.")


if __name__ == "__main__":
    main()
