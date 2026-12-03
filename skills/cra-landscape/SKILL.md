---
name: cra-landscape
description: Pflegt einen kuratierten Datensatz zu Cyber-Resilience-Act-ähnlichen Regularien weltweit, die auf industrielle Maschinen anwendbar sind, und rendert daraus ein Weltkarten-Dashboard. Verwenden, wenn nach CRA-ähnlichen Gesetzen in anderen Ländern, Cybersicherheitsanforderungen an Maschinen (z. B. Maschinenverordnung), einer Weltkarte zur Produkt-Cybersicherheitsregulierung oder /cra-map gefragt wird.
---

# CRA-Landscape

Der Datensatz `data/regulations.json` ist die einzige Wahrheitsquelle. Das Dashboard wird **immer** aus dieser Datei erzeugt, nie frei aus dem Gedächtnis formuliert.

## Fokus: Industriemaschinen
Dargestellt werden nur Regelungen, die auf **industrielle Maschinen** (einschließlich ihrer Steuerungen, Software und vernetzten Komponenten) anwendbar sind. Jeder Eintrag trägt dazu:
- `anwendbarkeit_industriemaschinen`:
  - `ja`: gilt ausdrücklich oder unabhängig vom Einsatzbereich auch für Industriemaschinen
  - `teilweise`: gilt nur für bestimmte Maschinen bzw. Komponenten oder nur in bestimmten Sektoren
  - `zu_pruefen`: Anwendbarkeit unklar
  - `nein`: gilt nur für Verbraucherprodukte oder andere Produktgruppen
- `begruendung_anwendbarkeit`: kurze, belegbare Begründung (Pflichtfeld)

Standardmäßig werden `ja` und `teilweise` dargestellt. Einträge mit `zu_pruefen` und `nein` bleiben zur Nachvollziehbarkeit im Datensatz und erscheinen im Dashboard nur in der Liste „Nicht berücksichtigte Regelungen“. Für eine Prüfansicht inklusive unklarer Fälle:
```
python "${CLAUDE_PLUGIN_ROOT}/skills/cra-landscape/scripts/render.py" --anwendbarkeit ja,teilweise,zu_pruefen
```

## Statusdefinition
- `in_kraft`: in Kraft und zumindest teilweise anwendbar
- `verabschiedet`: beschlossen bzw. in Kraft getreten, aber noch nicht anwendbar
- `entwurf`: in Vorbereitung, also angekündigt, in Konsultation/Vernehmlassung oder im Gesetzgebungsverfahren. Pflichtfeld `verfahrensstand` beschreibt den aktuellen Schritt (z. B. „Vernehmlassung eröffnet 19.09.2025“). Geplante, noch nicht feststehende Termine stehen im `verfahrensstand`, nicht in `stichtage`.

Das Dashboard zeigt Vorhaben mit Status `entwurf` in einem eigenen Bereich „In Vorbereitung“ und zählt die betroffenen Staaten als Kennzahl.
- `freiwillig`: freiwilliges Programm oder Label

## Grundsätze
- **Quellenpflicht:** Jeder Eintrag hat eine `quelle` (Primärquelle). `geprueft_am` wird nur gesetzt, wenn alle Angaben gegen die Primärquelle geprüft sind, sonst bleibt es `null`. Das Dashboard markiert ungeprüfte Einträge sichtbar.
- **Freigabe vor Schreiben:** Änderungen am Datensatz erst als Diff zeigen und nach ausdrücklicher Freigabe schreiben.
- **Keine Rechtsberatung:** Das Dashboard ist eine Informationsübersicht. Bei Fragen zur Betroffenheit konkreter Produkte auf Rechtsabteilung bzw. Product Security / Compliance verweisen.
- **CI:** Farben und Schriften nicht ändern (Farbschema siehe `assets/map-template.html`).
- **Zweisprachig (Deutsch/Englisch):** Jeder Eintrag hat einen englischen Block `en` (siehe Datenschema) und je Land `name_en`. Neue oder geänderte Texte immer in beiden Sprachen liefern; ändert sich ein deutsches Textfeld, das englische Gegenstück im selben Vorschlag mit anpassen. `render.py` prüft Vollständigkeit und gleiche Anzahl von Kernpflichten und Stichtagen.

