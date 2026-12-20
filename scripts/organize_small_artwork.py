#!/usr/bin/env python3
"""
Organize manually downloaded small-monster artwork from assets/monsters/inbox.

From repository root:
  py -m pip install json5
  py scripts/organize_small_artwork.py          # preview only
  py scripts/organize_small_artwork.py --apply  # move matched files + update DB

Matches filenames flexibly: ignores leading "800px-", punctuation/underscores,
and redundant inner extensions such as ".png.webp". It also recognizes MHWA
as MHWilds and can match a missing game prefix only when the result is unique.
Ambiguous/unmatched files are left untouched.
"""
import argparse
import json
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "app.js"
DATA = ROOT / "small-monster-data.js"
INBOX = ROOT / "assets" / "monsters" / "inbox"
OUT = ROOT / "assets" / "monsters" / "small"
BACKUP_DIR = ROOT / "backups" / "artwork-migration"

GAME_PREFIXES = (
    "MHWilds", "MHWorld", "MHWI", "MHRS", "MHGU", "MH4U",
    "MH3U", "MH2", "MHFU", "MHST2", "Exoprimal", "2ndGen",
)

def clean_stem(filename):
    """Normalize source filenames while retaining meaningful game/monster words."""
    name = Path(filename).name
    name = re.sub(r"^\d+px[-_]", "", name, flags=re.I)
    # A browser-saved WebP may retain the source's .png before .webp.
    name = re.sub(r"\.png(?=\.webp$)", "", name, flags=re.I)
    name = re.sub(r"\.(png|webp|jpe?g|gif)$", "", name, flags=re.I)
    name = name.replace("_", " ")
    name = re.sub(r"\s+", " ", name).strip()
    # Wikimedia filename variants sometimes abbreviate Monster Hunter Wilds.
    name = re.sub(r"^MHWA(?=[\s-])", "MHWilds", name, flags=re.I)
    return name

def norm(value):
    return re.sub(r"[^a-z0-9]", "", clean_stem(str(value)).lower())

def without_game_prefix(value):
    stem = clean_stem(value)
    for prefix in sorted(GAME_PREFIXES, key=len, reverse=True):
        if stem.lower().startswith(prefix.lower()):
            return norm(stem[len(prefix):])
    return norm(stem)

def slug(value):
    return re.sub(r"[^a-z0-9]+", "-", str(value).lower()).strip("-") or "monster"

def load_mapping():
    text = APP.read_text(encoding="utf-8")
    match = re.search(
        r"SMALL_ART_FILES\s*=\s*Object\.fromEntries\(`([\s\S]*?)`\.split",
        text
    )
    if not match:
        raise RuntimeError("Could not find SMALL_ART_FILES mapping in app.js")
    mapping = {}
    for line in match.group(1).splitlines():
        line = line.strip()
        if "|" in line:
            name, filename = line.split("|", 1)
            if name.strip() and filename.strip():
                mapping[name.strip()] = filename.strip()
    return mapping

def load_database():
    import json5
    source = DATA.read_text(encoding="utf-8")
    match = re.search(
        r"(?P<prefix>(?:window\.)?SMALL_MONSTER_DATA\s*=\s*)"
        r"(?P<json>\[[\s\S]*\])\s*;?\s*$",
        source
    )
    if not match:
        raise RuntimeError("Could not locate SMALL_MONSTER_DATA array")
    records = json5.loads(match.group("json"))
    if not isinstance(records, list):
        raise RuntimeError("SMALL_MONSTER_DATA is not an array")
    return source, match, records

def existing_local(record):
    values = [record.get("art_url"), *(record.get("art_urls") or [])]
    for value in values:
        if isinstance(value, str) and value.startswith("assets/monsters/"):
            if (ROOT / value).is_file():
                return value
    return None

def build_indexes(mapping):
    exact = {}
    no_prefix = {}
    for monster, original in mapping.items():
        key = norm(original)
        exact.setdefault(key, []).append(monster)
        loose = without_game_prefix(original)
        no_prefix.setdefault(loose, []).append(monster)
    return exact, no_prefix

