#!/usr/bin/env python3
"""
Process downloaded Monster Hunter Outlanders character portraits.

Input:
  assets/outlanders/inbox/MHOutlanders-Arkaya_Render_001.webp
  assets/outlanders/inbox/MHOutlanders-Arkaya_Render_001.png

Output:
  assets/outlanders/arkaya.webp

Install once:
  py -m pip install Pillow

Run from the repository root:
  py scripts/process_outlanders_art.py
"""
from __future__ import annotations

import re
import shutil
import sys
from pathlib import Path

try:
    from PIL import Image, ImageOps
except ImportError:
    print("Pillow is required. Install it with: py -m pip install Pillow")
    raise SystemExit(1)

ROOT = Path(__file__).resolve().parent.parent
INBOX = ROOT / "assets" / "outlanders" / "inbox"
OUTPUT = ROOT / "assets" / "outlanders"
PROCESSED = INBOX / "processed"

# Canonical character names used by the website.
CHARACTERS = {
    "fated adventurer": "fated-adventurer",
    "arkaya": "arkaya",
    "haze": "haze",
    "keres": "keres",
    "luka": "luka",
    "luxheart": "luxheart",
    "madelyn": "madelyn",
    "midori": "midori",
    "ouyang varen": "ouyang-varen",
    "pepper": "pepper",
    "pyro": "pyro",
    "raya": "raya",
    "rhodes": "rhodes",
    "ryunosuke": "ryunosuke",
    "freya": "freya",
    "stylia": "stylia",
}

PATTERN = re.compile(
    r"^MHOutlanders-(?P<name>.+?)_Render(?:_\d+)?\.(?:webp|png|jpe?g)$",
    re.IGNORECASE,
)


def main() -> int:
    INBOX.mkdir(parents=True, exist_ok=True)
    OUTPUT.mkdir(parents=True, exist_ok=True)
    PROCESSED.mkdir(parents=True, exist_ok=True)

    files = sorted(
        p for p in INBOX.iterdir()
        if p.is_file() and p.suffix.lower() in {".webp", ".png", ".jpg", ".jpeg"}
    )
    if not files:
        print(f"No images found. Put downloaded files in: {INBOX}")
        return 0

    converted = skipped = failed = 0
    for source in files:
        match = PATTERN.match(source.name)
        if not match:
            print(f"SKIP (filename format not recognized): {source.name}")
            skipped += 1
            continue

        character_name = re.sub(r"\s+", " ", match.group("name").replace("_", " ")).strip()
        slug = CHARACTERS.get(character_name.casefold())
        if not slug:
            print(f"SKIP (unknown adventurer '{character_name}'): {source.name}")
            skipped += 1
            continue

        destination = OUTPUT / f"{slug}.webp"
        try:
            with Image.open(source) as image:
                image = ImageOps.exif_transpose(image)
                if image.mode not in ("RGB", "RGBA"):
                    image = image.convert("RGBA" if "A" in image.getbands() else "RGB")
                image.save(destination, "WEBP", quality=92, method=6)
            archived = PROCESSED / source.name
            if archived.exists():
                archived = PROCESSED / f"{source.stem}-{source.stat().st_mtime_ns}{source.suffix.lower()}"
            shutil.move(str(source), str(archived))
            print(f"OK  {source.name} -> assets/outlanders/{slug}.webp")
            converted += 1
        except Exception as error:
            print(f"ERROR processing {source.name}: {error}")
            failed += 1

    print(f"\nFinished: {converted} converted, {skipped} skipped, {failed} failed.")
    print("The original downloads are kept in assets/outlanders/inbox/processed/.")
    print("Commit and push the new WebP files to publish them.")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
