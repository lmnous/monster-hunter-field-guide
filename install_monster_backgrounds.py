#!/usr/bin/env python3
"""Install and populate the Monster Hunter Field Guide location-background system.

Run from the website project root: py install_monster_backgrounds.py
Reads the monster databases, assigns all entries to one of 11 locale images,
creates monster-backgrounds.js, and connects it to the monster detail dialog.
Cross-game assignments are visual best-fit, not canonical habitat claims.
"""
from __future__ import annotations
import json, re, shutil
from datetime import datetime
from pathlib import Path

ROOT = Path.cwd()
INDEX, APP, CSS = ROOT / 'index.html', ROOT / 'app.js', ROOT / 'styles.css'
LARGE_DATA, SMALL_DATA = ROOT / 'monster-data.js', ROOT / 'small-monster-data.js'
CONFIG = ROOT / 'monster-backgrounds.js'
IMAGE_DIR = ROOT / 'assets' / 'locations'

LOCALES = {
    'Ancient Forest': 'assets/locations/ancient-forest.jpg',
    'Wildspire Waste': 'assets/locations/wildspire-waste.jpg',
    'Coral Highlands': 'assets/locations/coral-highlands.jpg',
    'Rotten Vale': 'assets/locations/rotten-vale.jpg',
    "Elder's Recess": 'assets/locations/elders-recess.jpg',
    'Hoarfrost Reach': 'assets/locations/hoarfrost-reach.jpg',
    'Guiding Lands': 'assets/locations/guiding-lands.jpg',
    'Origin Isle': 'assets/locations/origin-isle.jpg',
    'Caverns of El Dorado': 'assets/locations/caverns-of-el-dorado.jpg',
    'Great Ravine / Everstream': 'assets/locations/great-ravine-everstream.jpg',
    'Secluded Valley': 'assets/locations/secluded-valley.jpg',
}

