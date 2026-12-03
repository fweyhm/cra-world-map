---
description: CRA-Weltkarte / CRA world map – Länder, Abkommen, aktualisieren, rendern / countries, agreements, refresh, render
argument-hint: "[land|country <Land> | abkommen|agreements [mvo|cra] | news [mvo|cra] | news aktualisieren|refresh | pdf [regelungen|mvo|cra] | aktualisieren|refresh | render | update <Land> | review]"
---

Nutze den Skill `cra-landscape` dieses Plugins und führe den passenden Modus aus.
Use the `cra-landscape` skill of this plugin and run the matching mode.

Argumente / arguments: $ARGUMENTS

Jeder Modus hat eine deutsche und eine englische Variante; beide verhalten sich gleich. Englische Varianten in den Argumenten bedeuten: Antwort auf Englisch und `--lang en` an die Skripte übergeben. Deutsche Varianten: Antwort auf Deutsch, `--sprache de`. Ohne Unterbefehl gilt die Sprache der Nutzernachricht, im Zweifel Deutsch.

| Deutsch | English | Modus / mode |
|---|---|---|
| `land <Land>` | `country <country>` | **Land**: alle erfassten Regelungen eines Landes mit Links zu den Quellen. Optionen: `--nur-anwendbar` / `--applicable-only`, `--ohne-details` / `--no-details`, `--datei <pfad.md>` / `--file <path.md>` |
| `abkommen [mvo\|cra]` | `agreements [machinery\|mvo\|cra]` | **Abkommen**: Länder, in denen die Erfüllung von Maschinenverordnung und/oder CRA über Abkommen Marktzugang verschafft |
| `abkommen aktualisieren` | `agreements refresh` | Abkommen neu recherchieren, Änderungsvorschlag zur Freigabe vorlegen |
| `aktualisieren` | `refresh` | **Aktualisieren**: alle Einträge prüfen, nach neuen Vorhaben suchen, Vorschlag zur Freigabe vorlegen, danach übernehmen, rendern und das veröffentlichte Dashboard aktualisieren |
| `news [mvo\|cra]` | `news [machinery\|mvo\|cra]` | **News**: Neuigkeiten der letzten 30 Tage zu Maschinenverordnung und CRA. Optionen: `--tage` / `--days`, `--datei` / `--file` |
| `news aktualisieren` | `news refresh` | Neuigkeiten der letzten 30 Tage recherchieren, Vorschlag zur Freigabe vorlegen |
| `pdf [regelungen\|mvo\|cra]` | `pdf [regulations\|machinery\|cra]` | **PDF**: Karte, Kennzahlen und Tabellen als PDF (A4 quer) exportieren. Optionen: `--ansicht` / `--view`, `--datei` / `--file` |
| kein Argument oder `render` | no argument or `render` | **Render**: Datensatz validieren, Dashboard erzeugen, Ergebnis zeigen |
| `update <Land>` | `update <country>` | **Update**: ein Land bzw. eine Jurisdiktion nachrecherchieren, Vorschlag zeigen, erst nach Freigabe schreiben, danach rendern |
| `review` | `review` | **Review**: Einträge mit `geprueft_am` = null oder älter als 180 Tage priorisiert auflisten |

Beachte: `update <Land>` recherchiert ein einzelnes Land; der englische Befehl für die Gesamtaktualisierung ist `refresh`.
Note: `update <country>` re-researches one country; the full update is `refresh`.
