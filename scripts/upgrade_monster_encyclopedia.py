#!/usr/bin/env python3
# Safely adds an encyclopedia detail panel to Monster Hunter Field Guide.
# Run from project root:
#   py scripts/upgrade_monster_encyclopedia.py
#   py scripts/upgrade_monster_encyclopedia.py --apply
# Preview is the default. No dependencies. Existing monster records are not rewritten.

import argparse
import re
import shutil
from datetime import datetime
from pathlib import Path

DETAIL_GAMES = '<div id="detailGames" class="game-tags game-logos" aria-label="Game appearances"></div>'
CONTAINER = DETAIL_GAMES + '\n<section id="encyclopediaSections" class="encyclopedia-sections" aria-label="Monster encyclopedia details"></section>'

JS = r"""/* Monster encyclopedia renderer: displays existing data only; never invents facts. */
(() => {
  "use strict";
  const elements = ["Fire", "Water", "Thunder", "Ice", "Dragon"];
  const slug = {Fire:"fire", Water:"water", Thunder:"thunder", Ice:"ice", Dragon:"dragon"};
  const str = v => v == null || typeof v === "object" ? "" : String(v).trim();
  const arr = v => Array.isArray(v) ? v.map(str).filter(Boolean) : [];

  function makeSection(title, eyebrow) {
    const s = document.createElement("section"); s.className = "ency-section";
    const e = document.createElement("p"); e.className = "ency-eyebrow"; e.textContent = eyebrow;
    const h = document.createElement("h3"); h.textContent = title;
    s.append(e, h); return s;
  }
  function rows(parent, pairs) {
    const dl = document.createElement("dl"); dl.className = "ency-data-list";
    pairs.forEach(([label, value]) => {
      if (value == null || value === "" || (Array.isArray(value) && !value.length)) return;
      const row = document.createElement("div"); row.className = "ency-data-row";
      const dt = document.createElement("dt"); dt.textContent = label;
      const dd = document.createElement("dd"); dd.textContent = Array.isArray(value) ? value.join(", ") : str(value);
      row.append(dt, dd); dl.append(row);
    });
    if (dl.children.length) parent.append(dl);
  }
  function chips(parent, title, values) {
    const items = arr(values); if (!items.length) return;
    const h = document.createElement("h4"); h.textContent = title; parent.append(h);
    const wrap = document.createElement("div"); wrap.className = "ency-chips";
    items.forEach(value => { const chip = document.createElement("span"); chip.className = "ency-chip"; chip.textContent = value; wrap.append(chip); });
    parent.append(wrap);
  }
  function render(m) {
    const root = document.getElementById("encyclopediaSections");
    if (!root) return;
    root.replaceChildren();
    if (!m || typeof m !== "object") return;

    const overview = makeSection("Field profile", "MONSTER RECORD");
    rows(overview, [
      ["Classification", m.category || "Monster"],
      ["Catalog", m.kind === "small" ? "Small monster" : "Large monster"],
      ["Record ID", m.monster_id],
      ["Recorded appearances", Array.isArray(m.title) ? m.title.length : ""]
    ]);
    root.append(overview);

    const weaknesses = arr(m.weakness_elements);
    const ratings = m.weaknesses && typeof m.weaknesses === "object" ? m.weaknesses : null;
    if (weaknesses.length || ratings) {
      const sec = makeSection("Elemental affinities", "HUNTER'S NOTES · ELEMENTS");
      const grid = document.createElement("div"); grid.className = "ency-element-grid";
      elements.forEach(el => {
        const key = el.toLowerCase(), has = ratings && ratings[key] != null;
        if (!has && !weaknesses.some(x => x.toLowerCase() === key)) return;
        const item = document.createElement("div"); item.className = "ency-element";
        const img = document.createElement("img"); img.src = `assets/element-${slug[el]}.svg`; img.alt = ""; img.loading = "lazy";
        const name = document.createElement("span"); name.textContent = el;
        const val = document.createElement("strong"); val.textContent = has ? str(ratings[key]) : "WEAKNESS";
        item.append(img, name, val); grid.append(item);
      });
      if (grid.children.length) {
        sec.append(grid);
        if (!ratings) { const note = document.createElement("p"); note.className = "ency-note"; note.textContent = "Listed elements are recorded weaknesses. Numerical ratings are not available in this record."; sec.append(note); }
        root.append(sec);
      }
    }

    const eco = m.ecology && typeof m.ecology === "object" ? m.ecology : {};
    const habitat = arr(m.habitat || m.locations);
    const ecoPairs = [["Diet", eco.diet || m.diet], ["Behavior", eco.behavior || m.behavior], ["Territory", eco.territory || m.territory]];
    if (habitat.length || ecoPairs.some(x => str(x[1])) || str(eco.description)) {
      const sec = makeSection("Habitat & ecology", "FIELD OBSERVATIONS");
      chips(sec, "Known habitats", habitat); rows(sec, ecoPairs);
      if (str(eco.description)) { const p = document.createElement("p"); p.className = "ency-prose"; p.textContent = eco.description; sec.append(p); }
      root.append(sec);
    }

    const anatomy = makeSection("Physiology", "ANATOMY & PARTS");
    const startCount = anatomy.children.length;
    chips(anatomy, "Breakable parts", m.breakable_parts);
    chips(anatomy, "Severable parts", m.severable_parts);
    chips(anatomy, "Weak points", m.weak_points);
    if (Array.isArray(m.hitzones) && m.hitzones.length) {
      const wrap = document.createElement("div"); wrap.className = "ency-table-wrap";
      const table = document.createElement("table"); table.className = "ency-table";
      const keys = [...new Set(m.hitzones.filter(x => x && typeof x === "object").flatMap(x => Object.keys(x)))];
      if (keys.length) {
        const thead = document.createElement("thead"), hr = document.createElement("tr");
        keys.forEach(k => { const th = document.createElement("th"); th.textContent = k.replaceAll("_", " "); hr.append(th); });
        thead.append(hr); table.append(thead);
        const tbody = document.createElement("tbody");
        m.hitzones.forEach(obj => { if (!obj || typeof obj !== "object") return; const tr = document.createElement("tr"); keys.forEach(k => { const td = document.createElement("td"); td.textContent = str(obj[k]); tr.append(td); }); tbody.append(tr); });
        table.append(tbody); wrap.append(table); anatomy.append(wrap);
      }
    }
    if (anatomy.children.length > startCount) root.append(anatomy);

    if (m.status_effectiveness && typeof m.status_effectiveness === "object" && Object.keys(m.status_effectiveness).length) {
      const sec = makeSection("Status effectiveness", "ABNORMAL STATUS");
      rows(sec, Object.entries(m.status_effectiveness).map(([k,v]) => [k.replaceAll("_"," "), v]));
      root.append(sec);
    }

    if (Array.isArray(m.gallery) && m.gallery.length) {
      const sec = makeSection("Artwork gallery", "VISUAL ARCHIVE");
      const gallery = document.createElement("div"); gallery.className = "ency-gallery";
      m.gallery.forEach(item => {
        const src = typeof item === "string" ? item : item && (item.src || item.url || item.art_url);
        if (!src) return;
        const img = document.createElement("img"); img.src = src; img.alt = typeof item === "object" && (item.alt || item.title) || `${m.name || "Monster"} artwork`; img.loading = "lazy"; img.onerror = () => img.remove(); gallery.append(img);
      });
      if (gallery.children.length) { sec.append(gallery); root.append(sec); }
    }
  }
  window.renderEncyclopedia = render;
})();
"""