# Named overrides provide more useful biome matches than a generic class fallback.
OVERRIDES = {
    # Forest / jungle
    'Aptonoth':'Ancient Forest','Great Jagras':'Ancient Forest','Jagras':'Ancient Forest',
    'Anjanath':'Ancient Forest','Yian Kut-Ku':'Ancient Forest','Yian Garuga':'Ancient Forest',
    'Congalala':'Ancient Forest','Emerald Congalala':'Ancient Forest','Bishaten':'Ancient Forest',
    'Tobi-Kadachi':'Ancient Forest','Nargacuga':'Ancient Forest','Lucent Nargacuga':'Ancient Forest',
    'Arzuros':'Ancient Forest','Redhelm Arzuros':'Ancient Forest','Bulldrome':'Ancient Forest',
    'Gypceros':'Ancient Forest','Purple Gypceros':'Ancient Forest','Malfestio':'Ancient Forest',
    'Nightcloak Malfestio':'Ancient Forest','Aknosom':'Ancient Forest','Great Wroggi':'Ancient Forest',
    'Wroggi':'Ancient Forest','Great Izuchi':'Ancient Forest','Izuchi':'Ancient Forest',
    'Kecha Wacha':'Ancient Forest','Tetsucabra':'Ancient Forest','Lala Barina':'Ancient Forest',
    'Doshaguma':'Ancient Forest','Guardian Doshaguma':'Guiding Lands',
    # Desert / drylands
    'Diablos':'Wildspire Waste','Black Diablos':'Wildspire Waste','Monoblos':'Wildspire Waste',
    'White Monoblos':'Wildspire Waste','Barroth':'Wildspire Waste','Jyuratodus':'Wildspire Waste',
    'Cephadrome':'Wildspire Waste','Cephalos':'Wildspire Waste','Nibelsnarf':'Wildspire Waste',
    'Daimyo Hermitaur':'Wildspire Waste','Plum Daimyo Hermitaur':'Wildspire Waste',
    'Ceanataur':'Wildspire Waste','Shogun Ceanataur':'Wildspire Waste',
    'Terra Shogun Ceanataur':'Wildspire Waste','Kestodon':'Wildspire Waste','Apceros':'Wildspire Waste',
    'Delex':'Wildspire Waste','Rhenoplos':'Wildspire Waste','Jhen Mohran':'Wildspire Waste',
    'Dah\'ren Mohran':'Wildspire Waste','Rey Dau':'Wildspire Waste','Quematrice':'Wildspire Waste',
    'Balahara':'Wildspire Waste','Chatacabra':'Wildspire Waste','Sand Barioth':'Wildspire Waste',
    # Water / coast / highlands
    'Lagiacrus':'Coral Highlands','Abyssal Lagiacrus':'Coral Highlands',
    'Ivory Lagiacrus':'Coral Highlands','Royal Ludroth':'Coral Highlands',
    'Purple Ludroth':'Coral Highlands','Ludroth':'Coral Highlands','Mizutsune':'Coral Highlands',
    'Soulseer Mizutsune':'Coral Highlands','Violet Mizutsune':'Coral Highlands',
    'Somnacanth':'Coral Highlands','Aurora Somnacanth':'Hoarfrost Reach','Plesioth':'Coral Highlands',
    'Green Plesioth':'Coral Highlands','Gobul':'Coral Highlands','Namielle':'Coral Highlands',
    'Paolumu':'Coral Highlands','Nightshade Paolumu':'Coral Highlands','Legiana':'Coral Highlands',
    'Tidal Najarala':'Coral Highlands','Najarala':'Coral Highlands','Uth Duna':'Coral Highlands',
    'Amatsu':'Coral Highlands','Almudron':'Coral Highlands',
    # Rotten / caves / decay
    'Odogaron':'Rotten Vale','Ebony Odogaron':'Rotten Vale','Acidic Glavenus':'Rotten Vale',
    'Radobaan':'Rotten Vale','Great Girros':'Rotten Vale','Girros':'Rotten Vale',
    'Vaal Hazak':'Rotten Vale','Blackveil Vaal Hazak':'Rotten Vale','Gigginox':'Rotten Vale',
    'Baleful Gigginox':'Rotten Vale','Khezu':'Rotten Vale','Red Khezu':'Rotten Vale',
    'Shrouded Nerscylla':'Rotten Vale','Nerscylla':'Rotten Vale','Xu Wu':'Rotten Vale',
    'Rompopolo':'Rotten Vale',
    # Volcanic / fire
    'Teostra':"Elder's Recess",'Lunastra':"Elder's Recess",'Akantor':"Elder's Recess",
    'Volvidon':"Elder's Recess",'Magma Almudron':"Elder's Recess",
    'Rakna-Kadaki':"Elder's Recess",'Pyre Rakna-Kadaki':"Elder's Recess",
    'Uroktor':"Elder's Recess",'Agnaktor':"Elder's Recess",'Glavenus':"Elder's Recess",
    'Hellblade Glavenus':"Elder's Recess",'Brachydios':"Elder's Recess",
    'Raging Brachydios':"Elder's Recess",'Nu Udra':"Elder's Recess",
    'Ajarakan':"Elder's Recess",'Basarios':"Elder's Recess",'Ruby Basarios':"Elder's Recess",
    'Gravios':"Elder's Recess",'Black Gravios':"Elder's Recess",'Uragaan':"Elder's Recess",
    'Steel Uragaan':"Elder's Recess",'Lavasioth':"Elder's Recess",
    # Snow / ice
    'Barioth':'Hoarfrost Reach','Beotodus':'Hoarfrost Reach','Velkhana':'Hoarfrost Reach',
    'Banbaro':'Hoarfrost Reach','Tigrex':'Hoarfrost Reach','Molten Tigrex':"Elder's Recess",
    'Brute Tigrex':'Guiding Lands','Shrieking Legiana':'Hoarfrost Reach',
    'Lagombi':'Hoarfrost Reach','Snowbaron Lagombi':'Hoarfrost Reach',
    'Blangonga':'Hoarfrost Reach','Copper Blangonga':'Hoarfrost Reach','Ukanlos':'Hoarfrost Reach',
    'Kushala Daora':'Hoarfrost Reach','Rusted Kushala Daora':'Hoarfrost Reach',
    'Oroshi Kirin':'Hoarfrost Reach','Zamtrios':'Hoarfrost Reach','Tigerstripe Zamtrios':'Hoarfrost Reach',
    'Popo':'Hoarfrost Reach','Anteka':'Hoarfrost Reach','Blango':'Hoarfrost Reach',
    'Giaprey':'Hoarfrost Reach','Gammoth':'Hoarfrost Reach','Elderfrost Gammoth':'Hoarfrost Reach',
    'Goss Harag':'Hoarfrost Reach','Jin Dahaad':'Hoarfrost Reach',
    # Special / elder / endgame
    'Fatalis':'Origin Isle','Crimson Fatalis':'Origin Isle','White Fatalis':'Origin Isle',
    'Alatreon':'Origin Isle','Dalamadur':'Origin Isle','Shah Dalamadur':'Origin Isle',
    'Shara Ishvalda':'Origin Isle','Behemoth':'Origin Isle','Ahtal-Ka':'Origin Isle',
    'Shagaru Magala':'Origin Isle','Gore Magala':'Origin Isle','Chaotic Gore Magala':'Origin Isle',
    'Malzeno':'Origin Isle','Primordial Malzeno':'Origin Isle','Zoh Shia':'Origin Isle',
    'Arkveld':'Origin Isle','Guardian Arkveld':'Origin Isle','Omega Planetes':'Origin Isle',
    'Kulve Taroth':'Caverns of El Dorado','Xeno\'jiiva':'Great Ravine / Everstream',
    'Zorah Magdaros':'Great Ravine / Everstream','Ibushi':'Great Ravine / Everstream',
    'Wind Serpent Ibushi':'Great Ravine / Everstream','Shen Gaoren':'Great Ravine / Everstream',
    'Valstrax':'Great Ravine / Everstream','Crimson Glow Valstrax':'Great Ravine / Everstream',
    'Risen Crimson Glow Valstrax':'Great Ravine / Everstream','Lao-Shan Lung':'Great Ravine / Everstream',
    'Safi\'jiiva':'Secluded Valley','Dire Miralis':'Secluded Valley','Ceadeus':'Secluded Valley',
    'Goldbeard Ceadeus':'Secluded Valley','Nakarkos':'Secluded Valley','Yama Tsukami':'Secluded Valley',
    'Gogmazios':'Secluded Valley','Gaismagorm':'Secluded Valley','Narwa':'Secluded Valley',
    'Thunder Serpent Narwa':'Secluded Valley','Narwa the Allmother':'Secluded Valley',
    'Rajang':'Guiding Lands','Furious Rajang':'Guiding Lands','Ruiner Nergigante':'Guiding Lands',
    'Nergigante':'Guiding Lands','Silver Rathalos':'Guiding Lands','Gold Rathian':'Guiding Lands',
    'Scarred Yian Garuga':'Guiding Lands','Zinogre':'Ancient Forest','Stygian Zinogre':'Rotten Vale',
    'Thunderlord Zinogre':'Ancient Forest','Seething Bazelgeuse':'Great Ravine / Everstream',
    'Bazelgeuse':'Great Ravine / Everstream','Deviljho':'Great Ravine / Everstream',
    'Savage Deviljho':'Great Ravine / Everstream','Kirin':'Coral Highlands',
    'Oroshi Kirin':'Hoarfrost Reach','Leshen':'Ancient Forest','Ancient Leshen':'Ancient Forest',
}

