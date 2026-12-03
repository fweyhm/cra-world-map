"""Zeigt bzw. übernimmt einen Änderungsvorschlag für regulations.json.

Aufruf:
    python apply_changes.py VORSCHLAG.json                 # Vorschau (Diff), schreibt nichts
    python apply_changes.py VORSCHLAG.json --anwenden      # alle Änderungen übernehmen
    python apply_changes.py VORSCHLAG.json --anwenden --nur 1,3,eu-cra

Format des Vorschlags:
{
  "erstellt_am": "YYYY-MM-DD",
  "aenderungen": [
    {"aktion": "aendern", "id": "eu-cra", "felder": {...}, "begruendung": "...", "belege": ["https://..."]},
    {"aktion": "hinzufuegen", "eintrag": {...vollständiger Eintrag...}, "begruendung": "...", "belege": [...]},
    {"aktion": "entfernen", "id": "vn-iot", "begruendung": "...", "belege": [...]}
  ]
}
Optional je Änderung: "bereich": "regelungen" (Standard) oder "anerkennungen"
(Abkommen, über die Maschinenverordnung/CRA-Konformität in weiteren Ländern anerkannt wird).
"""
import argparse
import copy
import json
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from render import SKILL_DIR, validiere  # noqa: E402

AKTIONEN = {"aendern", "hinzufuegen", "entfernen"}
BEREICHE = {"regelungen", "anerkennungen"}


def titel(e):
    return e.get("name") or e.get("abkommen")


def kurz(wert, n=110):
    s = json.dumps(wert, ensure_ascii=False)
    return s if len(s) <= n else s[: n - 1] + "…"


def ziel_id(a):
    return a["eintrag"]["id"] if a.get("aktion") == "hinzufuegen" else a.get("id")


def auswahl(aenderungen, nur):
    if not nur:
        return list(range(len(aenderungen)))
    gewaehlt = []
    for token in (t.strip() for t in nur.split(",") if t.strip()):
        if token.isdigit():
            gewaehlt.append(int(token) - 1)
        else:
            treffer = [i for i, a in enumerate(aenderungen) if ziel_id(a) == token]
            if not treffer:
                sys.exit(f"FEHLER: keine Änderung mit id '{token}'")
            gewaehlt.extend(treffer)
    if any(i < 0 or i >= len(aenderungen) for i in gewaehlt):
        sys.exit("FEHLER: Nummer außerhalb des Vorschlags")
    return sorted(set(gewaehlt))


def anwenden(daten, aenderungen, indizes):
    neu = copy.deepcopy(daten)
    zeilen = []
    for i in indizes:
        a = aenderungen[i]
        aktion = a.get("aktion")
        if aktion not in AKTIONEN:
            sys.exit(f"FEHLER: Änderung {i + 1}: unbekannte aktion '{aktion}'")
        bereich = a.get("bereich", "regelungen")
        if bereich not in BEREICHE:
            sys.exit(f"FEHLER: Änderung {i + 1}: unbekannter bereich '{bereich}'")
        regs = neu.setdefault(bereich, [])
        rid = ziel_id(a)
        pos = next((k for k, r in enumerate(regs) if r["id"] == rid), None)
        kopf = f"[{i + 1}] {aktion.upper()} {rid}{' (Abkommen)' if bereich == 'anerkennungen' else ''}: " \
               f"{a.get('begruendung', '')}"
        zeilen.append(kopf)
        if aktion == "aendern":
            if pos is None:
                sys.exit(f"FEHLER: Änderung {i + 1}: id '{rid}' nicht im Datensatz")
            for feld, wert in a.get("felder", {}).items():
                if feld == "id":
                    sys.exit(f"FEHLER: Änderung {i + 1}: id darf nicht geändert werden")
                alt = regs[pos].get(feld)
                if alt != wert:
                    zeilen.append(f"      {feld}: {kurz(alt)}")
                    zeilen.append(f"   -> {feld}: {kurz(wert)}")
                regs[pos][feld] = wert
        elif aktion == "hinzufuegen":
            if pos is not None:
                sys.exit(f"FEHLER: Änderung {i + 1}: id '{rid}' existiert bereits")
            e = a["eintrag"]
            regs.append(e)
            if bereich == "anerkennungen":
                abd = e.get("abdeckung", {})
                zeilen.append(f"   + {titel(e)} ({e.get('art')}; MVO: {abd.get('mvo', {}).get('stufe')}, "
                              f"CRA: {abd.get('cra', {}).get('stufe')}; "
                              f"{', '.join(l.get('iso3', '?') for l in e.get('laender', []))})")
            else:
                zeilen.append(f"   + {titel(e)} ({e.get('status')}, "
                              f"Industriemaschinen: {e.get('anwendbarkeit_industriemaschinen')})")
        else:
            if pos is None:
                sys.exit(f"FEHLER: Änderung {i + 1}: id '{rid}' nicht im Datensatz")
            zeilen.append(f"   - {titel(regs[pos])}")
            del regs[pos]
        for b in a.get("belege", []):
            zeilen.append(f"     Beleg: {b}")
    return neu, zeilen


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("vorschlag", type=Path)
    ap.add_argument("--data", default=SKILL_DIR / "data" / "regulations.json", type=Path)
    ap.add_argument("--anwenden", action="store_true", help="Änderungen schreiben (sonst nur Vorschau)")
    ap.add_argument("--nur", default="", help="Kommagetrennte Nummern (1-basiert) oder ids")
    args = ap.parse_args()

    daten = json.loads(args.data.read_text(encoding="utf-8-sig"))
    vorschlag = json.loads(args.vorschlag.read_text(encoding="utf-8-sig"))
    aenderungen = vorschlag.get("aenderungen", [])
    if not aenderungen:
        print("Keine Änderungen im Vorschlag.")
        return

    indizes = auswahl(aenderungen, args.nur)
    neu, zeilen = anwenden(daten, aenderungen, indizes)
    neu["stand"] = date.today().isoformat()
    print("\n".join(zeilen))

    fehler, warnungen = validiere(neu)
    if fehler:
        for f in fehler:
            print(f"FEHLER: {f}", file=sys.stderr)
        sys.exit("Vorschlag ergibt einen ungültigen Datensatz, nichts geschrieben.")

    if not args.anwenden:
        print(f"\nVORSCHAU: {len(indizes)} von {len(aenderungen)} Änderungen gültig. "
              "Mit --anwenden übernehmen.")
        return

    args.data.write_text(json.dumps(neu, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"\nOK: {len(indizes)} Änderungen übernommen, stand = {neu['stand']}, "
          f"{len(warnungen)} Einträge noch ungeprüft -> {args.data}")


if __name__ == "__main__":
    main()
