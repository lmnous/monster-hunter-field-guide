# PROJECT KNOWLEDGE — Monster Hunter Field Guide

> Repository: https://github.com/lmnous/monster-hunter-field-guide  
> Live site: https://lmnous.github.io/monster-hunter-field-guide/  
> Audited ref: `main`  
> Audit date: 2026-12-24  
> Scope: read-only source and repository-tree investigation. This document was created after the inspection; no existing project file was modified.

## 1. Project overview

Monster Hunter Field Guide is a static, client-rendered Monster Hunter encyclopedia / roster. It is served as a single-page site and has no framework build pipeline visible in the repository root. The page loads data scripts into browser globals, then `app.js` creates roster cards and detail content by manipulating the DOM.

The current site supports four catalog modes:
- Large monsters
- Small monsters
- Endemic life
- Monster Hunter Outlanders adventurers

The project combines several independently maintained datasets and many locally stored visual assets. Some icon, logo, and artwork sources are still external. The design is a black/OLED-oriented cinematic field guide with category-specific visual accents.

## 2. Repository inventory and folder structure

The recursive Git tree for `main` returned 959 total entries: 933 files and 26 directories, with `truncated=false`. GitHub reports roughly 169.5 MB of files in `assets/`. There is no `README.md`, `.gitignore`, or `package.json` at the root in the audited tree. No conventional build/test configuration was present in the inventory.

Top-level project files:

| Path | Purpose |
|---|---|
| `index.html` | Page markup, controls, detail dialog, script load order, styles link, favicon and page metadata. |
| `styles.css` | Main styling and responsive behavior; 1,881 lines. |
| `app.js` | Main browser runtime; data hydration, filters, rendering, card interactions, detail dialog, image candidates and rotating intro artwork. |
| `monster-data.js` | Large monster dataset; `window.MONSTER_DATA`. |
| `small-monster-data.js` | Small monster dataset; `window.SMALL_MONSTER_DATA`. |
| `endemic-life-data.js` | Endemic-life records; `window.ENDEMIC_LIFE_DATA`. |
| `outlanders-character-data.js` | Adventurer records; `window.OUTLANDERS_CHARACTER_DATA`. |
| `monster-family-data.js` | Curated variant/family classification; `window.MONSTER_FAMILY_DATA`. |
| `monster-backgrounds.js` | Name-to-background assignment map; `window.MONSTER_PAGE_BACKGROUNDS`. |
| `install_monster_backgrounds.py` | Generates the background assignment script from curated lists and local database inputs. |
| `import_endemic_images.py` | Imports local endemic icon/artwork from inboxes and updates endemic asset fields. |
| `format_monster_databases.py` | Pretty-prints large/small database arrays after creating timestamped backups. |
| `habitat-review.csv` | Review worksheet generated/used by habitat screenshot workflow. |
| `scripts/` | Artwork migration/organization, screenshot organization, Outlanders processing and encyclopedia-upgrade helpers. |
| `backups/` | Historical database/script backups. |
| `*.backup-* ` | Dated snapshots of prior app, HTML, CSS and data files. |

### Directory map

```
/
├── index.html
├── app.js
├── styles.css
├── monster-data.js
├── small-monster-data.js
├── endemic-life-data.js
├── outlanders-character-data.js
├── monster-family-data.js
├── monster-backgrounds.js
├── habitat-review.csv
├── format_monster_databases.py
├── import_endemic_images.py
├── install_monster_backgrounds.py
├── scripts/
│   ├── migrate_artwork.py
│   ├── migrate_small_artwork_browser.py
│   ├── organize_habitat_screenshots.py
│   ├── organize_outlanders_icons.py
│   ├── organize_small_artwork.py
│   ├── process_outlanders_art.py
│   └── upgrade_monster_encyclopedia.py
├── backups/
│   ├── artwork-migration/
│   └── organize_small_artwork (1).py
└── assets/
    ├── locations/
    ├── monsters/
    │   ├── large/
    │   ├── small/
    │   ├── endemic/
    │   │   ├── artwork/
    │   │   └── icon/
    │   ├── icons/
    │   └── inbox/
    ├── outlanders/
    │   └── inbox/processed/
    ├── ui/
    ├── weapons/
    ├── endemic-artwork/
    ├── endemic-icons/
    └── [logos, elemental SVGs, backgrounds and title artwork]
```