## Sprache der Ausgabe
- **Antworten im Chat:** in der Sprache des Nutzers (Sprache seiner Nachricht bzw. die in Claude Code eingestellte Sprache). Deutsch, wenn unklar.
- **Dashboard:** folgt der Browser-/Systemsprache des Betrachters (`navigator.languages`: Deutsch bei `de`, sonst Englisch), umschaltbar über DE/EN oben rechts; die Wahl wird im Browser gemerkt. `?lang=de` bzw. `?lang=en` erzwingt eine Sprache.
- **Länderliste:** `list_country.py` folgt der Anzeigesprache des Betriebssystems (Windows-Benutzeroberflächensprache, sonst `LANG`), überschreibbar mit `--sprache de|en` oder der Umgebungsvariablen `CRA_MAP_SPRACHE`. Im Modus Land `--sprache` passend zur Antwortsprache setzen.

## Befehle in Deutsch und Englisch
Jeder Unterbefehl hat eine englische Variante mit gleichem Verhalten: `land` = `country`, `abkommen` = `agreements` (`mvo` = `machinery`), `aktualisieren` = `refresh`, `abkommen aktualisieren` = `agreements refresh`, `pdf regelungen` = `pdf regulations`, `news aktualisieren` = `news refresh`; `pdf`, `render`, `update`, `review` gelten in beiden Sprachen. Englische Variante → auf Englisch antworten und den Skripten `--lang en` übergeben; deutsche Variante → Deutsch und `--sprache de`.

Die Skriptoptionen haben ebenfalls englische Namen:

| Deutsch | English |
|---|---|
| `--sprache` | `--lang` |
| `--nur-anwendbar` | `--applicable-only` |
| `--ohne-details` | `--no-details` |
| `--datei` | `--file` |
| `--nur` (list_agreements, apply_changes) | `--only` |
| `--anwenden` | `--apply` |
| `--ansicht regelungen\|mvo\|cra` (export_pdf) | `--view regulations\|machinery\|cra` |
| `--anwendbarkeit ja,teilweise,zu_pruefen,nein` | `--applicability yes,partly,to_check,no` |

## Modus Land (`/cra-map land <Land>` bzw. `/cra-map country <country>`)
Gibt für ein Land alle erfassten Regelungen mit Links zu den Quellen aus, ausschließlich aus dem Datensatz.
```
python "${CLAUDE_PLUGIN_ROOT}/skills/cra-landscape/scripts/list_country.py" "<Land>" --sprache <de|en> [--nur-anwendbar] [--ohne-details] [--datei <pfad.md>]
```
- Das Land kann als deutscher oder englischer Name (`Deutschland`, `Germany`), ISO-Code (`DEU`), numerischer Code (`276`) oder gängige Kurzform (`UK`, `USA`, `Türkei`) angegeben werden. EU-Mitgliedstaaten erhalten automatisch die EU-Regelungen.
- Die Ausgabe des Skripts unverändert als Markdown wiedergeben: Tabelle der anwendbaren Regelungen, Tabelle der weiteren erfassten Regelungen, Details mit Stichtagen und Quellen.
- Findet das Skript das Land nicht (Exit-Code 2), die vorgeschlagenen Namen nennen und anbieten, das Land mit `/cra-map update <Land>` zu recherchieren. Keine Regelungen aus dem Gedächtnis ergänzen.
- Wünscht der Nutzer eine Datei, `--datei` verwenden und den Pfad nennen.