CATEGORY_DEFAULTS = {
    'Flying Wyvern':'Ancient Forest','Bird Wyvern':'Ancient Forest','Fanged Wyvern':'Ancient Forest',
    'Fanged Beast':'Ancient Forest','Brute Wyvern':"Elder's Recess",'Leviathan':'Coral Highlands',
    'Piscine Wyvern':'Coral Highlands','Amphibian':'Coral Highlands','Temnoceran':'Rotten Vale',
    'Neopteron':'Ancient Forest','Carapaceon':'Wildspire Waste','Herbivore':'Ancient Forest',
    'Wingdrake':'Coral Highlands','Lynian':'Ancient Forest','Elder Dragon':'Origin Isle',
    'Snake Wyvern':'Coral Highlands','Cephalopod':'Secluded Valley','Construct':'Origin Isle',
    'Unknown':'Guiding Lands'
}
KEYWORD_RULES = [
    (('snow','frost','ice','frozen','blizzard'), 'Hoarfrost Reach'),
    (('lava','magma','volcan','flame','pyre'), "Elder's Recess"),
    (('sand','desert','dune','cephalo'), 'Wildspire Waste'),
    (('coral','water','tide','ocean','abyssal','plesioth','ludroth'), 'Coral Highlands'),
    (('poison','acid','rotten','radobaan','girros','odogaron'), 'Rotten Vale'),
    (('gold','kulve','treasure','gilded'), 'Caverns of El Dorado'),
    (('elder','fatalis','alatreon','magala','malzeno','shara'), 'Origin Isle'),
    (('guardian','ruiner','siege'), 'Guiding Lands'),
]