Tree inventory counts from GitHub:
- 933 files, 26 directories, recursive tree not truncated.
- 896 files under `assets/`, GitHub-reported total size 169,454,474 bytes.
- `assets/monsters/large/`: 253 files (50,686,836 bytes).
- `assets/monsters/small/`: 89 files (9,905,861 bytes).
- `assets/monsters/endemic/artwork/`: 200 files (75,927,952 bytes).
- `assets/monsters/endemic/icon/`: 199 files (952,272 bytes).
- `assets/locations/`: 11 locale background images.
- `assets/outlanders/`: character and bond-story images plus inbox staging files; 52 files in the directory subtree.
- `assets/ui/`: category icons and favicon artwork.
- `assets/weapons/`: 7 weapon PNGs plus `.gitkeep`.

The tree has 774 WebP, 106 PNG, 12 JPG, 7 SVG, 2 AVIF, 11 Python files and 7 primary JS source files; the remaining files include backups, reports and CSV data.

## 3. Runtime architecture and initialization

### Entry point and load order

`index.html` is the only HTML page in the repository. It contains the roster UI and one native HTML `<dialog id="detail">` for entity detail content. It loads `styles.css?v=103` and then these scripts in this order:

1. `outlanders-character-data.js?v=15`
2. `monster-data.js?v=11`
3. `small-monster-data.js?v=5`
4. `endemic-life-data.js?v=6`
5. `monster-backgrounds.js?v=2`
6. `monster-family-data.js?v=1`
7. `app.js?v=63`

Scripts are ordinary classic scripts, not modules. Each dataset registers a global on `window`; `app.js` expects those globals to exist before it executes.

### Initialization flow in app.js

At the end of `app.js`:
1. `all` is set to the concatenation of `MONSTER_DATA` and `SMALL_MONSTER_DATA`.
2. `initIntroMonsterShowcase()` initializes the rotating monster visual in the roster header.
3. Category buttons set `activeKind` and call `render()`.
4. `hydrate()` fills the game select, game-logo buttons and class select.
5. `setupAdvancedFilters()` builds origin, family and habitat choices and binds filter controls.
6. `setupCardParallax()` adds delegated pointer handlers to the grid.
7. `render()` paints the current catalog.

There is no page router or client-side route table. The current interaction model is a single page with in-memory filter state and a modal-like dialog.

### Important runtime state

- `activeKind`: currently selected catalog mode (`large`, `small`, `endemic`, `outlanders`).
- `sortMode`: `debut`, `name`, or `class`.
- `all`: concatenated large and small monster records.
- `filtered`: current large/small filtered records.
- DOM select values and selected options: search and filtering state.
- WeakMap caches: derived search fields/debut order, family records and habitat results.

No `localStorage` or `sessionStorage` access was found in the inspected `app.js`. Filters appear transient and are not persisted by this source.

## 4. Feature inventory

### Large monster database and cards

- Dataset: `monster-data.js`.
- Runtime: `app.js` `hydrate()`, `render()`, `artCandidates()`, `loadArtwork()`, `openDetail()`.
- Each record includes identity, classification, game appearances, an icon URL, local/remote artwork candidates, lore, source URL, elemental weaknesses and (for some records) elements.
- Cards show the artwork, a compact record index, class badge, icon badge, weakness icons and game-appearance count.
- The detail dialog shows art, name, category, game logos, lore and source link.
- The visible large-monster card styling is gold/warm-metal accented under the OLED theme.

Current record count parsed from the source: 271 large monster entries.

### Small monster database and cards

- Dataset: `small-monster-data.js`.
- Runtime shares the monster rendering pipeline; records are marked with `kind: "small"` and filtered through the small catalog mode.
- `SMALL_ART_FILES` inside `app.js` maps specific small monsters to preferred wiki render filenames/URLs, including variant aliases such as Radiant small monsters mapped to base species render candidates.
- `artCandidates()` prioritizes local assets, then mapped preferred candidates, then remaining remote `art_urls`; it tries PNG/WebP extension substitutions.
- The catalog is styled blue/ice-glass in CSS.