CSS = r"""
/* Monster encyclopedia expansion */
.encyclopedia-sections{width:min(900px,92vw);margin:26px auto 0;display:grid;gap:14px;text-align:left}
.ency-section{padding:19px 20px;background:rgba(12,12,10,.72);border:1px solid rgba(185,164,106,.2)}
.ency-eyebrow{margin:0 0 5px;color:#81734c;font:9px 'DM Mono',monospace;letter-spacing:.15em}
.ency-section h3{margin:0 0 14px;color:#f2f0e8;font:600 clamp(20px,3vw,27px) 'Cinzel',Georgia,serif;letter-spacing:.01em}
.ency-section h4{margin:14px 0 8px;color:#b9a46a;font:10px 'DM Mono',monospace;letter-spacing:.1em;text-transform:uppercase}
.ency-data-list{margin:0;display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:0 18px}
.ency-data-row{display:flex;justify-content:space-between;gap:14px;padding:9px 0;border-bottom:1px solid #ffffff12}
.ency-data-row dt{color:#928d7e;font:10px 'DM Mono',monospace;text-transform:uppercase}
.ency-data-row dd{margin:0;color:#eee9dc;font-size:12px;text-align:right;overflow-wrap:anywhere}
.ency-chips{display:flex;flex-wrap:wrap;gap:7px}
.ency-chip{display:inline-flex;padding:7px 9px;border:1px solid #5a5038;background:#11110e;color:#d8cfb4;font:10px 'DM Mono',monospace}
.ency-element-grid{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:8px}
.ency-element{min-width:0;display:flex;flex-direction:column;align-items:center;gap:7px;padding:12px 5px;background:#090909;border:1px solid #ffffff12}
.ency-element img{width:30px;height:30px;object-fit:contain}
.ency-element span{color:#d8d2c3;font-size:11px}
.ency-element strong{color:#b9a46a;font:9px 'DM Mono',monospace;text-align:center}
.ency-note{margin:12px 0 0;color:#8f8a7d;font-size:11px;line-height:1.6}
.ency-prose{margin:10px 0 0;color:#d6d3c9;font-size:13px;line-height:1.8;white-space:pre-line}
.ency-table-wrap{max-width:100%;overflow-x:auto;margin-top:12px}
.ency-table{width:100%;border-collapse:collapse;min-width:420px;font-size:11px}
.ency-table th,.ency-table td{padding:9px 10px;border:1px solid #ffffff16;text-align:left}
.ency-table th{color:#b9a46a;background:#0a0a08;font:9px 'DM Mono',monospace;text-transform:uppercase}
.ency-table td{color:#ddd7c8}
.ency-gallery{display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:9px}
.ency-gallery img{width:100%;height:150px;object-fit:contain;background:#080808;border:1px solid #ffffff16;padding:5px}
@media(max-width:650px){.encyclopedia-sections{width:94vw;gap:10px;margin-top:18px}.ency-section{padding:14px 12px}.ency-data-list{grid-template-columns:1fr}.ency-element-grid{gap:5px}.ency-element{padding:9px 2px}.ency-element img{width:25px;height:25px}}
"""