## Modus Abkommen (`/cra-map abkommen [mvo|cra]` bzw. `/cra-map agreements [machinery|cra]`)
Zeigt auf Anfrage, in welchen Ländern außerhalb der EU die Erfüllung der Maschinenverordnung (EU) 2023/1230 (`mvo`) bzw. des CRA (EU) 2024/2847 (`cra`) über Abkommen oder Anerkennungsregelungen Marktzugang verschafft. Grundlage ist ausschließlich der Bereich `anerkennungen` im Datensatz.
```
python "${CLAUDE_PLUGIN_ROOT}/skills/cra-landscape/scripts/list_agreements.py" [--nur mvo|cra] --sprache <de|en> [--ohne-details] [--datei <pfad.md>]
```
- Ausgabe unverändert wiedergeben. Im Dashboard gibt es dafür die Kartenansichten „Anerkennung Maschinenverordnung“ und „Anerkennung CRA“, direkt aufrufbar mit `?ansicht=mvo` bzw. `?ansicht=cra`.
- `abdeckung.<mvo|cra>.stufe` beschreibt, ob **EU-Konformität** dort Marktzugang verschafft: `ja`, `teilweise`, `offen` (z. B. Abkommen noch nicht an die neue Verordnung angepasst) oder `nein`.
- `abdeckung.<mvo|cra>.legal_frage` (optional, Zusatzmerkmal „Durch Legal zu klären“): konkrete Frage an die Rechtsabteilung, kombinierbar mit jeder Stufe. Setzen, wenn die Rechtslage eine Auslegung erfordert, Quellen sich widersprechen, eine Übergangslücke droht, eine Regelung einseitig widerrufbar oder noch nicht ratifiziert ist oder nur Sekundärquellen vorliegen. Die Stufe bleibt die fachliche Einschätzung. Englisch unter `en.legal_frage.<mvo|cra>` (Pflicht, wenn gesetzt). Dashboard: rote Schraffur auf der Karte, Kennzeichen „⚖ Legal klären“ in der Tabelle, Frage in den Details; `list_agreements.py`: eigener Abschnitt „Durch Legal zu klären“.
- `art`:
  - `gleiches_recht`: die EU-Verordnung gilt dort ebenfalls (EWR-Übernahme in Kraft, Nordirland nach Windsor-Rahmen)
  - `zollunion`: Angleichung im Rahmen einer Zollunion (Türkei)
  - `gegenseitige_anerkennung`: MRA auf Basis gleichwertigen Rechts (Schweiz)
  - `einseitige_anerkennung`: das Land akzeptiert EU-Konformität einseitig (z. B. CE in Großbritannien)
  - `assoziierung`: Assoziierungs- oder Binnenmarktabkommen mit Pflicht zur Rechtsangleichung
  - `nationale_regelung`: kein Abkommen, nationales Recht ohne allgemeine Anerkennung der EU-Konformität (z. B. Serbien); EU-Unterlagen können Grundlage für das nationale Verfahren sein.
  - `konformitaetsbewertung`: nur Prüfstellen werden anerkannt (z. B. MRA mit Australien, Neuseeland, Kanada); EU-Konformität genügt **nicht**, daher Stufe nur `nein` oder `offen` (von `render.py` erzwungen). Den Umfang (z. B. Sektor Maschinen) in der Begründung nennen.
- `abkommen aktualisieren`: Agent `regulation-researcher` je Abkommen bzw. Region parallel beauftragen, Ergebnisse als Vorschlag mit `"bereich": "anerkennungen"` im Format von `apply_changes.py` schreiben, Vorschau zeigen, nach Freigabe übernehmen und rendern (wie Modus Aktualisieren).

## Modus Aktualisieren (`/cra-map aktualisieren` bzw. `/cra-map refresh`)
Bringt Datensatz und Dashboard in einem Durchlauf auf den aktuellen Stand. Ablauf:

1. **Prüfen (parallel):** Agent `regulation-researcher` im Prüfmodus beauftragen, je Jurisdiktion ein Auftrag mit den zugehörigen `id`s (z. B. EU: `eu-cra`, `eu-mvo`; Schweiz: `ch-csg`, `ch-maschv`). Alle Aufträge in einer Nachricht starten.
2. **Suchen (parallel dazu):** Agent `regulation-scout` nach neuen Vorhaben suchen lassen.
3. **Vorschlag bündeln:** Alle Rückmeldungen in eine Datei `${CLAUDE_PLUGIN_ROOT}/proposals/aenderungen-<YYYY-MM-DD>.json` im Format von `scripts/apply_changes.py` schreiben. Widersprüche zwischen Agenten nicht auflösen, sondern als offenen Punkt festhalten. Änderungen ohne Primärbeleg nicht aufnehmen.
4. **Vorschau:**
   ```
   python "${CLAUDE_PLUGIN_ROOT}/skills/cra-landscape/scripts/apply_changes.py" "<vorschlag>.json"
   ```
   Dem Nutzer eine kompakte Tabelle zeigen (Nr., Aktion, Eintrag, Änderung, Beleg) plus offene Punkte und die Auswirkung auf Karte und Kennzahlen.