The data file was inspected, but a strict JSON parser rejected it at a trailing/JavaScript-style construct around line 2200; this is not proof that the browser's JavaScript cannot parse it. Treat its current syntax as JavaScript, not guaranteed strict JSON.

### Endemic life database

- Dataset: `endemic-life-data.js`, global `window.ENDEMIC_LIFE_DATA`.
- 200 records parsed successfully.
- Fields observed: `name`, `description`, `introduced`, `latest`, `icon_url`, `artwork_url`.
- Endemic mode filters by the selected game using `introduced` and `latest`, and text search matches name and description.
- Cards show artwork and icon badge, introduced game label and name.
- Detail view adapts endemic records into the shared dialog shape: description becomes lore; introduced/latest become game codes; a wiki list URL is generated.
- CSS gives endemic life a distinct ruby/red accent.
- `import_endemic_images.py` supports importing downloaded images from dedicated inbox paths and updating these data fields.
- Asset naming generally follows lowercase kebab-case.

The current data file provides both icon and artwork fields for all 200 records in the sampled structural validation; this does not confirm every on-disk referenced image renders correctly in browsers.

### Outlanders adventurer database

- Dataset: `outlanders-character-data.js`.
- Current source comment says roster as of 2026-12-23.
- Runtime `render()` has a separate branch for `activeKind === "outlanders"`; it does not use monster game/class/advanced filters.
- Character records contain `name`, `rarity`, `element`, `weapon`, optional `monster`, and long-form `lore`.
- The card renderer adds element, weapon and represented-monster icon badges when corresponding values/assets exist.
- Character artwork is resolved from `assets/outlanders/<slug>.webp`; bond story art is added after the lore text in detail view.
- Fated Adventurer has special dual male/female render presentation and two bond-story images.
- Character detail view reuses the shared detail dialog but changes headings/captions and hides game/source sections.
- The CSS has extensive Outlanders-specific card framing and per-character image-position rules.

The source was inspected; its JavaScript object literal uses unquoted property names and is not strict JSON. No browser parse/test was performed.

### Game selection and Browse by Game

- Game names and logo URLs are declared near the top of `app.js` in `GAME_NAMES` and `GAME_LOGOS`.
- `GAME_ORDER` controls the button ordering.
- `hydrate()` derives the set of games from monster titles plus endemic introduced/latest values and creates both the select options and logo buttons.
- Clicking a game button toggles the game select value and calls `render()`.
- `canonicalGameCode()` normalizes `MHWorld → MHW`, `MHRise → MHR`, and `MHRS → MHSB`.
- Endemic mode uses introduced/latest fields; large/small mode uses the `title` array.
- Some logos are local (for example title assets for Iceborne, Sunbreak and Stories) while other entries use remote URLs.

Potential dependency: changing a game code in data requires checking `GAME_NAMES`, `GAME_LOGOS`, `GAME_ORDER`, endemic code normalization, and any Python workflow game-order lists.

### Search, sort and basic filters

- Search input: `#search`; input listener calls `render()`.
- Game select: `#game`; change listener calls `render()`.
- Class select: `#class`; change listener calls `render()`.
- Sort button cycles `debut → name → class → debut`.
- Monster search fields are cached by `derivedMonsterData()` and include display name, raw name, aliases and category.
- Endemic search includes name and description.
- Outlanders search includes character name only.
- The slash key focuses search unless focus is already in an input/select.
- No pagination or virtual scrolling was seen; render clears and rebuilds card DOM for the filtered results.

### Advanced filters

Defined in `index.html` and built in `app.js`:
- Origin game: first item in `title` array.
- Elemental weakness: checks `weakness_elements` intersection.
- Confirmed habitat: currently derives only from World/Iceborne monster lore containing a literal location name.
- Form classification: from `MONSTER_FAMILY_DATA`.
- Related family: `familyId` grouping.

Functions: `setupAdvancedFilters()`, `applyAdvancedFilters()`, `updateAdvancedFilterSummary()`, `confirmedHabitats()`, `familyRecord()`, `familyType()`, `selectedValues()`.

The UI explicitly notes that status-ailment weaknesses, ecology tags and threat/rank levels are not present in the current source database. Habitat filtering is deliberately conservative and not a verified cross-game biome database.

### Monster family taxonomy

