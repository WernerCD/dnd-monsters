# Monster Lookup

Every creature in the free System Reference Documents, with full stat blocks, for 2014 and 2024 D&D 5e rules.

**Live:** https://wernercd.github.io/dnd-monsters/ · part of the [D&D Toolbox](https://wernercd.github.io/dnd/) · [Changes](https://wernercd.github.io/dnd-monsters/changes.html)

## Features
- The whole SRD bestiary: 325 creatures from SRD 5.1 (2014) and 331 from SRD 5.2 (2024), with an edition switch. Creatures in both editions show a tab for each in their stat block.
- Search by name. Filter by challenge rating range, type, size, alignment, damage resistances, immunities and vulnerabilities, condition immunities, legendary or lair, and fly, hover, swim, burrow or climb speeds. Every filter option shows how many creatures it would leave.
- Sort by name, CR or hit points.
- Full stat blocks in each edition's layout: 2014 saving throws and Challenge line, 2024 initiative, Mod/Save table and lair XP; legendary actions with their intro.
- Star creatures (saved in this browser) and show only the starred ones.
- The link keeps every filter, and an open stat block has its own link (`?m=<id>`).
- A creatures-by-CR bar chart for the current filter (shared `DndPlot`).
- Encounter builder (`#encounter`): add creatures from the list or a stat block, with counts; the party comes from the hub's Party page (`dnd.party`) or is set by hand. Shows total XP, 2014 adjusted XP, the budget or threshold bars and a difficulty line, using the 2024 DMG XP budgets per character or the 2014 DMG thresholds and encounter multipliers. Saved in `dnd.encounter`, shareable (`#encounter&c=<id>:<n>,...&p=<n>x<level>`), printable with every stat block.
- Dice and links (shared `dice.js`/`links.js`): stat block numbers roll; spell lists are put in italics by the data build so they link to the Spell Planner; conditions link to the Rules Reference; the encounter builder rolls initiative.
- Initiative tracker (`site/fight.js`): turn order with rounds, per-copy HP, damage and healing, condition chips linked to the Rules Reference, defeated creatures skipped, the party added from the shared characters. Saved in `dnd.encounter.fight`.
- Custom creatures from the user's own books (name, CR, AC, HP; optional initiative, type, size), saved only in this browser (`mon.custom`). They count toward XP, join the tracker and travel in the encounter link (`&x=`). No non-SRD stat blocks are shipped or fetched.
- Works offline after one visit (shared `sw.js`/`offline.js`, `site/offline.json`), with app icons and a link preview.
- `site/search.json` (built by `tools/build_data.py`) feeds the hub's "Search every tool" box; each entry opens its stat block.

## Data and copyright
- Stat blocks come only from the System Reference Documents 5.1 and 5.2 (CC BY 4.0), retrieved through the [Open5e](https://open5e.com) API (`source/open5e-srd-2014.json`, `source/open5e-srd-2024.json`).
- Open5e's v2 data drops the 2014 subtypes and legendary action intros, so those come from its v1 API (`source/open5e-v1-srd-2014.json`). It also lists every 2024 Tiny creature and every "Medium or Small" humanoid as Small, so 2024 sizes and lair XP come from the [5e-bits database](https://github.com/5e-bits/5e-database) (`source/5e-bits-srd-2024.json`). Both are SRD content too.
- 2024 legendary action uses are 3, or "3 (4 in Lair)" for creatures with a lair, as in SRD 5.2.
- **Sources bar** (shared `sources.js` v2.0, hub STYLE 6n): every creature is in one licence class, ticked in `#licCtl` (`?lic=std.facts.ogl.third`, `dnd.lic.dnd-monsters`; default Standard only; an old `ob=1` link turns on facts):
  - `std`: the SRD 5.1 / 5.2 stat blocks built from `source/`.
  - `facts`: creatures from other official books (the Monster Manuals and adventures), **facts only** (name, CR, size, type, alignment, AC, HP, initiative, environment, book and page), from `data-src/other-monsters.json` (dnd-superset `tools/export_site.py monsters`: WotC books only, nothing known only from the Roll20 scrape, no creature the SRD already has; facts from Kobold+ Fight Club (MIT) and the Toolbox's own notes). They open a facts card that names the book and page.
  - `ogl` / `third`: full third-party stat blocks (OGL 1.0a: Tome of Beasts 1-3, Creature Codex, Monstrous Menagerie, Tal'Dorei; CC BY 4.0: Black Flag SRD) from `data-src/lic-ogl.json` / `lic-third.json` (dnd-superset `tools/export_site.py lic`). The build writes `site/data/lic-<class>.json`, fetched only when ticked (and when a saved encounter needs one), and puts counts, books and Section 15 lines in `monsters.json` `lic` for the bar's counts and **Credits** (full OGL text in `sources.js`).
  - `private`: shown only after a reader loads their own private pack file (Credits > Private pack, kept in IndexedDB); a facts card then shows that text, marked private. The site carries none of it.
  - The **Book** filter (`bk=`) is always available, grouped by `DndSources` groups. Third-party creatures are left out of `search.json`. Don't edit the data-src files by hand: change the superset and re-export.
- Stars, the encounter, the fight and custom creatures are stored only in your browser (`localStorage`); nothing is sent anywhere.

## Layout
| Path | What |
|---|---|
| `site/` | The static site (HTML/CSS/JS, no build step): `index.html`, `changes.html`, `404.html` |
| `site/data/monsters.json`, `site/search.json` | Generated data and the hub search list, rebuilt by CI on every push |
| `site/encounter.js` | The encounter builder and custom creatures |
| `site/fight.js` | The initiative tracker |
| `site/statblock.js`, `sw.js`, `offline.js` | Shared D&D Toolbox files: stat block, offline cache |
| `tools/build_data.py` | Builds the data from `source/` and `data-src/` |
| `tools/fetch_source.py` | Refreshes `source/` from Open5e and 5e-bits (run by hand) |
| `source/` | Raw SRD exports |
| `data-src/other-monsters.json` | Other-book creatures, facts only (generated by dnd-superset) |
| `data-src/lic-ogl.json`, `lic-third.json` | Third-party creatures with full text, OGL 1.0a / CC BY 4.0, with credits (generated by dnd-superset) |
| `site/sources.js` | Shared (hub `shared/`): book table, Sources bar, badges, credits, private pack loader |
| `tools/check_site.py` | Smoke check of the pages and data (shared D&D Toolbox file) |
| `tools/smoke_test.py` | Browser test suite in Playwright (shared D&D Toolbox file) |
| `tests/site_test.py` | This site's own browser checks: counts, filters, stat block links, 2024 sizes, chart, stars |

## Run locally
```bash
python tools/build_data.py
python -m http.server 8765 --directory site
```
Checks (CI runs the same before every deploy): `python tools/check_site.py` and `python tools/smoke_test.py` (needs `pip install playwright` and `python -m playwright install chromium`). Every push to `main` builds the data, runs both and deploys to GitHub Pages via `.github/workflows/pages.yml`.

## Credits and license
- Code: MIT, see [LICENSE](LICENSE).
- This work includes material from the System Reference Document 5.1 and 5.2 by Wizards of the Coast LLC, available at https://dnd.wizards.com/resources/systems-reference-document, licensed under the Creative Commons Attribution 4.0 International License (https://creativecommons.org/licenses/by/4.0/legalcode).
- Unofficial fan content. Not affiliated with or endorsed by Wizards of the Coast.
