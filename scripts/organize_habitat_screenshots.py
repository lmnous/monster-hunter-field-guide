#!/usr/bin/env python3
"""
Monster Hunter Field Guide — in-game habitat screenshot organizer.

No web requests are made (so Cloudflare 403 does not affect this workflow).

1. Put browser-downloaded IN-GAME LOCATION screenshots in:
     assets/locations/inbox/
   Use descriptive filenames, e.g.:
     MHWI-Ancient-Forest.webp
     MHR-Shrine-Ruins.png
     MHWI-Rotten-Vale.jpg

2. Run:
     py scripts/organize_habitat_screenshots.py
   Creates habitat-review.csv with every monster and its newest listed game.

3. Edit habitat-review.csv:
     location_name   = the correct locale for the monster's newest game
     screenshot_file = exact screenshot filename in assets/locations/inbox/
   Multiple monsters can share one location screenshot.

4. Preview:
     py scripts/organize_habitat_screenshots.py --apply
   --apply copies screenshots into assets/locations/ and writes
   monster-location-data.js. Existing UI integration can read that mapping.

This helper intentionally does not guess monster habitats. The monster DB's
game-appearance list is not enough to prove a particular locale. Review each
match against reliable game-specific habitat information before applying.
"""
import argparse
import csv
import json
import re
import shutil
from datetime import datetime
from pathlib import Path

ROOT = Path(".").resolve()
IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".avif"}

GAME_ORDER = [
    "MHWilds", "MHOutlanders", "MHWA", "MHST3",
    "MHRS", "MHR", "MHWI", "MHW",
    "MHGU", "MHGen", "MH4U", "MH4",
    "MH3U", "MH3", "MHP3",
    "MHFU", "MHF2", "MH2", "MH1",
    "MHFrontier", "MHOnline", "MHST2", "MHST"
]

def _strip_js_comments(source):
    out, i, quote_char, escaped = [], 0, None, False
    while i < len(source):
        ch = source[i]
        nxt = source[i + 1] if i + 1 < len(source) else ""
        if quote_char:
            out.append(ch)
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == quote_char:
                quote_char = None
            i += 1
            continue
        if ch in ('"', "'"):
            quote_char = ch
            out.append(ch)
            i += 1
        elif ch == "/" and nxt == "/":
            while i < len(source) and source[i] not in "\\r\\n":
                i += 1
        elif ch == "/" and nxt == "*":
            i += 2
            while i + 1 < len(source) and source[i:i+2] != "*/":
                i += 1
            i += 2
        else:
            out.append(ch)
            i += 1
    return "".join(out)

def _normalize_js_array(source):
    source = _strip_js_comments(source)
    # Convert single-quoted strings to JSON strings without changing double quotes.
    out, i, single, double, escaped = [], 0, False, False, False
    while i < len(source):
        ch = source[i]
        if single:
            if ch == "'" and not escaped:
                out.append('"')
                single = False
            else:
                if ch == '"' and not escaped:
                    out.append('\\"')
                else:
                    out.append(ch)
                if ch == "\\":
                    escaped = True
                else:
                    escaped = False
            i += 1
            continue
        if double:
            out.append(ch)
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == '"':
                double = False
            i += 1
            continue
        if ch == "'":
            single = True
            out.append('"')
        elif ch == '"':
            double = True
            out.append(ch)
        else:
            out.append(ch)
        i += 1
    source = "".join(out)
    source = re.sub(
        r'([,{]\s*)([A-Za-z_$][A-Za-z0-9_$]*)\s*:',
        lambda m: m.group(1) + json.dumps(m.group(2)) + ":",
        source
    )
    source = re.sub(r',\s*([}\]])', r'\1', source)
    source = re.sub(r'(?<![A-Za-z0-9_$])undefined(?![A-Za-z0-9_$])', 'null', source)
    return source

