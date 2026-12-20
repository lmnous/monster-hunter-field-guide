#!/usr/bin/env python3
"""
Automatically organize downloaded Outlanders small-monster icons.

Expected input:
  assets/monsters/inbox/
    72px-MHOutlanders-Radiant_Girros_Icon.png
    72px-MHOutlanders-Radiant_Gajau_Icon.webp
    ...

Preview:
  py scripts/organize_outlanders_icons.py

Apply:
  py scripts/organize_outlanders_icons.py --apply

The script COPIES images (keeps inbox originals), preserves PNG/WebP extensions,
updates icon_url in small-monster-data.js, and backs up the database first.
"""
import argparse
import json
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "small-monster-data.js"
INBOX = ROOT / "assets" / "monsters" / "inbox"
ICON_DIR = ROOT / "assets" / "monsters" / "icons"
BACKUP_DIR = ROOT / "backups" / "artwork-migration"

IMAGE_EXTENSIONS = {".png", ".webp", ".jpg", ".jpeg"}

def slug(value):
    return re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")

def normalize_monster_icon_filename(filename):
    """Normalize e.g. 72px-MHOutlanders-Radiant_Girros_Icon.png.webp."""
    name = Path(filename).name
    name = re.sub(r"^\d+px[-_]", "", name, flags=re.I)
    # Browser downloads may preserve the original .png before the final .webp.
    while re.search(r"\.(png|webp|jpe?g)$", name, flags=re.I):
        name = re.sub(r"\.(png|webp|jpe?g)$", "", name, flags=re.I)
    name = re.sub(r"^MHOutlanders[-_ ]*", "", name, flags=re.I)
    name = re.sub(r"[-_ ]*Icon$", "", name, flags=re.I)
    return re.sub(r"[^a-z0-9]", "", name.lower())

def load_database():
    try:
        import json5
    except ImportError:
        raise SystemExit("Missing dependency. Run: py -m pip install json5")

    source = DATA.read_text(encoding="utf-8")
    match = re.search(
        r"(?P<before>(?:(?:const|let|var)\s+)?(?:window\.)?SMALL_MONSTER_DATA\s*=\s*)"
        r"(?P<array>\[[\s\S]*\])(?P<after>\s*;?\s*)$",
        source
    )
    if not match:
        raise SystemExit("Could not find the SMALL_MONSTER_DATA array in small-monster-data.js")
    records = json5.loads(match.group("array"))
    if not isinstance(records, list):
        raise SystemExit("SMALL_MONSTER_DATA is not an array")
    return source, match, records

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true", help="copy icons and update the database")
    args = parser.parse_args()

    if not DATA.is_file():
        raise SystemExit(f"Database not found: {DATA}")
    if not INBOX.is_dir():
        raise SystemExit(f"Icon inbox folder not found: {INBOX}")

    source, match, records = load_database()
    by_normalized_name = {}
    for record in records:
        name = record.get("name")
        if name:
            key = re.sub(r"[^a-z0-9]", "", name.lower())
            by_normalized_name.setdefault(key, []).append(record)

    files = sorted(
        p for p in INBOX.iterdir()
        if p.is_file() and p.suffix.lower() in IMAGE_EXTENSIONS
        and "icon" in p.stem.lower()
    )

    plans = []
    claimed = set()
    print("Mode:", "APPLY" if args.apply else "DRY RUN")
    print(f"Icon files found: {len(files)}")
    print("Matching: strips resolution prefix, MHOutlanders prefix, repeated extensions (.png.webp), and _Icon suffix; keeps each image format.\n")

    for image in files:
        key = normalize_monster_icon_filename(image.name)
        matches = by_normalized_name.get(key, [])
        if len(matches) != 1:
            reason = "no matching monster record" if not matches else "ambiguous monster name"
            print(f"[UNMATCHED] {image.name}: {reason}")
            continue

        record = matches[0]
        name = record["name"]
        if name in claimed:
            print(f"[DUPLICATE] {image.name}: another file already matched {name}; leaving it untouched")
            continue
        claimed.add(name)

        target = ICON_DIR / f"{slug(name)}{image.suffix.lower()}"
        if target.exists():
            current = record.get("icon_url", "")
            expected = target.relative_to(ROOT).as_posix()
            if current == expected:
                print(f"[ALREADY] {name}: {expected}")
            else:
                print(f"[CONFLICT] {image.name}: target already exists ({expected}); leaving it untouched")
            continue

        plans.append((image, target, record))
        print(f"[PLAN] {image.name} -> {target.relative_to(ROOT).as_posix()}")

    print(f"\nMatched and ready: {len(plans)} | icon files scanned: {len(files)}")
    if not args.apply:
        print("Preview only. No files or database entries changed.")
        print("After reviewing, run with --apply.")
        return

    if not plans:
        print("Nothing to apply.")
        return

    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    backup = BACKUP_DIR / "small-monster-data.js.before-icons.bak"
    if not backup.exists():
        shutil.copy2(DATA, backup)

    ICON_DIR.mkdir(parents=True, exist_ok=True)
    copied = []
    for image, target, record in plans:
        shutil.copy2(image, target)  # keep the inbox original as a safety copy
        record["icon_url"] = target.relative_to(ROOT).as_posix()
        copied.append((record["name"], target))

    new_array = json.dumps(records, ensure_ascii=False, indent=2)
    updated = source[:match.start("array")] + new_array + source[match.end("array"):]
    DATA.write_text(updated, encoding="utf-8")

    report = ROOT / "small-monster-icons-report.txt"
    report.write_text(
        "Outlanders small-monster icon organization\n"
        f"Copied and linked: {len(copied)}\n\n"
        + "\n".join(f"- {name}: {path.relative_to(ROOT).as_posix()}" for name, path in copied)
        + "\n",
        encoding="utf-8"
    )
    print(f"\n[UPDATED] {DATA.name}")
    print(f"[BACKUP] {backup.relative_to(ROOT)}")
    print(f"[REPORT] {report.name}")
    print(f"Finished: copied and linked {len(copied)} icon(s). Inbox originals were kept.")

if __name__ == "__main__":
    main()