5. **Freigabe einholen:** alle, eine Auswahl (Nummern oder ids) oder keine. Ohne ausdrückliche Freigabe nichts schreiben.
6. **Übernehmen:**
   ```
   python "${CLAUDE_PLUGIN_ROOT}/skills/cra-landscape/scripts/apply_changes.py" "<vorschlag>.json" --anwenden [--nur 1,3,eu-cra]
   ```
   Das Skript validiert, setzt `stand` auf heute und schreibt nur, wenn der Datensatz gültig bleibt.
7. **Rendern** wie im Modus Render.
8. **Veröffentlichen:** Steht in `${CLAUDE_PLUGIN_ROOT}/publikation.json` eine `artifact_url`, das Artifact zuerst lesen (Artifact-Tool, `action: "read"`) und dann unter derselben URL neu veröffentlichen: `file_path` = `dist/artifact/cra-dashboard.html` (die Artifact-Variante ohne eigenes HTML-Gerüst), `url` = die `artifact_url`, `files` = `{"countries-50m.json": "dist/artifact/countries-50m.json"}`. Die Kartendaten müssen als Zusatzdatei mitgehen, weil die Artifact-Umgebung Datenabrufe von CDNs blockiert. Fehlt die URL, fragen, ob veröffentlicht werden soll, und die neue URL anschließend in `publikation.json` eintragen.
9. **Abschluss:** Kurzbericht mit Anzahl übernommener Änderungen, neuen Stichtagen innerhalb von 12 Monaten, verbleibenden ungeprüften Einträgen und Link zum Dashboard.

Ergibt die Prüfung keine Änderungen, nur `geprueft_am`-Bestätigungen vorschlagen und trotzdem neu rendern, damit der Datenstand aktuell ist.

## Modus Render (`/cra-map` oder `/cra-map render`, beide Sprachen)
1. Validieren und rendern:
   ```
   python "${CLAUDE_PLUGIN_ROOT}/skills/cra-landscape/scripts/render.py" --out "<Zielordner>/cra-dashboard.html"
   ```
   Ohne `--out` landet die Datei unter `dist/cra-dashboard.html` im Plugin-Ordner. Zusätzlich entsteht `dist/artifact/cra-dashboard.html` für die Veröffentlichung; neben beiden liegt die Kartengrundlage `countries-50m.json`. Die lokale Ansicht braucht einen Webserver (z. B. `python -m http.server --directory dist`), weil Browser Dateien per `file://` nicht nachladen.
2. Bricht die Validierung ab, die gemeldeten Fehler beheben (nach Freigabe) und erneut rendern.
3. Ergebnis zeigen. Soll das Dashboard geteilt werden, die erzeugte HTML-Datei als Artifact veröffentlichen (bei erneutem Rendern dieselbe Datei erneut veröffentlichen, damit die URL bleibt).

## Modus News (`/cra-map news [mvo|cra]` bzw. `/cra-map news [machinery|cra]`)
Newsfeed mit Meldungen zu Maschinenverordnung (EU) 2023/1230 und CRA (EU) 2024/2847; angezeigt werden die 30 Tage bis `meldungen_stand` (Ende des zuletzt recherchierten Zeitraums).
- Anzeigen:
  ```
  python "${CLAUDE_PLUGIN_ROOT}/skills/cra-landscape/scripts/list_news.py" [--nur mvo|cra] [--tage 30] [--sprache de|en] [--datei "<pfad.md>"]
  ```
  Ausgabe direkt zeigen. Ist `meldungen_stand` nicht gesetzt, auf `news aktualisieren` hinweisen.
