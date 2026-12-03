# cra-world-map

[English](README.md) · **Deutsch**

Claude-Code-Plugin für ein Weltkarten-Dashboard: Welche Länder haben Cybersicherheitsregularien ähnlich dem EU Cyber Resilience Act (CRA) erlassen oder in Vorbereitung, die auf **industrielle Maschinen** anwendbar sind?

Das Dashboard zeigt:
- eine Weltkarte, eingefärbt nach Status (in Kraft, verabschiedet, Entwurf, freiwillig)
- Kennzahlen, darunter den nächsten Stichtag und die Zahl der Länder mit Regelung in Vorbereitung
- Details je Land mit Kernpflichten, Stichtagen und Primärquelle
- Vorhaben in Vorbereitung mit Verfahrensstand
- nicht berücksichtigte Regelungen mit Begründung

> Informationsübersicht ohne Anspruch auf Vollständigkeit, keine Rechtsberatung.

**Sprachen:** Deutsch und Englisch. Das Dashboard folgt der Browser- bzw. Systemsprache des Betrachters (Deutsch bei `de`, sonst Englisch) und lässt sich oben rechts mit DE/EN umschalten; `?lang=en` erzwingt Englisch. Die Länderliste folgt der Anzeigesprache des Betriebssystems, überschreibbar mit `--sprache en` oder `CRA_MAP_SPRACHE=en`. Claude antwortet in der Sprache des Nutzers.

![Dashboard mit Kennzahlen, Weltkarte und Tabellen zu geltenden und geplanten Regelungen (Datenstand 03.12.2026)](docs/screenshot.png)

*Datenstand des Screenshots: 03.12.2026*

## Installation

In Claude Code:

```
/plugin marketplace add fweyhm/cra-world-map
/plugin install cra-world-map@cra-world-map
```

Lokal testen aus einem geklonten Repository:

```
claude --plugin-dir <Pfad zum geklonten Repository>
```

## Verwendung

| Befehl | Wirkung |
|---|---|
| `/cra-map land <Land>` | Alle erfassten Regelungen eines Landes als Liste mit Links zu den Quellen (z. B. `/cra-map land Schweiz`, `/cra-map land UK`, `/cra-map land DEU`) |
| `/cra-map abkommen [mvo\|cra]` | Länder außerhalb der EU, in denen die Erfüllung von Maschinenverordnung und/oder CRA über Abkommen Marktzugang verschafft (EWR, MRA mit der Schweiz, Zollunion mit der Türkei, einseitige Anerkennung usw.). Im Dashboard auch als Kartenansicht, z. B. `?ansicht=mvo`. Fälle mit „⚖ Legal klären“ tragen eine konkrete Frage an die Rechtsabteilung (auf der Karte rot schraffiert) |
| `/cra-map news [mvo\|cra]` | Neuigkeiten der letzten 30 Tage zu Maschinenverordnung und CRA (auch im Dashboard). Sekundärquellen wie Fachpresse sind gekennzeichnet |
| `/cra-map news aktualisieren` | Neuigkeiten der letzten 30 Tage recherchieren und zur Freigabe vorlegen; läuft bei Bedarf auch als wöchentliche geplante Aufgabe |
| `/cra-map pdf [regelungen\|mvo\|cra]` | Karte, Kennzahlen und Tabellen als PDF (A4 quer) über Edge/Chrome ohne Fenster exportieren. Im Dashboard gibt es dafür auch den Knopf „PDF / Drucken" |
| `/cra-map aktualisieren` | Alle Einträge prüfen, nach neuen Vorhaben suchen, Änderungen zur Freigabe vorlegen, übernehmen, rendern und das veröffentlichte Dashboard aktualisieren |
| `/cra-map` oder `/cra-map render` | Datensatz validieren und Dashboard erzeugen |
| `/cra-map update <Land>` | Ein Land bzw. eine Jurisdiktion nachrecherchieren |
| `/cra-map review` | Ungeprüfte oder veraltete Einträge auflisten |

Alle Befehle gibt es auch auf Englisch: `country`, `agreements [machinery|cra]`, `agreements refresh`, `refresh`, `news [machinery|cra]`, `news refresh`, `pdf [regulations|machinery|cra]` (`pdf`, `render`, `update`, `review` gelten in beiden Sprachen). Englische Befehle führen zu englischen Antworten. Auch die Skriptoptionen haben englische Namen, z. B. `--lang`, `--applicable-only`, `--no-details`, `--file`, `--only`, `--apply`, `--view`.