- Dataset: `monster-family-data.js`, global `window.MONSTER_FAMILY_DATA`.
- Maps names to `type`, `parent` and `familyId`.
- `familyRecord()` uses WeakMap caching; when a monster is missing from the map, it generates a fallback base record with a normalized family ID.
- Family select options are shown only for families represented by multiple entries.
- Classification values observed include base, subspecies, rare, variant, deviant, apex, special, origin, risen, guardian, radiant and crossover.
- The header comment says it covers current large and small monster records; exact referential coverage should be checked before expanding the taxonomy.

### Location background system

- Assets: 11 images under `assets/locations/`.
- Mapping: `monster-backgrounds.js`, global `window.MONSTER_PAGE_BACKGROUNDS`.
- `getMonsterPageBackground()` performs a case-insensitive name lookup over image-to-name arrays.
- `setMonsterPageBackground()` applies a layered black gradient and the selected image to `#detail`.
- Monster cards/endemic cards/Outlanders cards also derive subtle backgrounds from the same lookup in `render()`.
- The generated file explicitly states that cross-game assignments are visual best-fit, not canonical habitat claims.
- The installation helper is `install_monster_backgrounds.py`.

There is a separate workflow script `scripts/organize_habitat_screenshots.py` and `habitat-review.csv`. The script's docstring says its apply mode produces `monster-location-data.js` and `window.MONSTER_LOCATION_DATA`, but the current HTML loads `monster-backgrounds.js` and the runtime reads `MONSTER_PAGE_BACKGROUNDS`. Treat this as a separate/incomplete workflow unless additional wiring is introduced.

### Cinematic header / rotating showcase

- HTML: `.intro-row`, `#introMonsterArt`, `#introMonsterName`.
- JS: `initIntroMonsterShowcase()`.
- Builds a pool of entities with artwork; prefers local art when at least eight local entries exist.
- Chooses a random image, probes it with `new Image()`, transitions it into the header and updates uppercase monster name.
- Rotates every 6.5 seconds using `window.setInterval()`.
- CSS comments identify the cinematic roster header section.
- Preserve the existing main website title/header unless the user explicitly authorizes a change.

### Cards, parallax and elemental aura

- Main cards are built in `render()`; the grid uses delegated pointer events for parallax.
- `setupCardParallax()` changes `--parallax-x` and `--parallax-y` on portrait artwork. It ignores non-mouse pointer types and exits for reduced-motion preference.
- `applyMonsterElementAura()` reads the monster's `elements` array (not `weakness_elements`) and writes an aura CSS variable/class on the card.
- CSS comments around lines ~1,583–1,700 describe cursor-following parallax, elemental nameplate aura, slow large-monster artwork pan, and frosted nameplates.
- Aura is intended to affect the nameplate rather than the art.
- Outlanders card art uses per-character image positioning; the Fated Adventurer uses a special layered two-character composition.

### Design system

The stylesheet is a long cascade with historical/iterative overrides. Use the final matching selectors and specificity, not just the first declaration.

- Palette root begins with dark forest/olive colors, then a journal-style restyle, then an explicit OLED override around line 108: `--paper:#000`, `--panel:#0a0a0a`, warm gold/olive accents, dark color scheme.
- Typography uses Google Fonts loaded in HTML: Cinzel, Barlow Condensed, DM Mono and DM Sans.
- Large monsters use warm gold/metal accents.
- Small monsters use blue/ice-glass accents.
- Endemic life uses red/ruby accents.
- Outlanders shares the monster-card frame and uses rarity, weapon, element and represented-monster badges.
- Frosted-glass surfaces use transparency and backdrop filters with reduced-transparency fallbacks.
- CSS includes reduced-motion handling.
- Responsive behavior is implemented with breakpoints around 900px, 760px, 700px, 650px, 560px and 380px, plus tablet orientation and coarse-pointer conditions.
- The detail dialog has accumulated several overrides for viewport sizing, art/text separation, habitat backgrounds and Outlanders dual-character layout.

Do not casually reorder or consolidate CSS: there are numerous late overrides that intentionally win over earlier declarations.

## 5. Data model reference

### Large monster

