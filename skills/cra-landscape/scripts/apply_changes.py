"""Zeigt bzw. übernimmt einen Änderungsvorschlag für regulations.json.
Previews or applies a change proposal for regulations.json.

Aufruf / Usage:
    python apply_changes.py VORSCHLAG.json                 # Vorschau (Diff) / preview, writes nothing
    python apply_changes.py VORSCHLAG.json --anwenden      # alle übernehmen / apply all (also --apply)
    python apply_changes.py VORSCHLAG.json --apply --only 1,3,eu-cra --lang en

Sprache der Meldungen / message language: --sprache|--lang de|en|auto (auto = Betriebssystemsprache).

Format des Vorschlags / proposal format:
{
  "erstellt_am": "YYYY-MM-DD",
  "aenderungen": [
    {"aktion": "aendern", "id": "eu-cra", "felder": {...}, "begruendung": "...", "belege": ["https://..."]},
    {"aktion": "hinzufuegen", "eintrag": {...vollständiger Eintrag...}, "begruendung": "...", "belege": [...]},
    {"aktion": "entfernen", "id": "vn-iot", "begruendung": "...", "belege": [...]}
  ]
}
Optional je Änderung: "bereich": "regelungen" (Standard), "anerkennungen"
(Abkommen, über die Maschinenverordnung/CRA-Konformität in weiteren Ländern anerkannt wird)
oder "meldungen" (Newsfeed). Optional im Vorschlag: "meldungen_stand": "YYYY-MM-DD"
(Ende des Recherchezeitraums für den Newsfeed; wird beim Übernehmen gesetzt).
"""
import argparse
import copy
import json
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from render import SKILL_DIR, meldung, validiere  # noqa: E402
from list_country import systemsprache  # noqa: E402

AKTIONEN = {"aendern", "hinzufuegen", "entfernen"}
BEREICHE = {"regelungen", "anerkennungen", "meldungen"}

TEXTE = {
    "de": {
        "fehler": "FEHLER",
        "aktion": {"aendern": "ÄNDERN", "hinzufuegen": "HINZUFÜGEN", "entfernen": "ENTFERNEN"},
        "abkommen": " (Abkommen)",
        "beleg": "Beleg",
        "industriemaschinen": "Industriemaschinen",
        "id_unbekannt": "keine Änderung mit id '{}'",
        "nummer": "Nummer außerhalb des Vorschlags",
        "aktion_unbekannt": "Änderung {}: unbekannte aktion '{}'",
        "bereich_unbekannt": "Änderung {}: unbekannter bereich '{}'",
        "fehlt": "Änderung {}: id '{}' nicht im Datensatz",
        "id_aendern": "Änderung {}: id darf nicht geändert werden",
        "existiert": "Änderung {}: id '{}' existiert bereits",
        "leer": "Keine Änderungen im Vorschlag.",
        "ungueltig": "Vorschlag ergibt einen ungültigen Datensatz, nichts geschrieben.",
        "vorschau": "VORSCHAU: {} von {} Änderungen gültig. Mit --anwenden übernehmen.",
        "ok": "OK: {} Änderungen übernommen, stand = {}, {} Warnungen (z. B. ungeprüfte Einträge) -> {}",
    },
    "en": {
        "fehler": "ERROR",
        "aktion": {"aendern": "CHANGE", "hinzufuegen": "ADD", "entfernen": "REMOVE"},
        "abkommen": " (agreement)",
        "beleg": "Evidence",
        "industriemaschinen": "industrial machinery",
        "id_unbekannt": "no change with id '{}'",
        "nummer": "number outside the proposal",
        "aktion_unbekannt": "change {}: unknown action '{}'",
        "bereich_unbekannt": "change {}: unknown section '{}'",
        "fehlt": "change {}: id '{}' not in the dataset",
        "id_aendern": "change {}: id must not be changed",
        "existiert": "change {}: id '{}' already exists",
        "leer": "No changes in the proposal.",
        "ungueltig": "Proposal results in an invalid dataset, nothing written.",
        "vorschau": "PREVIEW: {} of {} changes valid. Apply with --apply.",
        "ok": "OK: change(s) applied: {}, stand = {}, warnings (e.g. unverified entries): {} -> {}",
    },
}

SPRACHE = "de"


def t(k):
    return TEXTE[SPRACHE][k]


def abbruch(text):
    sys.exit(f"{t('fehler')}: {text}")


def titel(e):
    return e.get("name") or e.get("abkommen") or e.get("titel")


def kurz(wert, n=110):
    s = json.dumps(wert, ensure_ascii=False)
    return s if len(s) <= n else s[: n - 1] + "…"


def ziel_id(a):
    return a["eintrag"]["id"] if a.get("aktion") == "hinzufuegen" else a.get("id")


def auswahl(aenderungen, nur):
    if not nur:
        return list(range(len(aenderungen)))
    gewaehlt = []
    for token in (x.strip() for x in nur.split(",") if x.strip()):
        if token.isdigit():
            gewaehlt.append(int(token) - 1)
        else:
            treffer = [i for i, a in enumerate(aenderungen) if ziel_id(a) == token]
            if not treffer:
                abbruch(t("id_unbekannt").format(token))
            gewaehlt.extend(treffer)
    if any(i < 0 or i >= len(aenderungen) for i in gewaehlt):
        abbruch(t("nummer"))
    return sorted(set(gewaehlt))


