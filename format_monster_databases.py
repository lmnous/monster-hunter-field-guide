#!/usr/bin/env python3
"""Safely pretty-print the Monster Hunter JavaScript database arrays."""

from datetime import datetime
from pathlib import Path
import json
import re
import sys

FILES = {
    "monster-data.js": "window.MONSTER_DATA",
    "small-monster-data.js": "window.SMALL_MONSTER_DATA",
}

def format_file(folder: Path, filename: str, variable: str):
    path = folder / filename
    if not path.exists():
        raise FileNotFoundError(
            f"Missing {filename}. Put this script beside index.html."
        )

    original_bytes = path.read_bytes()
    original = original_bytes.decode("utf-8-sig")

    match = re.match(
        r"^\s*" + re.escape(variable) + r"\s*=\s*(.*?)\s*;?\s*$",
        original,
        flags=re.DOTALL,
    )
    if not match:
        raise ValueError(
            f"{filename} is not in the expected {variable} = [...] format."
        )

    records = json.loads(match.group(1))
    if not isinstance(records, list):
        raise ValueError(f"{filename} does not contain a JSON array.")

    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = path.with_name(path.name + ".backup-" + timestamp)
    suffix = 1
    while backup.exists():
        backup = path.with_name(path.name + f".backup-{timestamp}-{suffix}")
        suffix += 1
    backup.write_bytes(original_bytes)

    formatted = variable + " = " + json.dumps(
        records, ensure_ascii=False, indent=2
    ) + ";\n"
    path.write_text(formatted, encoding="utf-8", newline="\n")
    return len(records), backup.name

def main():
    folder = Path(__file__).resolve().parent
    total = 0
    print("Formatting monster databases...\n")
    for filename, variable in FILES.items():
        count, backup = format_file(folder, filename, variable)
        total += count
        print(f"[OK] {filename}: {count} records")
        print(f"     Backup created: {backup}")
    print(f"\nDone. Formatted {total} records in total.")
    print("No monster data values were intentionally changed.")

if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"\nERROR: {error}")
        print("Check that this script is beside index.html and both database files.")
        sys.exit(1)