Fields observed in `monster-data.js`:
- `monster_id`: stable record identifier string.
- `name`: display name.
- `category`: taxonomy category.
- `title`: array of game codes.
- `icon_url`: icon path or external URL.
- `art_url`: preferred art path/URL.
- `art_urls`: candidate array.
- `lore`: descriptive source text, sometimes augmented with field-reading and appearance sections.
- `lore_url`: profile/source URL.
- `weakness_elements`: elemental weaknesses.
- `elements`: monster's own element(s), used for aura.
- Additional fields can exist; inspect individual records before writing scripts.

### Small monster

Common fields mirror large-monster fields, with `kind: "small"`. Art mapping may be overridden by `SMALL_ART_FILES` in `app.js`. Avoid assuming every record has all large-monster fields.

### Endemic life

`name`, `description`, `introduced`, `latest`, `icon_url`, `artwork_url`. The runtime synthesizes the shape needed by `openDetail()`.

### Outlanders character

`name`, `rarity`, `element`, `weapon`, `monster` (nullable), `lore`. Asset references are mostly built from slugs in the renderer rather than stored image fields.

### Family record

`name → { type, parent, familyId }`. Keys are entity names; the value carries classification and family identity.

### Background mapping

`image path → [entity names]`. It is not an entity-ID mapping and has no direct canonical habitat semantics. Name spelling must match the display names (case-insensitive lookup).

## 6. Asset management and naming conventions

### Main asset paths

- Large artwork: `assets/monsters/large/<slug>.<ext>`.
- Small artwork: `assets/monsters/small/<slug>.<ext>`.
- Endemic artwork: `assets/monsters/endemic/artwork/<slug>.<ext>`.
- Endemic icon: `assets/monsters/endemic/icon/<slug>.<ext>`.
- Small Outlanders monster icons: a separate `assets/monsters/icons/` folder (also includes an organizer report).
- Outlanders character renders/bond stories: `assets/outlanders/<character-slug>.webp` and `<character-slug>-bond-story.webp`; Fated Adventurer has male/female special filenames.
- Locale backgrounds: `assets/locations/<locale-slug>.jpg`.
- Category icons: `assets/ui/{large-monster,small-monster,endemic-life,outlanders}.webp`.
- Element icons: `assets/element-{fire,water,thunder,ice,dragon}.svg`.
- Weapon icons: `assets/weapons/MHWI-*_Icon_Rare_2.png`.
- Branding: `assets/weblogo.png`, title/logo art under `assets/`.

### Staging inboxes

- `assets/monsters/inbox/`: downloaded small monster artwork and Outlanders icons; contains the current favicon source file `72px-MHWilds-Head_Icon_Base.webp`.
- `assets/monster/endemic/icon/inbox/` and `assets/monster/endemic/artwork/inbox/`: singular `monster` staging tree used by the current endemic importer comments/config.
- `assets/outlanders/inbox/`: character renders/bond art; processed files are retained under `processed/`.
- `assets/locations/inbox/` is referenced by the habitat screenshot organizer but was not present as a populated directory in the current tree.

### Observed asset-path inconsistency

The Endemic dataset includes at least one record (Amstrigian) using legacy `assets/endemic-icons/` rather than the primary `assets/monsters/endemic/icon/` directory. A corresponding legacy image exists in `assets/endemic-icons/`, and a matching artwork also exists in the legacy `assets/endemic-artwork/` directory as well as the primary endemic artwork directory. This may be intentional transitional compatibility; do not move or delete without auditing all references.

The current favicon source is in the repository at `assets/monsters/inbox/72px-MHWilds-Head_Icon_Base.webp`; `index.html` references it with a WebP MIME type and query suffix. It is an inbox file but is deliberately referenced by the page.

### Image candidate resolution

- `imageUrl()` returns local URLs unchanged; remote URLs (except Monster Hunter Wiki Special:FilePath) are wrapped through `images.weserv.nl`.
- `artCandidates()` prioritizes local candidates, then a preferred small-artwork map, then remaining record `art_urls`, then `art_url`; it also adds PNG/WebP substitutions.
- `loadArtwork()` retries sequentially after image errors.
- Some game logos, monster icons and data-supplied image candidates remain external. A successful source-tree match is not equivalent to a browser render check.

## 7. Automation and maintenance scripts