- `news aktualisieren` / `news refresh`:
  1. Agent `news-scout` mit dem Zeitraum beauftragen (30 Tage bis heute; liegt `meldungen_stand` länger als 30 Tage zurück, ab `meldungen_stand`).
  2. Ergebnis als Vorschlag `proposals/news-<YYYY-MM-DD>.json` speichern: `"meldungen_stand": "<heute>"` auf oberster Ebene und je Meldung eine Änderung mit `"bereich": "meldungen"`. Auch ohne Fund den Vorschlag mit leerer Änderungsliste speichern, damit der Zeitraum als geprüft gilt.
  3. Vorschau mit `apply_changes.py` zeigen und **auf Freigabe warten**. Nach Freigabe übernehmen, rendern und das veröffentlichte Dashboard aktualisieren (wie Modus Aktualisieren).
- Quellen: Primärquellen (EU-Amtsblatt, Kommission, ENISA, CEN/CENELEC/ETSI, nationale Behörden) und Fachpresse/Verbände; Letztere mit `quellentyp: "sekundaer"`, im Dashboard als „Sekundärquelle“ gekennzeichnet. Dieselbe Nachricht nur einmal, bevorzugt mit Primärquelle.
- Läuft der Modus unbeaufsichtigt (geplanter Lauf), nur Schritt 1–2 ausführen, die Vorschau ausgeben und **nichts übernehmen, committen oder veröffentlichen**.

## Modus PDF (`/cra-map pdf [regelungen|mvo|cra]` bzw. `/cra-map pdf [regulations|machinery|cra]`)
1. Exportieren (Standardansicht `regelungen`; Ziel ohne `--datei`: `dist/cra-karte-<ansicht>-<sprache>.pdf`):
   ```
   python "${CLAUDE_PLUGIN_ROOT}/skills/cra-landscape/scripts/export_pdf.py" --ansicht mvo --sprache de [--datei "<pfad.pdf>"]
   ```
   Das Skript rendert in ein temporäres Verzeichnis, liefert es über einen lokalen Webserver aus und druckt mit Edge oder Chrome ohne Fenster (A4 quer, helles Farbschema, ohne Bedienelemente). Browserpfad bei Bedarf über die Umgebungsvariable `CRA_MAP_BROWSER`. Internetzugang ist nötig (D3 und topojson-client kommen von cdnjs/jsDelivr).
2. Den Pfad der erzeugten Datei nennen. Findet das Skript keinen Browser, auf den Knopf „PDF / Drucken" im Dashboard verweisen (Druckdialog des Browsers, Ziel „Als PDF speichern").

## Modus Update `<Land>` (`/cra-map update <Land|country>`, beide Sprachen)
1. Agent `regulation-researcher` mit dem Land bzw. der Jurisdiktion beauftragen.
2. Vorschlag mit vorhandenem Eintrag vergleichen, Diff und Belegstellen zeigen.
3. Nach Freigabe in `regulations.json` schreiben, `stand` auf das heutige Datum setzen, dann Modus Render.

## Modus Review (`/cra-map review`, beide Sprachen)
Alle Einträge mit `geprueft_am` = `null` oder älter als 180 Tage auflisten, nach nächstem Stichtag sortieren und zur Prüfung vorschlagen.

