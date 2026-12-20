#!/usr/bin/env python3
"""Browser-assisted small-monster artwork migration.

From repository root:
  py -m pip install selenium json5
  py scripts/migrate_small_artwork_browser.py          # preview only
  py scripts/migrate_small_artwork_browser.py --apply  # download + update

Uses a visible Chrome browser to visit public image URLs normally. It does not
hide automation or bypass access controls. Blocked images are skipped.
"""
import argparse
import base64
import json
import re
import shutil
import time
from pathlib import Path
from urllib.parse import quote

import json5
from selenium import webdriver
from selenium.webdriver.support.ui import WebDriverWait

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "app.js"
DATA = ROOT / "small-monster-data.js"
OUT = ROOT / "assets" / "monsters" / "small"
BACKUP = ROOT / "backups" / "artwork-migration"
WIKI = "https://monsterhunterwiki.org/wiki/Special:FilePath/"
WAIT = 15


def load_data():
    src = DATA.read_text(encoding="utf-8")
    m = re.search(
        r"(?P<prefix>(?:window\.)?SMALL_MONSTER_DATA\s*=\s*)"
        r"(?P<json>\[[\s\S]*\])\s*;?\s*$",
        src,
    )
    if not m:
        raise RuntimeError("Cannot find SMALL_MONSTER_DATA array in small-monster-data.js")
    # json5 accepts ordinary JavaScript object-literal keys (e.g. name: "Anteka")
    # as well as JSON quoted keys, so formatting with Prettier is safe.
    records = json5.loads(m.group("json"))
    if not isinstance(records, list):
        raise RuntimeError("SMALL_MONSTER_DATA is not an array")
    return src, m, records


def load_map():
    text = APP.read_text(encoding="utf-8")
    m = re.search(
        r"SMALL_ART_FILES\s*=\s*Object\.fromEntries\(`([\s\S]*?)`\.split",
        text,
    )
    if not m:
        raise RuntimeError("Cannot find SMALL_ART_FILES mapping in app.js")
    mapping = {}
    for line in m.group(1).splitlines():
        if "|" in line:
            name, value = line.strip().split("|", 1)
            if name and value:
                mapping[name] = value
    tail = text[m.end():m.end() + 3000]
    for variant, base in re.findall(r"\['([^']+)'\s*,\s*'([^']+)'\]", tail):
        if base in mapping:
            mapping[variant] = mapping[base]
    return mapping