All scripts were inspected at least at the header/configuration or principal flow level; not all were executed.

| Script | Purpose / side effects |
|---|---|
| `format_monster_databases.py` | Reads `monster-data.js` and `small-monster-data.js`, writes timestamped backups, rewrites arrays as indented JSON. Mutating; only use deliberately. |
| `import_endemic_images.py` | Reads icon/artwork inboxes, matches longest normalized endemic name, moves or copies assets, updates `endemic-life-data.js`, backs up dataset; supports `--dry-run` and `--copy`. |
| `install_monster_backgrounds.py` | Reads large/small datasets and site files; generates `monster-backgrounds.js` and connects it to the page. Mutating; inspect full apply logic before running. |
| `scripts/migrate_artwork.py` | Downloads candidate large/small art URLs, validates file signatures and size, updates datasets with backups; dry-run by default, `--apply` mutates. Does not bypass access controls. |
| `scripts/migrate_small_artwork_browser.py` | Visible Selenium/Chrome download workflow for small art, preview by default and `--apply` to download/update; requires Selenium and json5. |
| `scripts/organize_habitat_screenshots.py` | Generates/updates `habitat-review.csv`; `--apply` copies screenshots and writes `monster-location-data.js`. This mapping is not wired to the current page's loaded background module. |
| `scripts/organize_outlanders_icons.py` | Preview by default; `--apply` copies icon files from `assets/monsters/inbox/` and updates `small-monster-data.js`, with backups. Uses json5. |
| `scripts/organize_small_artwork.py` | Preview by default; `--apply` moves matched files to `assets/monsters/small/` and updates small dataset; uses json5 and reads override mapping in app.js. |
| `scripts/process_outlanders_art.py` | Uses Pillow to normalize downloaded Outlanders renders to WebP in `assets/outlanders/`, moving source files into `processed/`; fixed character slug table. |
| `scripts/upgrade_monster_encyclopedia.py` | Preview by default, `--apply` intended to add encyclopedia detail panel markup/CSS/JS without rewriting monster records. Do not run without inspecting the exact patch target and current state. |
| `backups/organize_small_artwork (1).py` | Historical copy of small-artwork organizer, not the active script path. |
| `backups/artwork-migration/*.bak` | Historical backups; retain as recovery material. |

Reports:
- `small-artwork-inbox-report.txt`: reports ten small-artwork files moved and linked.
- `small-artwork-migration-report.txt`: records several failed small-artwork retrievals (Aptonoth, Baggi, Barnos, Baunos); reflects a prior run, not necessarily current state.
- `small-monster-icons-report.txt`: reports nine Outlanders small-monster icons copied and linked.

## 8. Dependencies and external services

No package manager manifest was found at repository root. Browser runtime dependencies:
- Google Fonts: Cinzel, Barlow Condensed, DM Mono, DM Sans.
- External image origins in data and `GAME_LOGOS`: raw GitHub, Monster Hunter Wiki / Fandom static image host, stickpng and other image hosts.
- `images.weserv.nl` is used as a remote image proxy for most ordinary HTTP(S) image URLs.
- Native browser APIs: DOM, `<dialog>`, `WeakMap`, `matchMedia`, `Image`, pointer events, `requestAnimationFrame`, `setTimeout`, `setInterval`.
- Python scripts optionally use Pillow, Selenium and json5 depending on the workflow.

No application-side fetch/XHR API data loading was found in the inspected runtime; datasets are bundled as JS files loaded by HTML.

## 9. Code quality, technical debt and risk register

These are source-inspection findings, not confirmed live-site failures.

### Higher-priority risks

1. **Large CSS cascade:** 1,881 lines with repeated overrides for the dialog, background, cards and header. A change to a selector can be superseded by later declarations; inspect computed cascade and test across breakpoints before editing.
2. **External asset fragility:** image proxy, wiki hosts and remote logos can fail, rate-limit or change. The source includes fallback/retry logic for some artwork, but not every image path has an equally robust fallback.
3. **Name-based relationships:** family and background mapping use entity names. Renames and punctuation variants can silently break associations.
4. **Mixed entity schemas:** large/small, endemic and adventurer modes are rendered differently. Avoid forcing all data into one schema without compatibility adapters.
5. **Mutable asset scripts:** most organizer/migration scripts can move/copy images and rewrite JS databases. Preview modes are safer, but confirm the script's exact operations before apply.
6. **Habitat workflow mismatch:** screenshot organizer writes a different mapping/global name from the one currently loaded and read by the page.
7. **Potential runtime content injection:** several cards are assembled using template strings assigned to `innerHTML`, including values from local data. Future imported/untrusted data should be escaped or inserted with text nodes to avoid injection.
8. **No visible automated tests/build:** no package manifest, test suite, bundler configuration or CI workflow appeared in the recursive tree inventory.

