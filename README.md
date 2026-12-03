# cra-world-map

**English** · [Deutsch](README.de.md)

Claude Code plugin for a world map dashboard: which countries have adopted or are preparing cybersecurity regulations similar to the EU Cyber Resilience Act (CRA) that apply to **industrial machinery**?

The dashboard shows:
- a world map coloured by status (in force, adopted, draft, voluntary)
- key figures, including the next deadline and the number of countries with regulation in preparation
- details per country with key obligations, deadlines and primary source
- initiatives in preparation with their procedure status
- regulations not considered, with the rationale

> Informational overview without claim to completeness; not legal advice.

**Languages:** German and English. The dashboard follows the viewer's browser/system language (German for `de`, English otherwise) and has a DE/EN toggle in the top right corner; `?lang=en` forces English. The country list follows the operating system's display language; override it with `--sprache en` or the environment variable `CRA_MAP_SPRACHE=en`. Claude replies in the user's language.

![Dashboard with key figures, world map and tables of regulations in force and planned (data as of 2026-12-03, German view)](docs/screenshot.png)

*Screenshot data as of 2026-12-03 (German view).*

## Installation

In Claude Code:

```
/plugin marketplace add fweyhm/cra-world-map
/plugin install cra-world-map@cra-world-map
```

To test locally from a cloned repository:

```
claude --plugin-dir <path to the cloned repository>
```

## Usage

| Command | Effect |
|---|---|
| `/cra-map country <country>` | All recorded regulations for a country as a list with links to the sources (e.g. `/cra-map country Germany`, `/cra-map country UK`, `/cra-map country CHE`) |
| `/cra-map agreements [machinery\|cra]` | Countries outside the EU where compliance with the Machinery Regulation and/or the CRA gives market access via agreements (EEA, customs union with Türkiye, etc.). Also available in the dashboard as map views, e.g. `?ansicht=mvo`. Cases marked "⚖ Legal review" carry a concrete question for the legal department (hatched in red on the map) |
| `/cra-map news [machinery\|cra]` | News from the last 30 days on the Machinery Regulation and the CRA (also shown in the dashboard). Secondary sources such as trade press are marked |
| `/cra-map news refresh` | Research news for the last 30 days and present them for approval; also runs as a weekly scheduled task if set up |
| `/cra-map pdf [regulations\|machinery\|cra]` | Export map, key figures and tables as PDF (A4 landscape) via headless Edge/Chrome. The dashboard also has a "PDF / Print" button |
| `/cra-map agreements refresh` | Research the agreements again and present changes for approval |
| `/cra-map refresh` | Full update: check all entries, search for new initiatives, present changes for approval, apply them, render and update the published dashboard |
| `/cra-map` or `/cra-map render` | Validate the dataset and generate the dashboard |
| `/cra-map update <country>` | Research a single country or jurisdiction again |
| `/cra-map review` | List unverified or outdated entries |

Every command also has a German variant (`land`, `abkommen`, `aktualisieren`); see [README.de.md](README.de.md). English variants make Claude reply in English. Changes to the dataset are always shown as a proposal first and written only after approval.

## Structure

| Path | Purpose |
|---|---|
| `.claude-plugin/plugin.json` | Plugin manifest |
| `.claude-plugin/marketplace.json` | Marketplace entry for installation from GitHub |
| `commands/cra-map.md` | `/cra-map` command |
| `skills/cra-landscape/SKILL.md` | Workflow, principles, data schema, status definitions |
| `skills/cra-landscape/data/regulations.json` | Curated dataset (single source of truth; German texts with an English block `en`) |
| `skills/cra-landscape/assets/map-template.html` | Dashboard template (D3) |
| `skills/cra-landscape/assets/countries-50m.json` | Map data ([world-atlas](https://github.com/topojson/world-atlas) 2.0.2, Natural Earth) |
| `skills/cra-landscape/scripts/render.py` | Validation and rendering |
| `skills/cra-landscape/scripts/apply_changes.py` | Preview and application of change proposals |
| `skills/cra-landscape/scripts/list_country.py` | Country list with sources as Markdown |
| `skills/cra-landscape/scripts/list_agreements.py` | Recognition via agreements as Markdown |
| `skills/cra-landscape/scripts/export_pdf.py` | PDF export of the dashboard |
| `skills/cra-landscape/scripts/list_news.py` | News feed as Markdown |
| `agents/news-scout.md` | Research of news on the Machinery Regulation and the CRA |
| `agents/regulation-researcher.md` | Source-backed verification and research per jurisdiction |
| `agents/regulation-scout.md` | Search for new initiatives |
| `proposals/` | Change proposals per update |
| `publikation.json` | URL of the published dashboard |

## Rendering without Claude

Requirement: Python 3.10 or later, no additional packages.

```
python skills/cra-landscape/scripts/render.py
python -m http.server 8765 --directory dist
```

Then open `http://localhost:8765/cra-dashboard.html` (append `?lang=en` for English). The map data is loaded via `fetch` and therefore does not work over `file://`.

Review view including unclear cases:

```
python skills/cra-landscape/scripts/render.py --applicability yes,partly,to_check
```

List a country's regulations with sources:

```
python skills/cra-landscape/scripts/list_country.py Switzerland --lang en
python skills/cra-landscape/scripts/list_country.py DEU --applicable-only --file list-germany.md --lang en
```

Options: `--applicable-only`, `--no-details` (table only), `--file` (write to file), `--lang de|en|auto`.

List recognition via agreements:

```
python skills/cra-landscape/scripts/list_agreements.py --only machinery --lang en
```

Export as PDF (A4 landscape; needs Edge, Chrome or Chromium and internet access for D3):

```
python skills/cra-landscape/scripts/export_pdf.py --view machinery --lang en
python skills/cra-landscape/scripts/export_pdf.py --view cra --lang en --file cra-recognition.pdf
```

Without `--file` the PDF goes to `dist/cra-karte-<view>-<lang>.pdf`. If the browser is not found, set its path in `CRA_MAP_BROWSER`. Alternatively use the "PDF / Print" button in the dashboard and choose "Save as PDF".

Preview and apply a change proposal:

```
python skills/cra-landscape/scripts/apply_changes.py proposals/<file>.json
python skills/cra-landscape/scripts/apply_changes.py proposals/<file>.json --apply [--only 1,3,eu-cra]
```

`--apply` applies the proposal; `--only` restricts it to the given numbers or ids. All options also have German names (`--sprache`, `--nur-anwendbar`, `--ohne-details`, `--datei`, `--nur`, `--anwenden`, `--anwendbarkeit`, `--ansicht`).

## Data status

The dataset currently covers, among others, the EU CRA, the EU Machinery Regulation and its incorporation into the EEA Agreement, the Turkish Machinery Safety Regulation, JC-STAR (Japan) and initiatives in Switzerland and the United Kingdom. Entries with `geprueft_am = null` have not yet been fully verified against the primary source and are marked as unverified in the dashboard.

## Third-party licences

- Map data: world-atlas (ISC licence), based on Natural Earth (public domain)
- D3 and topojson-client are loaded at runtime from cdnjs and jsDelivr (ISC licence)
