#!/usr/bin/env python3
"""
Monster Hunter Field Guide — Endemic Life image importer

Put downloaded files in:
  assets/monsters/endemic/icon/inbox/
  assets/monsters/endemic/artwork/inbox/

Run from the repository root:
  python import_endemic_images.py

The filename must identify the endemic life, e.g.:
  amstrigian.webp
  arrowhead-gekko.png
  great-whetfish.jpg

The script moves matched images out of inbox, updates endemic-life-data.js,
and creates a timestamped backup before changing the data file.

Use --dry-run to preview without changing anything.
Use --copy to keep the original files in inbox.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from datetime import datetime
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent


def find_project_root() -> Path:
    """
    Find the website project even when this script is run from a parent folder
    such as C:\\Projects. Prefer the script's own folder, then search below it.
    """
    candidates = [SCRIPT_DIR]
    candidates.extend(path.parent for path in SCRIPT_DIR.glob("**/endemic-life-data.js"))
    for folder in candidates:
        if (folder / "endemic-life-data.js").is_file():
            return folder
    return SCRIPT_DIR


ROOT = find_project_root()
DATA_FILE = ROOT / "endemic-life-data.js"

IMAGE_EXTENSIONS = {".webp", ".png", ".jpg", ".jpeg", ".avif", ".gif"}
KINDS = {
    "icon": {
        "inbox": ROOT / "assets/monsters/endemic/icon/inbox",
        "output": ROOT / "assets/monsters/endemic/icon",
        "field": "icon_url",
    },
    "artwork": {
        "inbox": ROOT / "assets/monsters/endemic/artwork/inbox",
        "output": ROOT / "assets/monsters/endemic/artwork",
        "field": "artwork_url",
    },
}


def slug(value: str) -> str:
    """Normalize names and filenames for matching."""
    value = value.casefold().replace("&", " and ")
    return re.sub(r"[^a-z0-9]+", "", value)


def canonical_filename(name: str, extension: str) -> str:
    """Create a clean lowercase filename from the endemic life name."""
    stem = re.sub(r"[^a-z0-9]+", "-", name.casefold()).strip("-")
    return stem + extension.lower()


def match_record(filename: str, records: list[dict]):
    """
    Match a downloaded wiki-style filename to an endemic life name.
    Game prefixes and render suffixes are ignored by finding the longest
    normalized endemic name contained in the normalized filename.
    """
    candidate = slug(Path(filename).stem)
    matches = [
        item for item in records
        if slug(item.get("name", "")) and slug(item["name"]) in candidate
    ]
    if not matches:
        return None
    # Longest name wins, preventing e.g. a base name matching a longer variant.
    matches.sort(key=lambda item: len(slug(item["name"])), reverse=True)
    if len(matches) > 1 and len(slug(matches[0]["name"])) == len(slug(matches[1]["name"])):
        return None
    return matches[0]


def load_records():
    text = DATA_FILE.read_text(encoding="utf-8")
    match = re.search(
        r"^\s*window\.ENDEMIC_LIFE_DATA\s*=\s*(\[.*\])\s*;?\s*$",
        text,
        flags=re.DOTALL,
    )
    if not match:
        raise ValueError(
            f"Could not find a JSON array assigned to window.ENDEMIC_LIFE_DATA in {DATA_FILE}"
        )
    records = json.loads(match.group(1))
    if not isinstance(records, list):
        raise ValueError("Endemic life data is not a JSON list.")
    return text, records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true", help="Preview changes only.")
    parser.add_argument(
        "--copy",
        action="store_true",
        help="Copy images instead of moving them out of inbox.",
    )
    args = parser.parse_args()

    if not DATA_FILE.is_file():
        print("ERROR: Cannot find endemic-life-data.js.")
        print(f"Script location: {SCRIPT_DIR}")
        print("I searched this folder and all subfolders for endemic-life-data.js.")
        print("Make sure the script is inside your website project, or put it in the parent folder containing the project.")
        sys.exit(1)

    print(f"Project folder: {ROOT}")

    original_text, records = load_records()
    by_name = {slug(item.get("name", "")): item for item in records}
    changes = []
    unmatched = []
    conflicts = []

    for kind, config in KINDS.items():
        inbox = config["inbox"]
        output = config["output"]
        if not inbox.exists():
            if args.dry_run:
                print(f"[INFO] Inbox will be created: {inbox.relative_to(ROOT)}")
            else:
                inbox.mkdir(parents=True, exist_ok=True)
            continue

        for source in sorted(inbox.iterdir()):
            if not source.is_file() or source.suffix.lower() not in IMAGE_EXTENSIONS:
                continue

            item = match_record(source.name, records)
            if item is None:
                unmatched.append(f"{kind}: {source.name} (no matching endemic name)")
                continue

            # Rename to the endemic life's clean lowercase name.
            filename = canonical_filename(item["name"], source.suffix)
            destination = output / filename
            relative_url = destination.relative_to(ROOT).as_posix()

            if destination.exists() and destination.resolve() != source.resolve():
                conflicts.append(
                    f"{source.name} -> {relative_url} already exists; skipped to avoid overwrite"
                )
                continue

            changes.append((kind, source, destination, item, config["field"], relative_url))

    if args.dry_run:
        print("DRY RUN — no files or data will be changed.\n")
    if not changes:
        print("No matching images found.")
    else:
        for kind, source, destination, item, field, relative_url in changes:
            print(f"[{kind.upper()}] {item['name']}: {source.name} -> {relative_url}")

    for message in unmatched:
        print(f"[UNMATCHED] {message}")
    for message in conflicts:
        print(f"[CONFLICT] {message}")

    if args.dry_run or not changes:
        return

    # Back up the dataset once, before any data edits.
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = DATA_FILE.with_name(f"{DATA_FILE.name}.backup-{stamp}")
    shutil.copy2(DATA_FILE, backup)

    updated = 0
    for kind, source, destination, item, field, relative_url in changes:
        destination.parent.mkdir(parents=True, exist_ok=True)
        if args.copy:
            shutil.copy2(source, destination)
        else:
            shutil.move(str(source), str(destination))
        item[field] = relative_url
        updated += 1

    # Preserve the project's existing JS global wrapper and write valid JSON.
    new_text = "window.ENDEMIC_LIFE_DATA = " + json.dumps(
        records, ensure_ascii=False, indent=2
    ) + ";\n"
    DATA_FILE.write_text(new_text, encoding="utf-8")

    print(f"\nImported {updated} image(s).")
    print(f"Updated: {DATA_FILE.relative_to(ROOT)}")
    print(f"Backup:  {backup.name}")
    print("Next: review the changes, then commit/push them to GitHub.")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit(f"ERROR: {exc}")