### Additional concrete observations

- `index.html` favicon points to a path under the staging inbox. The file exists, but a future inbox cleanup could unintentionally break the favicon.
- `index.html` has `type="image/webp"` for that favicon. Preserve the actual format if the file changes.
- `render()` rebuilds the grid with `innerHTML = ""` and new elements on every filter update. This is straightforward but can become costly as catalogs grow.
- The detail dialog uses repeated `innerHTML` updates and conditional structure for different entity types; stale image state/hidden state should be considered when modifying transitions.
- `openDetail()` currently assigns a game holder twice in the adventurer branch (duplicate clear operation). This is harmless-looking but illustrates hand-edited code accumulation.
- `initIntroMonsterShowcase()` creates a permanent interval and has no teardown; acceptable for a one-page lifetime, but beware if the page later becomes a routed SPA.
- `confirmedHabitats()` treats any exact string occurrence of a locale name in lore as evidence. The UI restricts this to MHW/MHWI and labels it confirmed, but literal text matching can still produce false positives/negatives.
- `GAME_NAMES`, `GAME_LOGOS` and `GAME_ORDER` are separate manually maintained lists.
- The game-logo failure handler replaces a broken logo with text, but it depends on a network request reaching an error state.
- Current CSS intentionally targets touch/coarse-pointer and tablet orientation separately; desktop-only testing is insufficient.

### Integrity checks not completed

No exhaustive automated cross-reference of every entity asset URL against all 896 asset files was executed. No visual image decoding or browser network test was completed. No JavaScript lint, security scanner, dependency audit, responsive browser test or accessibility audit was run. The 200 endemic records were parsed and structurally checked for nonempty icon/artwork URL fields; this does not prove all image URLs return successfully. Some other data files use JavaScript object-literal features and were not strict-JSON parseable by a basic JSON parser.

## 10. Safe development workflow

### Before changing anything

1. Fetch the latest `main` version of all affected files; do not rely on a remembered snapshot.
2. Identify the rendering path and data source for the target entity type.
3. Trace all consumers of the affected field, selector, global or asset path.
4. Check any script that could generate or overwrite the target file.
5. Compare existing backup files only as historical context, not as current source of truth.
6. Keep the main website title/header unchanged unless the owner explicitly requests otherwise.

### Adding a new monster record

1. Inspect neighboring records in `monster-data.js` or `small-monster-data.js`.
2. Preserve the correct schema, game-code spellings and arrays.
3. Add local art in the matching large/small directory using the existing lowercase kebab-case convention where possible.
4. Verify `art_url`, `art_urls`, `icon_url`, weakness and lore fields independently.
5. Add/update family taxonomy in `monster-family-data.js` if it is a classified form.
6. Check background map only if an appropriate visual mapping is intended; assignments are explicitly best-fit rather than canonical.
7. Check game name/logo/order tables if introducing a game code.
8. Validate the resulting record and its card/detail view without changing unrelated files.

### Adding an endemic-life record

1. Follow the endemic schema and fill `introduced` / `latest` with canonical game codes.
2. Store icon and artwork separately under `assets/monsters/endemic/icon/` and `assets/monsters/endemic/artwork/`.
3. Update `icon_url` and `artwork_url` with exact paths.
4. Check the legacy `assets/endemic-icons/` and `assets/endemic-artwork/` references before moving shared/older files.
5. Confirm endemic game filtering, card display and shared dialog adaptation.

### Adding an Outlanders adventurer