def read_js_array(path: Path, variable: str):
    text = path.read_text(encoding='utf-8')
    m = re.search(r'window\.' + re.escape(variable) + r'\s*=\s*', text)
    if not m: raise RuntimeError(f'Could not find window.{variable} in {path.name}')
    start = text.find('[', m.end())
    if start < 0: raise RuntimeError(f'Could not find {variable} array')
    depth, in_string, escaped, end = 0, False, False, None
    for i in range(start, len(text)):
        ch = text[i]
        if in_string:
            if escaped: escaped = False
            elif ch == '\\': escaped = True
            elif ch == '"': in_string = False
        else:
            if ch == '"': in_string = True
            elif ch == '[': depth += 1
            elif ch == ']':
                depth -= 1
                if depth == 0: end = i + 1; break
    if end is None: raise RuntimeError(f'Unclosed array in {path.name}')
    source = text[start:end]
    # The small-monster database is JavaScript object-literal syntax and may
    # contain unquoted property names. Convert those keys to JSON safely.
    out = []
    i = 0
    in_string = False
    escaped = False
    previous_significant = ""
    while i < len(source):
        ch = source[i]
        if in_string:
            out.append(ch)
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == '"':
                in_string = False
            i += 1
            continue
        if ch == '"':
            in_string = True
            out.append(ch)
            previous_significant = ch
            i += 1
            continue
        if ch in "{,":
            out.append(ch)
            previous_significant = ch
            i += 1
            continue
        if ch.isspace():
            out.append(ch)
            i += 1
            continue
        if (ch.isalpha() or ch in "_$") and previous_significant in "{,":
            j = i + 1
            while j < len(source) and (source[j].isalnum() or source[j] in "_$"):
                j += 1
            k = j
            while k < len(source) and source[k].isspace():
                k += 1
            if k < len(source) and source[k] == ":":
                out.append(json.dumps(source[i:j]))
                i = j
                previous_significant = "K"
                continue
        out.append(ch)
        if not ch.isspace():
            previous_significant = ch
        i += 1
    cleaned = re.sub(r",\s*([}\]])", r"\1", "".join(out))
    return json.loads(cleaned)

def choose_locale(monster):
    name = str(monster.get('name', '')).strip()
    if name in OVERRIDES: return OVERRIDES[name]
    low = name.lower()
    for fragments, locale in KEYWORD_RULES:
        if any(fragment in low for fragment in fragments): return locale
    return CATEGORY_DEFAULTS.get(monster.get('category') or 'Unknown', 'Guiding Lands')

def build_assignments(monsters):
    result = {locale: [] for locale in LOCALES}
    seen = set()
    for monster in monsters:
        name = str(monster.get('name', '')).strip()
        if name and name not in seen:
            seen.add(name)
            result[choose_locale(monster)].append(name)
    return result

def render_config(assignments):
    lines = [
        '/* AUTO-GENERATED by install_monster_backgrounds.py.',
        '   Cross-game assignments are visual best-fit, not canonical habitat claims. */',
        'window.MONSTER_PAGE_BACKGROUNDS = {'
    ]
    for locale, image in LOCALES.items():
        lines.append(f'  {json.dumps(image)}: [ // {locale}')
        lines.extend(f'    {json.dumps(name, ensure_ascii=False)},' for name in assignments[locale])
        lines += ['  ],', '']
    lines += ['};', '']
    return '\n'.join(lines)