def slug(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "monster"


def candidates(record, mapping):
    values = []
    mapped = mapping.get(record.get("name", ""))
    if mapped:
        values.append(
            mapped if mapped.startswith(("http://", "https://"))
            else WIKI + quote(mapped, safe="")
        )
    for url in [record.get("art_url"), *(record.get("art_urls") or [])]:
        if isinstance(url, str) and url.startswith(("http://", "https://")):
            values.append(url)
    return list(dict.fromkeys(values))


def local_file(record):
    for url in [record.get("art_url"), *(record.get("art_urls") or [])]:
        if (
            isinstance(url, str)
            and url.startswith("assets/monsters/")
            and (ROOT / url).is_file()
        ):
            return url
    return None


def read_image_from_browser(driver):
    result = driver.execute_script("""
      const img = document.images && document.images[0];
      if (!img || !img.complete || !img.naturalWidth || !img.naturalHeight)
        return {error: "The page did not load a valid image."};
      try {
        const c = document.createElement("canvas");
        c.width = img.naturalWidth; c.height = img.naturalHeight;
        c.getContext("2d").drawImage(img, 0, 0);
        return {data: c.toDataURL("image/png"), w: img.naturalWidth, h: img.naturalHeight};
      } catch(e) { return {error: String(e)}; }
    """)
    if not result or result.get("error") or not result.get("data", "").startswith("data:image/png;base64,"):
        raise RuntimeError((result or {}).get("error", "Could not export image"))
    return base64.b64decode(result["data"].split(",", 1)[1]), result["w"], result["h"]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true", help="download images and update database")
    args = parser.parse_args()

    if not APP.is_file() or not DATA.is_file():
        raise SystemExit("Run this script from your repository; app.js and small-monster-data.js must be present.")

    src, match, records = load_data()
    mapping = load_map()
    jobs, already, no_source = [], 0, []

    print("Mode:", "APPLY" if args.apply else "DRY RUN")
    print(f"Small-monster records: {len(records)}")
    print(f"Artwork mappings found in app.js: {len(mapping)}")
    print("Existing local images will be kept.\n")

    for record in records:
        name = record.get("name", "(unnamed)")
        local = local_file(record)
        if local:
            already += 1
            print(f"[KEEP] {name}: {local}")
            continue
        urls = candidates(record, mapping)
        if urls:
            jobs.append((record, urls))
            print(f"[PLAN] {name}: {len(urls)} candidate(s)")
        else:
            no_source.append(name)
            print(f"[NO SOURCE] {name}")

    print(f"\nTo attempt: {len(jobs)} | already local: {already} | no source: {len(no_source)}")
    if not args.apply:
        print("Preview only. Run with --apply to open Chrome and download.")
        return

    options = webdriver.ChromeOptions()
    options.add_argument("--start-maximized")
    driver = webdriver.Chrome(options=options)
    downloaded, failed = [], []

    try:
        for index, (record, urls) in enumerate(jobs, 1):
            name = record.get("name", "(unnamed)")
            print(f"\n[{index}/{len(jobs)}] {name}")
            success = False
            reasons = []

            for url in urls:
                try:
                    driver.get(url)
                    WebDriverWait(driver, WAIT).until(
                        lambda d: d.execute_script("return document.readyState") == "complete"
                    )
                    time.sleep(0.4)
                    image_bytes, width, height = read_image_from_browser(driver)

                    OUT.mkdir(parents=True, exist_ok=True)
                    target = OUT / f"{slug(name)}.png"
                    if target.exists():
                        print(f"[KEEP FILE] {target.name}")
                    else:
                        target.write_bytes(image_bytes)
                        print(f"[SAVED] {target.name} ({width}x{height}, {len(image_bytes)//1024} KB)")

                    record["art_url"] = target.relative_to(ROOT).as_posix()
                    downloaded.append((name, record["art_url"]))
                    success = True
                    break
                except Exception as exc:
                    reasons.append(f"{type(exc).__name__}: {exc}")
                    print(f"[CANDIDATE FAILED] {reasons[-1][:160]}")
                    time.sleep(1)

            if not success:
                failed.append((name, reasons[-3:]))
                print("[FAILED] No candidate loaded as a valid image.")

    except KeyboardInterrupt:
        print("\nInterrupted. Completed downloads will be kept.")
    finally:
        driver.quit()

    if downloaded:
        BACKUP.mkdir(parents=True, exist_ok=True)
        backup = BACKUP / "small-monster-data.js.before-browser-migration.bak"
        if not backup.exists():
            shutil.copy2(DATA, backup)
        # JSON is valid JavaScript; preserve the assignment prefix and semicolon.
        formatted = json.dumps(records, ensure_ascii=False, indent=2)
        DATA.write_text(src[:match.start("json")] + formatted + src[match.end("json"):], encoding="utf-8")
        print(f"\n[UPDATED] {DATA.name}")
        print(f"[BACKUP] {backup.relative_to(ROOT)}")

    report = ROOT / "small-artwork-migration-report.txt"
    report_lines = [
        "Small monster artwork migration report",
        f"Downloaded this run: {len(downloaded)}",
        f"Already local before run: {already}",
        f"Failed: {len(failed)}",
        "",
        "Downloaded:",
        *[f"- {name}: {path}" for name, path in downloaded],
        "",
        "Failed:",
        *[f"- {name}: {'; '.join(errors)}" for name, errors in failed],
        "",
        "No source:",
        *[f"- {name}" for name in no_source],
    ]
    report.write_text("\n".join(report_lines), encoding="utf-8")
    print(f"[REPORT] {report.name}")
    print(f"\nFinished: downloaded {len(downloaded)}, failed {len(failed)}, already local {already}.")


if __name__ == "__main__":
    main()