1. Add a character record using existing `rarity`, `element`, `weapon`, `monster` and `lore` conventions.
2. Add render as `assets/outlanders/<slug>.webp`; bond story uses `<slug>-bond-story.webp`.
3. If Fated Adventurer or another special layout is requested, inspect both the renderer branch and CSS override tail.
4. Add any required element/weapon/monster icons using the same badge conventions.
5. Check both catalog card and detail dialog at desktop, mobile and tablet sizes.

### Modifying filters or search

1. Identify which catalog mode consumes the filter. Current advanced monster filters do not apply to endemic or Outlanders modes.
2. Update UI element IDs in `index.html`, setup/listener logic, filter predicate and active-chip summary together.
3. Reconcile game code aliases across `GAME_NAMES`, `GAME_LOGOS`, `GAME_ORDER`, and `canonicalGameCode()`.
4. Preserve current defaults and make sure Clear Advanced Filters resets all related controls.

### Modifying visual design

1. Preserve the title/header and existing category palettes unless specifically authorized.
2. Read all later CSS overrides for the selector being changed.
3. Prefer a narrowly scoped selector for the target mode/component.
4. Check reduced-motion and reduced-transparency fallbacks.
5. Check the documented breakpoints, portrait/landscape tablet rules and coarse-pointer behavior.
6. Verify the dialog on both short and tall viewport heights.

### Changing image workflows

1. Inspect the script first; some use `--apply` for irreversible moves/copies/data edits.
2. Run preview/dry-run first and review all matched/unmatched/conflict lines.
3. Never overwrite an existing asset without byte-level comparison or a deliberate backup.
4. Preserve inbox/processed sources unless explicitly approved for cleanup.
5. Verify actual image signatures, not only extensions.
6. Update the data URL and verify it matches the final repository path.

## 11. Important functions quick reference

| Function / symbol | Responsibility |
|---|---|
| `pretty(raw)` | Display name accessor. |
| `matchesLarge(m)` | Distinguishes non-small records. |
| `confirmedHabitats(m)` | Lore-string habitat extraction for MHW/MHWI, cached. |
| `familyRecord(m)` / `familyType(m)` | Family metadata lookup and fallback. |
| `derivedMonsterData(m)` | Caches search fields and first-game sort index. |
| `setupAdvancedFilters()` | Builds dynamic advanced filter choices and listeners. |
| `applyAdvancedFilters(list)` | Applies origin, element, habitat, form and related-family filters. |
| `updateAdvancedFilterSummary()` | Updates active count and filter chips. |
| `SMALL_ART_FILES` | Preferred external artwork mapping and variant aliases for small monsters. |
| `artCandidates(m)` | Builds local/remote image fallback sequence. |
| `loadArtwork(img,m,hideOnFailure)` | Sequential detail art loader. |
| `canonicalGameCode(code)` | Normalizes legacy game code names. |
| `imageUrl(url)` | Rewrites remote image URLs through the image proxy. |
| `setupCardParallax()` | Delegated pointer-driven card art offset. |
| `applyMonsterElementAura(card,monster)` | Applies monster element aura variables/classes. |
| `hydrate()` | Creates game/class controls and logo buttons. |
| `render()` | Main catalog-mode rendering and filtering. |
| `getMonsterPageBackground(name)` | Finds background from name-based mapping. |
| `setMonsterPageBackground(name)` | Sets/removes dialog background layer. |
| `openDetail(m)` | Populates shared dialog for monster, endemic or adventurer. |
| `initIntroMonsterShowcase()` | Rotates local/remote monster art in header. |

## 12. Audit boundaries and confidence

Inspected directly:
- Full recursive Git tree and file metadata.
- Full `index.html`.
- Full `app.js` (492 lines).
- Full `styles.css` (1,881 lines) section/comment/breakpoint map.
- Main monster, endemic, Outlanders and family datasets (selected full reads/structural inspection).
- Location map source.
- Core image import/migration/organization scripts and backup/report materials.

Not verified:
- Actual browser rendering or live-site behavior.
- Every image's decoded bytes or HTTP status.
- Exhaustive path validation for all monster and small-monster records.
- Script execution outcomes on a local checkout.
- Security scanning, automated tests, performance profiling, all device sizes, and accessibility conformance.
- Any private/untracked local files not present on the public GitHub `main` tree.

The findings in this document are an engineering map of the audited repository snapshot, not a guarantee that every external image, feature or runtime interaction currently works.