def read_js_database(path, variable):
    """Read a JavaScript array assignment, including nested arrays and unquoted keys."""
    if not path.is_file():
        raise FileNotFoundError(f"Database file not found: {path}")
    text = path.read_text(encoding="utf-8-sig")
    assignment = re.search(r"window\." + re.escape(variable) + r"\s*=\s*", text)
    if not assignment:
        # Also accept a direct const/let/var assignment.
        assignment = re.search(r"(?:const|let|var)\s+" + re.escape(variable) + r"\s*=\s*", text)
    if not assignment:
        raise ValueError(f"Could not find {variable} array assignment in {path}")
    start = text.find("[", assignment.end())
    if start < 0:
        raise ValueError(f"Could not find array after {variable} in {path}")
    depth, quote_char, escaped, end = 0, None, False, None
    for i in range(start, len(text)):
        ch = text[i]
        if quote_char:
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == quote_char:
                quote_char = None
            continue
        if ch in ('"', "'"):
            quote_char = ch
        elif ch == "[":
            depth += 1
        elif ch == "]":
            depth -= 1
            if depth == 0:
                end = i + 1
                break
    if end is None:
        raise ValueError(f"Unclosed array in {path}")
    try:
        data = json.loads(_normalize_js_array(text[start:end]))
    except json.JSONDecodeError as exc:
        lines = text[start:end].splitlines()
        nearby = lines[exc.lineno - 1] if exc.lineno <= len(lines) else ""
        raise ValueError(
            f"Cannot parse {path} near line {exc.lineno}, column {exc.colno}: "
            f"{exc.msg}. Nearby: {nearby[:160]!r}"
        ) from exc
    if not isinstance(data, list):
        raise ValueError(f"{variable} in {path} is not an array")
    return data

def latest_game(titles):
    titles = titles if isinstance(titles, list) else []
    for game in GAME_ORDER:
        if game in titles:
            return game
    return titles[0] if titles else ""


def read_monsters():
    large_path = ROOT / "monster-data.js"
    small_path = ROOT / "small-monster-data.js"
    large = read_js_database(large_path, "MONSTER_DATA")
    small = read_js_database(small_path, "SMALL_MONSTER_DATA") if small_path.exists() else []
    output = []
    seen = set()
    for m in large + small:
        mid = str(m.get("monster_id", "")).strip()
        if not mid or mid in seen:
            continue
        seen.add(mid)
        output.append({
            "monster_id": mid,
            "name": str(m.get("name", "")),
            "kind": str(m.get("kind", "large")),
            "latest_game": latest_game(m.get("title", [])),
        })
    return output

def ensure_dirs():
    inbox = ROOT / "assets" / "locations" / "inbox"
    inbox.mkdir(parents=True, exist_ok=True)
    (ROOT / "assets" / "locations").mkdir(parents=True, exist_ok=True)
    return inbox

def create_template():
    monsters = read_monsters()
    inbox = ensure_dirs()
    csv_path = ROOT / "habitat-review.csv"
    old = {}
    if csv_path.exists():
        with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
            old = {r.get("monster_id", ""): r for r in csv.DictReader(f)}
    fields = [
        "monster_id", "name", "kind", "latest_game",
        "location_name", "screenshot_file", "notes"
    ]
    rows = []
    for m in monsters:
        previous = old.get(m["monster_id"], {})
        rows.append({
            **m,
            "location_name": previous.get("location_name", ""),
            "screenshot_file": previous.get("screenshot_file", ""),
            "notes": previous.get("notes", ""),
        })
    with csv_path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)

    images = sorted(p.name for p in inbox.iterdir() if p.is_file() and p.suffix.lower() in IMAGE_EXTS)
    print(f"Monster records: {len(monsters)}")
    print(f"Screenshot inbox: {inbox.relative_to(ROOT)}")
    print(f"Images found in inbox: {len(images)}")
    for name in images[:30]:
        print("  -", name)
    if len(images) > 30:
        print(f"  ... and {len(images)-30} more")
    print(f"\nCreated/updated: {csv_path.name}")
    print("Fill location_name and screenshot_file for each monster.")
    print("Use screenshots captured from the actual game, not monster renders or promotional key art.")
    print("Newest-game priority is prefilled in latest_game; choose a locale from that game.")
    print("\nNo files were moved and no website code was changed.")