Änderungen am Datensatz werden immer erst als Vorschlag gezeigt und nur nach Freigabe geschrieben.

## Aufbau

| Pfad | Zweck |
|---|---|
| `.claude-plugin/plugin.json` | Plugin-Manifest |
| `.claude-plugin/marketplace.json` | Marketplace-Eintrag für die Installation aus GitHub |
| `commands/cra-map.md` | Befehl `/cra-map` |
| `skills/cra-landscape/SKILL.md` | Ablauf, Grundsätze, Datenschema, Statusdefinitionen |
| `skills/cra-landscape/data/regulations.json` | Kuratierter Datensatz (einzige Wahrheitsquelle, Texte deutsch mit englischem Block `en`) |
| `skills/cra-landscape/assets/map-template.html` | Dashboard-Vorlage (D3) |
| `skills/cra-landscape/assets/countries-50m.json` | Kartengrundlage ([world-atlas](https://github.com/topojson/world-atlas) 2.0.2, Natural Earth) |
| `skills/cra-landscape/scripts/render.py` | Validierung und Rendering |
| `skills/cra-landscape/scripts/apply_changes.py` | Vorschau und Übernahme von Änderungsvorschlägen |
| `skills/cra-landscape/scripts/list_country.py` | Länderliste mit Quellen als Markdown |
| `skills/cra-landscape/scripts/list_agreements.py` | Anerkennung über Abkommen als Markdown |
| `skills/cra-landscape/scripts/export_pdf.py` | PDF-Export des Dashboards |
| `skills/cra-landscape/scripts/list_news.py` | Newsfeed als Markdown |
| `agents/news-scout.md` | Recherche von Neuigkeiten zu Maschinenverordnung und CRA |
| `agents/regulation-researcher.md` | Quellenbelegte Prüfung und Recherche je Jurisdiktion |
| `agents/regulation-scout.md` | Suche nach neuen Vorhaben |
| `proposals/` | Änderungsvorschläge je Aktualisierung |
| `publikation.json` | URL des veröffentlichten Dashboards |

## Ohne Claude rendern

Voraussetzung: Python 3.10 oder neuer, keine weiteren Pakete.

```
python skills/cra-landscape/scripts/render.py
python -m http.server 8765 --directory dist
```

Dann `http://localhost:8765/cra-dashboard.html` öffnen. Die Kartendaten werden per `fetch` geladen und funktionieren deshalb nicht über `file://`.

Prüfansicht einschließlich unklarer Fälle:

```
python skills/cra-landscape/scripts/render.py --anwendbarkeit ja,teilweise,zu_pruefen
```

Regelungen eines Landes mit Quellen ausgeben:

```
python skills/cra-landscape/scripts/list_country.py Schweiz
python skills/cra-landscape/scripts/list_country.py DEU --nur-anwendbar --datei liste-deutschland.md
python skills/cra-landscape/scripts/list_country.py "United Kingdom" --sprache en
```

Als PDF exportieren (A4 quer; braucht Edge, Chrome oder Chromium sowie Internetzugang für D3):

```
python skills/cra-landscape/scripts/export_pdf.py --ansicht mvo
python skills/cra-landscape/scripts/export_pdf.py --ansicht cra --sprache de --datei cra-anerkennung.pdf
```

Ohne `--datei` landet das PDF unter `dist/cra-karte-<ansicht>-<sprache>.pdf`. Wird der Browser nicht gefunden, seinen Pfad in `CRA_MAP_BROWSER` angeben. Alternativ im Dashboard den Knopf „PDF / Drucken" nutzen und „Als PDF speichern" wählen.

Änderungsvorschlag prüfen und übernehmen:

```
python skills/cra-landscape/scripts/apply_changes.py proposals/<datei>.json
python skills/cra-landscape/scripts/apply_changes.py proposals/<datei>.json --anwenden [--nur 1,3,eu-cra]
```

## Datenstand

Erfasst sind derzeit unter anderem EU-CRA, EU-Maschinenverordnung, deren EWR-Übernahme, die türkische Maschinensicherheitsverordnung, JC-STAR (Japan) sowie Vorhaben in der Schweiz und im Vereinigten Königreich. Einträge mit `geprueft_am = null` sind noch nicht vollständig gegen die Primärquelle verifiziert und werden im Dashboard als ungeprüft markiert.

## Lizenzen Dritter

- Kartendaten: world-atlas (ISC-Lizenz), basierend auf Natural Earth (gemeinfrei)
- D3 und topojson-client werden zur Laufzeit von cdnjs bzw. jsDelivr geladen (ISC-Lizenz)