def find_matches(image_name, exact, no_prefix, database_names):
    key = norm(image_name)
    matches = exact.get(key, [])
    if len(matches) == 1:
        return matches, "exact/normalized"
    if len(matches) > 1:
        return matches, "ambiguous exact match"

    loose = without_game_prefix(image_name)
    matches = no_prefix.get(loose, [])
    if len(matches) == 1:
        return matches, "unique match ignoring game prefix"
    if len(matches) > 1:
        return matches, "ambiguous match ignoring game prefix"

    # Fallback for Outlanders Field Guide Illustration filenames:
    # remove the game prefix and descriptive suffix, then match the
    # remaining monster name directly against the database names.
    stem = clean_stem(image_name)
    stem = re.sub(r"^MHOutlanders[-_ ]*", "", stem, flags=re.I)
    stem = re.sub(r"[-_ ]*Field[-_ ]Guide[-_ ]Illustration(?:[-_ ]*\d+)?$", "", stem, flags=re.I)
    candidate = norm(stem)
    matches = database_names.get(candidate, [])
    if len(matches) == 1:
        return matches, "database-name match (Outlanders illustration)"
    if len(matches) > 1:
        return matches, "ambiguous database-name match"
    return [], "no matching database monster"

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true", help="move matched images and update database")
    args = parser.parse_args()

    if not APP.is_file() or not DATA.is_file():
        raise SystemExit("Run this script from the repository root.")
    if not INBOX.is_dir():
        raise SystemExit("Inbox folder not found: assets/monsters/inbox")

    mapping = load_mapping()
    source, db_match, records = load_database()
    exact, no_prefix = build_indexes(mapping)
    database_names = {}
    for record in records:
        if record.get("name"):
            database_names.setdefault(norm(record["name"]), []).append(record["name"])

    files = [
        p for p in INBOX.iterdir()
        if p.is_file() and p.suffix.lower() in {".png", ".webp", ".jpg", ".jpeg"}
    ]
    by_name = {record.get("name"): record for record in records if record.get("name")}
    plans = []
    used_records = set()

    print("Mode:", "APPLY" if args.apply else "DRY RUN")
    print(f"Inbox images: {len(files)} | database records: {len(records)}")
    print("Flexible matching: resolution prefixes, underscores, duplicate extensions, MHWA/MHWilds aliases.\n")

    for image in files:
        matches, method = find_matches(image.name, exact, no_prefix, database_names)
        matches = [name for name in matches if name in by_name]
        if len(matches) != 1:
            reason = method if not matches else "ambiguous database match"
            print(f"[UNMATCHED] {image.name}: {reason}")
            continue

        monster_name = matches[0]
        record = by_name[monster_name]
        if monster_name in used_records:
            print(f"[SKIP] {image.name}: another inbox file already matched {monster_name}")
            continue
        used_records.add(monster_name)

        local = existing_local(record)
        if local:
            print(f"[KEEP] {monster_name}: database already uses {local}")
            continue

        target = OUT / f"{slug(monster_name)}{image.suffix.lower()}"
        if target.exists():
            print(f"[CONFLICT] {image.name}: target already exists ({target.name}); leaving both untouched")
            continue

        plans.append((image, target, record))
        print(f"[PLAN] {image.name} -> {target.relative_to(ROOT).as_posix()} [{method}]")

    print(f"\nMatched and ready: {len(plans)} | inbox files: {len(files)}")
    if not args.apply:
        print("Preview only. No files or database entries changed.")
        print("Run with --apply after reviewing the matches.")
        return
    if not plans:
        print("Nothing to apply.")
        return

    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    backup = BACKUP_DIR / "small-monster-data.js.before-inbox-organizer.bak"
    if not backup.exists():
        shutil.copy2(DATA, backup)

    OUT.mkdir(parents=True, exist_ok=True)
    moved = []
    for source_path, target, record in plans:
        shutil.move(str(source_path), str(target))
        record["art_url"] = target.relative_to(ROOT).as_posix()
        moved.append((record["name"], target))

    formatted = json.dumps(records, ensure_ascii=False, indent=2)
    DATA.write_text(
        source[:db_match.start("json")] + formatted + source[db_match.end("json"):],
        encoding="utf-8"
    )

    report = ROOT / "small-artwork-inbox-report.txt"
    report.write_text(
        "Small artwork inbox organization\n"
        f"Moved and linked: {len(moved)}\n\n"
        + "\n".join(f"- {name}: {path.relative_to(ROOT).as_posix()}" for name, path in moved)
        + "\n",
        encoding="utf-8"
    )
    print(f"\n[UPDATED] {DATA.name}")
    print(f"[BACKUP] {backup.relative_to(ROOT)}")
    print(f"[REPORT] {report.name}")
    print(f"Finished: moved and linked {len(moved)} image(s).")

if __name__ == "__main__":
    main()