def apply_mapping():
    csv_path = ROOT / "habitat-review.csv"
    if not csv_path.exists():
        print("ERROR: Run the script once without --apply to create habitat-review.csv.")
        return 2
    inbox = ensure_dirs()
    location_dir = ROOT / "assets" / "locations"
    with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))

    mapping = {}
    copy_plan = {}
    errors = []
    for row in rows:
        mid = row.get("monster_id", "").strip()
        name = row.get("name", "").strip()
        locale = row.get("location_name", "").strip()
        filename = row.get("screenshot_file", "").strip()
        if not locale and not filename:
            continue
        if not mid or not locale or not filename:
            errors.append(f"{name or mid}: location_name and screenshot_file are both required")
            continue
        # Only allow a filename, never an arbitrary path.
        if Path(filename).name != filename:
            errors.append(f"{name}: screenshot_file must be a filename inside assets/locations/inbox/")
            continue
        source = inbox / filename
        if not source.is_file() or source.suffix.lower() not in IMAGE_EXTS:
            errors.append(f"{name}: screenshot not found or unsupported: {filename}")
            continue
        # Keep source filename to avoid collisions when two games have similarly named locales.
        dest_name = source.name
        dest = location_dir / dest_name
        copy_plan[source] = dest
        mapping[mid] = {
            "monster": name,
            "latest_game": row.get("latest_game", ""),
            "location_name": locale,
            "image": dest.relative_to(ROOT).as_posix()
        }

    if errors:
        print("Cannot apply yet. Fix these CSV rows:")
        for e in errors:
            print("[ERROR]", e)
        print(f"\nValid mappings: {len(mapping)}. No files changed.")
        return 2
    if not mapping:
        print("No complete habitat mappings found. No files changed.")
        return 0

    print(f"Mode: APPLY | Monster mappings: {len(mapping)} | Unique screenshots: {len(copy_plan)}")
    for source, dest in copy_plan.items():
        print(f"[COPY] {source.name} -> {dest.relative_to(ROOT)}")
    print("[WRITE] monster-location-data.js")
    print("Review this plan. This command will now apply it.")

    backup_dir = ROOT / "backups" / ("habitat-screenshots-" + datetime.now().strftime("%Y%m%d-%H%M%S"))
    backup_dir.mkdir(parents=True, exist_ok=True)
    js_path = ROOT / "monster-location-data.js"
    if js_path.exists():
        shutil.copy2(js_path, backup_dir / js_path.name)

    for source, dest in copy_plan.items():
        if dest.exists() and dest.resolve() != source.resolve():
            # Avoid overwriting an existing asset with different bytes.
            if dest.read_bytes() != source.read_bytes():
                stem, suffix = dest.stem, dest.suffix
                n = 2
                while (location_dir / f"{stem}-{n}{suffix}").exists():
                    n += 1
                dest = location_dir / f"{stem}-{n}{suffix}"
                for item in mapping.values():
                    if item["image"] == (location_dir / source.name).relative_to(ROOT).as_posix():
                        item["image"] = dest.relative_to(ROOT).as_posix()
        if source.resolve() != dest.resolve():
            shutil.copy2(source, dest)

    js = "window.MONSTER_LOCATION_DATA = " + json.dumps(mapping, ensure_ascii=False, indent=2) + ";\n"
    js_path.write_text(js, encoding="utf-8")
    print("\nApplied successfully.")
    print("Created:", js_path.name)
    print("Backed up previous mapping (if any) in:", backup_dir.relative_to(ROOT))
    print("Screenshots remain in the inbox as originals.")
    return 0

def main():
    parser = argparse.ArgumentParser(description="Organize real in-game habitat screenshots without web scraping.")
    parser.add_argument("--apply", action="store_true", help="copy approved screenshots and write the monster mapping")
    args = parser.parse_args()
    if args.apply:
        return apply_mapping()
    create_template()
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