def anwenden(daten, aenderungen, indizes):
    neu = copy.deepcopy(daten)
    zeilen = []
    for i in indizes:
        a = aenderungen[i]
        aktion = a.get("aktion")
        if aktion not in AKTIONEN:
            abbruch(t("aktion_unbekannt").format(i + 1, aktion))
        bereich = a.get("bereich", "regelungen")
        if bereich not in BEREICHE:
            abbruch(t("bereich_unbekannt").format(i + 1, bereich))
        regs = neu.setdefault(bereich, [])
        rid = ziel_id(a)
        pos = next((k for k, r in enumerate(regs) if r["id"] == rid), None)
        zeilen.append(f"[{i + 1}] {t('aktion')[aktion]} {rid}"
                      f"{t('abkommen') if bereich == 'anerkennungen' else ''}: {a.get('begruendung', '')}")
        if aktion == "aendern":
            if pos is None:
                abbruch(t("fehlt").format(i + 1, rid))
            for feld, wert in a.get("felder", {}).items():
                if feld == "id":
                    abbruch(t("id_aendern").format(i + 1))
                alt = regs[pos].get(feld)
                if alt != wert:
                    zeilen.append(f"      {feld}: {kurz(alt)}")
                    zeilen.append(f"   -> {feld}: {kurz(wert)}")
                regs[pos][feld] = wert
        elif aktion == "hinzufuegen":
            if pos is not None:
                abbruch(t("existiert").format(i + 1, rid))
            e = a["eintrag"]
            regs.append(e)
            if bereich == "anerkennungen":
                abd = e.get("abdeckung", {})
                zeilen.append(f"   + {titel(e)} ({e.get('art')}; MVO: {abd.get('mvo', {}).get('stufe')}, "
                              f"CRA: {abd.get('cra', {}).get('stufe')}; "
                              f"{', '.join(l.get('iso3', '?') for l in e.get('laender', []))})")
            elif bereich == "meldungen":
                zeilen.append(f"   + {e.get('datum')} {titel(e)} ({'/'.join(e.get('rechtsakt', []))}; "
                              f"{e.get('herausgeber')}; {e.get('quellentyp')})")
            else:
                zeilen.append(f"   + {titel(e)} ({e.get('status')}, "
                              f"{t('industriemaschinen')}: {e.get('anwendbarkeit_industriemaschinen')})")
        else:
            if pos is None:
                abbruch(t("fehlt").format(i + 1, rid))
            zeilen.append(f"   - {titel(regs[pos])}")
            del regs[pos]
        for b in a.get("belege", []):
            zeilen.append(f"     {t('beleg')}: {b}")
    return neu, zeilen


def main():
    global SPRACHE
    ap = argparse.ArgumentParser()
    ap.add_argument("vorschlag", type=Path)
    ap.add_argument("--data", default=SKILL_DIR / "data" / "regulations.json", type=Path)
    ap.add_argument("--anwenden", "--apply", dest="anwenden", action="store_true",
                    help="Änderungen schreiben (sonst nur Vorschau) / write changes (otherwise preview only)")
    ap.add_argument("--nur", "--only", dest="nur", default="",
                    help="Kommagetrennte Nummern (1-basiert) oder ids / comma-separated numbers or ids")
    ap.add_argument("--sprache", "--lang", dest="sprache", choices=["auto", "de", "en"], default="auto",
                    help="Sprache der Meldungen / message language")
    args = ap.parse_args()
    SPRACHE = systemsprache() if args.sprache == "auto" else args.sprache
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")

    daten = json.loads(args.data.read_text(encoding="utf-8-sig"))
    vorschlag = json.loads(args.vorschlag.read_text(encoding="utf-8-sig"))
    aenderungen = vorschlag.get("aenderungen", [])
    if not aenderungen and not vorschlag.get("meldungen_stand"):
        print(t("leer"))
        return

    indizes = auswahl(aenderungen, args.nur) if aenderungen else []
    neu, zeilen = anwenden(daten, aenderungen, indizes)
    neu["stand"] = date.today().isoformat()
    if vorschlag.get("meldungen_stand"):
        # Auch ohne neue Meldungen: der Zeitraum wurde geprüft, der Feed ist aktuell
        neu["meldungen_stand"] = vorschlag["meldungen_stand"]
        zeilen.append(f"meldungen_stand = {neu['meldungen_stand']}")
    print("\n".join(zeilen))

    fehler, warnungen = validiere(neu)
    if fehler:
        for f in fehler:
            print(f"{t('fehler')}: {meldung(f, SPRACHE)}", file=sys.stderr)
        sys.exit(t("ungueltig"))

    if not args.anwenden:
        print("\n" + t("vorschau").format(len(indizes), len(aenderungen)))
        return

    args.data.write_text(json.dumps(neu, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("\n" + t("ok").format(len(indizes), neu["stand"], len(warnungen), args.data))


if __name__ == "__main__":
    main()