HELPERS = '''\n// Location backgrounds for monster detail pages.\nfunction getMonsterPageBackground(monsterName) {\n  const wanted = String(monsterName || "").trim().toLocaleLowerCase();\n  for (const [imagePath, names] of Object.entries(window.MONSTER_PAGE_BACKGROUNDS || {})) {\n    if ((Array.isArray(names) ? names : []).some(name => String(name).trim().toLocaleLowerCase() === wanted)) return imagePath;\n  }\n  return "";\n}\nfunction setMonsterPageBackground(monsterName) {\n  const dialog = document.querySelector("#detail");\n  if (!dialog) return;\n  const imagePath = getMonsterPageBackground(monsterName);\n  if (imagePath) { dialog.classList.add("has-monster-page-background"); dialog.style.setProperty("--monster-page-background", `url("${imagePath}")`); }\n  else { dialog.classList.remove("has-monster-page-background"); dialog.style.removeProperty("--monster-page-background"); }\n}\n'''
CSS_BLOCK = '''\n/* Location background layer behind monster detail content */\n#detail.has-monster-page-background::before { content:""; position:fixed; inset:0; z-index:0; pointer-events:none; background-image:linear-gradient(180deg,rgba(5,7,6,.48),rgba(5,7,6,.80)),var(--monster-page-background); background-size:cover; background-position:center; background-repeat:no-repeat; }\n#detail.has-monster-page-background .detail-art,#detail.has-monster-page-background .detail-copy,#detail.has-monster-page-background .close { position:relative; z-index:1; }\n'''

def patch_app(text):
    if 'function setMonsterPageBackground(' not in text:
        m = re.search(r'function\s+openDetail\s*\(\s*m\s*\)\s*\{', text)
        if not m: raise RuntimeError('Could not find openDetail(m) in app.js')
        text = text[:m.start()] + HELPERS + text[m.start():]
        m = re.search(r'function\s+openDetail\s*\(\s*m\s*\)\s*\{', text)
        text = text[:m.end()] + '\n  setMonsterPageBackground(m.name || m.display_name || m.monster_name);\n' + text[m.end():]
    return text

def patch_index(text):
    if 'monster-backgrounds.js' in text: return text
    m = re.search(r'(<script\s+src=["\']app\.js[^>]*></script>)', text)
    if not m: raise RuntimeError('Could not find app.js script tag in index.html')
    return text[:m.start()] + '<script src="monster-backgrounds.js?v=1"></script>' + text[m.start():]

def main():
    required = [INDEX, APP, CSS, LARGE_DATA, SMALL_DATA]
    missing = [p.name for p in required if not p.is_file()]
    if missing: raise SystemExit('Run from project root; missing: ' + ', '.join(missing))
    large = read_js_array(LARGE_DATA, 'MONSTER_DATA')
    small = read_js_array(SMALL_DATA, 'SMALL_MONSTER_DATA')
    assignments = build_assignments(large + small)
    index_text, app_text, css_text = INDEX.read_text(encoding='utf-8'), APP.read_text(encoding='utf-8'), CSS.read_text(encoding='utf-8')
    new_app, new_index = patch_app(app_text), patch_index(index_text)
    new_css = css_text if 'has-monster-page-background' in css_text else css_text.rstrip() + '\n' + CSS_BLOCK
    new_config = render_config(assignments)
    stamp = datetime.now().strftime('%Y%m%d-%H%M%S')
    for p in (INDEX, APP, CSS):
        shutil.copy2(p, p.with_name(p.name + '.backup-' + stamp))
    IMAGE_DIR.mkdir(parents=True, exist_ok=True)
    CONFIG.write_text(new_config, encoding='utf-8')
    APP.write_text(new_app, encoding='utf-8')
    INDEX.write_text(new_index, encoding='utf-8')
    CSS.write_text(new_css, encoding='utf-8')
    total = sum(map(len, assignments.values()))
    print(f'Installed background system for {total} unique monster names.')
    print(f'Large monsters: {len(large)} | Small monsters: {len(small)}')
    print('\nLocale assignment counts:')
    for locale, names in assignments.items(): print(f'  {locale}: {len(names)}')
    print('\nDownload these 11 images into assets/locations/:')
    for image in LOCALES.values(): print('  ' + Path(image).name)
    print('\nNo monster names need to be entered manually.')

if __name__ == '__main__': main()