## Datenschema (Kurzfassung)
```json
{
  "id": "eu-cra",
  "name": "Verordnung (EU) 2024/2847 (Cyber Resilience Act)",
  "kurzname": "CRA",
  "jurisdiktion": "Europäische Union",
  "laender": [{ "iso3": "DEU", "iso_n3": "276", "name": "Deutschland", "name_en": "Germany" }],
  "status": "in_kraft | verabschiedet | entwurf | freiwillig",
  "verfahrensstand": "nur bei entwurf: aktueller Verfahrensschritt",
  "verbindlichkeit": "pflicht | teilweise_pflicht | freiwillig",
  "anwendbarkeit_industriemaschinen": "ja | teilweise | zu_pruefen | nein",
  "begruendung_anwendbarkeit": "Kurzbegründung",
  "geltungsbereich": "Kurzbeschreibung",
  "kernpflichten": ["..."],
  "stichtage": [{ "datum": "YYYY-MM-DD", "ereignis": "..." }],
  "quelle": "https://...",
  "geprueft_am": "YYYY-MM-DD | null",
  "hinweis": "optional",
  "en": {
    "name": "Regulation (EU) 2024/2847 (Cyber Resilience Act)",
    "kurzname": "CRA",
    "jurisdiktion": "European Union",
    "verfahrensstand": "nur bei entwurf",
    "begruendung_anwendbarkeit": "...",
    "geltungsbereich": "...",
    "kernpflichten": ["gleiche Anzahl und Reihenfolge wie oben"],
    "stichtage": ["Ereignistext je Stichtag, gleiche Reihenfolge wie oben"],
    "hinweis": "falls hinweis gesetzt"
  }
}
```
Abkommen (Bereich `anerkennungen`, gleiche Datei):
```json
{
  "id": "ch-mra",
  "abkommen": "Abkommen EU–Schweiz über die gegenseitige Anerkennung (MRA), Kapitel 1 Maschinen",
  "kurzname": "MRA EU–CH",
  "art": "gleiches_recht | zollunion | gegenseitige_anerkennung | einseitige_anerkennung | assoziierung | nationale_regelung | konformitaetsbewertung",
  "laender": [{ "iso3": "CHE", "iso_n3": "756", "name": "Schweiz", "name_en": "Switzerland" }],
  "abdeckung": {
    "mvo": { "stufe": "ja | teilweise | offen | nein", "begruendung": "...", "legal_frage": "... (optional)" },
    "cra": { "stufe": "ja | teilweise | offen | nein", "begruendung": "...", "legal_frage": "... (optional)" }
  },
  "stichtage": [{ "datum": "YYYY-MM-DD", "ereignis": "..." }],
  "quelle": "https://...",
  "geprueft_am": "YYYY-MM-DD | null",
  "hinweis": "optional",
  "en": { "abkommen": "...", "kurzname": "...", "abdeckung": { "mvo": "...", "cra": "..." }, "legal_frage": { "mvo": "... (falls gesetzt)" }, "stichtage": ["..."], "hinweis": "..." }
}
```
- Deutsche Felder sind maßgeblich; `en` enthält nur die Übersetzung der Texte. Daten, Status, Codes und URLs stehen nur einmal. Fehlt eine Übersetzung, zeigt das Dashboard den deutschen Text.
- `iso_n3` ist der dreistellige numerische ISO-3166-1-Code als String mit führenden Nullen (z. B. `"036"`). Die Karte ordnet Länder darüber zu.
- Hat ein Land mehrere Regelungen, färbt die Karte nach dem stärksten Status (in_kraft > verabschiedet > entwurf > freiwillig).

### Newsfeed (`meldungen`)
```json
"meldungen_stand": "YYYY-MM-DD",
"meldungen": [{
  "id": "YYYY-MM-DD-stichwort", "datum": "YYYY-MM-DD", "rechtsakt": ["mvo", "cra"],
  "titel": "...", "zusammenfassung": "1–3 Sätze", "herausgeber": "...",
  "quelle": "https://...", "quellentyp": "primaer | sekundaer",
  "en": { "titel": "...", "zusammenfassung": "..." }
}]
```
- `meldungen_stand`: Ende des zuletzt recherchierten Zeitraums; Dashboard und `list_news.py` zeigen die 30 Tage davor. `render.py` lehnt Meldungen mit Datum nach `meldungen_stand` ab.
- Ältere Meldungen bleiben als Archiv im Datensatz (`list_news.py --tage 365`).

## Kandidaten für die Recherche (noch nicht im Datensatz)
Schwerpunkt auf Anforderungen an Industrie- und OT-Produkte (häufig auf Basis IEC 62443):
China (Zertifizierung kritischer Netzwerkausrüstung, Normen für industrielle Steuerungssysteme), Südkorea, Indien, Schweiz (Maschinen- und Produktrecht im Nachvollzug der EU), Norwegen/Island/Liechtenstein (EWR-Übernahme von CRA und Maschinenverordnung), Türkei (Übernahme der Maschinenverordnung), Vereinigtes Königreich (Maschinenrecht nach dem Brexit), Kanada, Brasilien, Vereinigte Arabische Emirate, Saudi-Arabien.

Betreiberpflichten (z. B. NIS2, KRITIS) zählen nicht als Produktregulierung, können aber als Hinweis im Eintrag genannt werden.