def main():
    parser = argparse.ArgumentParser(description="Install the encyclopedia detail UI.")
    parser.add_argument("--apply", action="store_true", help="write changes; default is preview only")
    parser.add_argument("--project", default=".", help="project root (default: current directory)")
    args = parser.parse_args()
    root = Path(args.project).resolve()
    paths = {n: root / n for n in ("index.html", "app.js", "styles.css")}
    missing = [n for n, p in paths.items() if not p.is_file()]
    if missing:
        print("ERROR: Missing", ", ".join(missing), "- run from project root or use --project.")
        return 2

    index = paths["index.html"].read_text(encoding="utf-8")
    app = paths["app.js"].read_text(encoding="utf-8")
    css = paths["styles.css"].read_text(encoding="utf-8")
    js_path = root / "encyclopedia.js"
    changes = []

    if 'id="encyclopediaSections"' not in index:
        if DETAIL_GAMES not in index:
            print("ERROR: Could not locate detailGames markup in index.html. No files changed.")
            return 2
        index = index.replace(DETAIL_GAMES, CONTAINER, 1)
        changes.append("Add encyclopedia container to index.html")

    if 'src="encyclopedia.js' not in index:
        matches = list(re.finditer(r'<script\s+src="app\.js[^"]*"></script>', index, re.I))
        if len(matches) != 1:
            print("ERROR: Could not uniquely locate app.js script tag. No files changed.")
            return 2
        match = matches[0]
        index = index[:match.start()] + '<script src="encyclopedia.js?v=1"></script>' + index[match.start():]
        changes.append("Load encyclopedia.js before app.js")

    if "window.renderEncyclopedia?.(m);" not in app:
        if app.count("$('#detail').showModal()") != 1:
            print("ERROR: Could not uniquely locate detail dialog opening in app.js. No files changed.")
            return 2
        app = app.replace("$('#detail').showModal()", "window.renderEncyclopedia?.(m);$('#detail').showModal()", 1)
        changes.append("Render encyclopedia details when a monster is opened")

    if "/* Monster encyclopedia expansion */" not in css:
        css = css.rstrip() + "\n\n" + CSS.strip() + "\n"
        changes.append("Append responsive encyclopedia styling")

    if js_path.exists():
        existing = js_path.read_text(encoding="utf-8")
        if "window.renderEncyclopedia" not in existing:
            print("ERROR: encyclopedia.js already exists and is unrelated. No files changed.")
            return 2
        print("Renderer file already exists.")
    else:
        changes.append("Create encyclopedia.js")

    if not changes:
        print("Already installed. No changes needed.")
        return 0

    print("Mode:", "APPLY" if args.apply else "DRY RUN")
    for change in changes:
        print("[PLAN]", change)
    if not args.apply:
        print("\nPreview only. No files changed.")
        print("After checking the plan, run: py scripts/upgrade_monster_encyclopedia.py --apply")
        return 0

    backup = root / "backups" / ("encyclopedia-upgrade-" + datetime.now().strftime("%Y%m%d-%H%M%S"))
    backup.mkdir(parents=True, exist_ok=True)
    for path in paths.values():
        shutil.copy2(path, backup / path.name)
    if js_path.exists():
        shutil.copy2(js_path, backup / js_path.name)

    try:
        paths["index.html"].write_text(index, encoding="utf-8")
        paths["app.js"].write_text(app, encoding="utf-8")
        paths["styles.css"].write_text(css, encoding="utf-8")
        if not js_path.exists():
            js_path.write_text(JS, encoding="utf-8")
    except Exception:
        for path in paths.values():
            backup_file = backup / path.name
            if backup_file.exists():
                shutil.copy2(backup_file, path)
        if not (backup / js_path.name).exists() and js_path.exists():
            js_path.unlink()
        raise

    print("\nApplied successfully.")
    print("Backup:", backup.relative_to(root))
    print("Updated index.html, app.js, styles.css; created encyclopedia.js.")
    print("Only existing record data is displayed. Missing facts stay hidden until sourced data is added.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
