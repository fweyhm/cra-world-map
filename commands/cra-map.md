---
description: CRA-Weltkarte aktualisieren, rendern, einzelne Länder nachrecherchieren oder Datensatz prüfen
argument-hint: "[aktualisieren | render | update <Land/Jurisdiktion> | review]"
---

Nutze den Skill `cra-landscape` dieses Plugins und führe den passenden Modus aus.

Argumente: $ARGUMENTS

- `aktualisieren` → Modus **Aktualisieren**: alle Einträge prüfen, nach neuen Vorhaben suchen, Änderungsvorschlag zur Freigabe vorlegen, danach übernehmen, rendern und das veröffentlichte Dashboard aktualisieren.
- Kein Argument oder `render` → Modus **Render**: Datensatz validieren, Dashboard erzeugen, Ergebnis zeigen.
- `update <Land>` → Modus **Update**: Regelungsstand für das genannte Land bzw. die Jurisdiktion recherchieren, Änderungsvorschlag zeigen, erst nach Freigabe schreiben, danach rendern.
- `review` → Modus **Review**: Alle Einträge mit `geprueft_am` = null oder älter als 180 Tage auflisten und priorisiert zur Prüfung vorschlagen.

Antworte auf Deutsch.
