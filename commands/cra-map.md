---
description: CRA-Weltkarte aktualisieren, rendern, einzelne Länder nachrecherchieren oder Datensatz prüfen
argument-hint: "[land <Land> | abkommen [mvo|cra|aktualisieren] | aktualisieren | render | update <Land/Jurisdiktion> | review]"
---

Nutze den Skill `cra-landscape` dieses Plugins und führe den passenden Modus aus.

Argumente: $ARGUMENTS

- `land <Land>` → Modus **Land**: alle erfassten Regelungen für ein Land als Liste mit Links zu den Quellen ausgeben. Optional `--nur-anwendbar`, `--ohne-details`, `--datei <pfad.md>`.
- `abkommen [mvo|cra]` → Modus **Abkommen**: Länder ausgeben, in denen die Erfüllung von Maschinenverordnung und/oder CRA über Abkommen bzw. Anerkennungsregelungen Marktzugang verschafft. `abkommen aktualisieren` recherchiert die Abkommen neu und legt einen Änderungsvorschlag zur Freigabe vor.
- `aktualisieren` → Modus **Aktualisieren**: alle Einträge prüfen, nach neuen Vorhaben suchen, Änderungsvorschlag zur Freigabe vorlegen, danach übernehmen, rendern und das veröffentlichte Dashboard aktualisieren.
- Kein Argument oder `render` → Modus **Render**: Datensatz validieren, Dashboard erzeugen, Ergebnis zeigen.
- `update <Land>` → Modus **Update**: Regelungsstand für das genannte Land bzw. die Jurisdiktion recherchieren, Änderungsvorschlag zeigen, erst nach Freigabe schreiben, danach rendern.
- `review` → Modus **Review**: Alle Einträge mit `geprueft_am` = null oder älter als 180 Tage auflisten und priorisiert zur Prüfung vorschlagen.

Antworte in der Sprache des Nutzers (Deutsch oder Englisch, im Zweifel Deutsch). Im Modus Land `--sprache de` bzw. `--sprache en` passend dazu setzen.
Reply in the user's language (German or English). In mode `land`, pass `--sprache en` when replying in English.
