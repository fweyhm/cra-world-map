"""Validiert regulations.json und rendert das CRA-Weltkarten-Dashboard.

Aufruf:
    python render.py [--data PFAD] [--out PFAD]
"""
import argparse
import json
import re
import shutil
import sys
from datetime import date
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
PLUGIN_DIR = SKILL_DIR.parent.parent
PLATZHALTER = "/*__CRA_DATA__*/null"
KARTE = "countries-50m.json"  # world-atlas@2.0.2 (Natural Earth), liegt in assets/

STATUS = {"in_kraft", "verabschiedet", "entwurf", "freiwillig"}
VERBINDLICHKEIT = {"pflicht", "teilweise_pflicht", "freiwillig"}
ANWENDBARKEIT = {"ja", "teilweise", "zu_pruefen", "nein"}
STANDARD_FILTER = "ja,teilweise"
PFLICHTFELDER = ["id", "name", "kurzname", "jurisdiktion", "laender", "status",
                 "verbindlichkeit", "anwendbarkeit_industriemaschinen", "begruendung_anwendbarkeit",
                 "geltungsbereich", "stichtage", "quelle", "geprueft_am"]


def ist_datum(s):
    try:
        date.fromisoformat(s)
        return True
    except (TypeError, ValueError):
        return False


EN_TEXTFELDER = ["name", "kurzname", "jurisdiktion", "begruendung_anwendbarkeit", "geltungsbereich"]

# Anerkennung über Abkommen: Länder, in denen Konformität mit EU-Maschinenverordnung (mvo)
# bzw. CRA (cra) über ein Abkommen oder eine Anerkennungsregelung Marktzugang verschafft.
ART = {"gleiches_recht", "gegenseitige_anerkennung", "zollunion", "einseitige_anerkennung",
       "konformitaetsbewertung", "assoziierung", "nationale_regelung"}
ABDECKUNG = {"ja", "teilweise", "nein", "offen"}
QUELLENTYP = {"primaer", "sekundaer"}
RECHTSAKT = {"mvo", "cra"}
MELDUNG_PFLICHT = ["id", "datum", "rechtsakt", "titel", "zusammenfassung", "herausgeber", "quelle", "quellentyp"]
ANERKENNUNG_PFLICHT = ["id", "abkommen", "kurzname", "art", "laender", "abdeckung", "stichtage",
                       "quelle", "geprueft_am"]


# Englische Fassung der Prüfmeldungen (Reihenfolge wichtig: längere Muster zuerst)
MELDUNGEN_EN = [
    (r"^Regelung #", "Regulation #"),
    (r"^Abkommen #", "Agreement #"),
    (r"ungültiger iso3 '(.*?)'", r"invalid iso3 '\1'"),
    (r"ungültiger iso_n3 '(.*?)' \(dreistellig, String\)", r"invalid iso_n3 '\1' (three digits, string)"),
    (r"Feld '(.*?)' fehlt", r"field '\1' missing"),
    (r"doppelte id", "duplicate id"),
    (r"ungültige art '(.*?)'", r"invalid art '\1'"),
    (r"abdeckung\.(\w+)\.stufe muss eines von (.*) sein", r"abdeckung.\1.stufe must be one of \2"),
    (r"abdeckung\.(\w+)\.begruendung ist leer", r"abdeckung.\1.begruendung is empty"),
    (r"abdeckung\.(\w+)\.legal_frage ist leer \(Feld weglassen oder Frage angeben\)",
     r"abdeckung.\1.legal_frage is empty (omit the field or state the question)"),
    (r"en\.legal_frage\.(\w+) fehlt", r"en.legal_frage.\1 missing"),
    (r"^Meldung #", "News item #"),
    (r"datum ist kein ISO-Datum", "datum is not an ISO date"),
    (r"rechtsakt muss eine nicht leere Liste aus (.*) sein", r"rechtsakt must be a non-empty list of \1"),
    (r"quellentyp muss eines von (.*) sein", r"quellentyp must be one of \1"),
    (r"'meldungen_stand' ist kein ISO-Datum", "'meldungen_stand' is not an ISO date"),
    (r"liegt nach meldungen_stand", "is after meldungen_stand"),
    (r"en\.(titel|zusammenfassung) fehlt", r"en.\1 missing"),
    (r"bei art 'konformitaetsbewertung' genügt EU-Konformität nicht; abdeckung\.(\w+)\.stufe muss 'nein' "
     r"oder 'offen' sein \(Umfang in der Begründung nennen\)",
     r"with art 'konformitaetsbewertung' EU compliance is not enough; abdeckung.\1.stufe must be 'nein' or "
     r"'offen' (state the scope in the rationale)"),
    (r"quelle muss eine https-URL sein", "quelle must be an https URL"),
    (r"geprueft_am ist kein ISO-Datum", "geprueft_am is not an ISO date"),
    (r"noch nicht gegen Primärquelle geprüft", "not yet verified against the primary source"),
    (r"Stichtag mit ungültigem Datum '(.*?)'", r"deadline with invalid date '\1'"),
    (r"englischer Ländername \(name_en\) fehlt für (\w+)", r"English country name (name_en) missing for \1"),
    (r"englische Übersetzung \(en\) fehlt, Dashboard zeigt Deutsch",
     "English translation (en) missing, dashboard shows German"),
    (r"englische Übersetzung \(en\) fehlt", "English translation (en) missing"),
    (r"en\.abdeckung\.(\w+) \(Begründung\) fehlt", r"en.abdeckung.\1 (rationale) missing"),
    (r"en\.(\w+) fehlt oder ist leer", r"en.\1 missing or empty"),
    (r"en\.stichtage muss je Stichtag einen Ereignistext enthalten \(gleiche Reihenfolge\)",
     "en.stichtage must contain one event text per deadline (same order)"),
    (r"en\.stichtage muss je Stichtag einen Ereignistext enthalten",
     "en.stichtage must contain one event text per deadline"),
    (r"'en' muss ein Objekt sein", "'en' must be an object"),
    (r"en\.verfahrensstand fehlt \(status 'entwurf'\)", "en.verfahrensstand missing (status 'entwurf')"),
    (r"en\.kernpflichten muss gleich viele Einträge haben wie kernpflichten",
     "en.kernpflichten must have as many entries as kernpflichten"),
    (r"hinweis und en\.hinweis sind nicht beide gesetzt", "hinweis and en.hinweis are not both set"),
    (r"'stand' fehlt oder ist kein ISO-Datum", "'stand' missing or not an ISO date"),
    (r"ungültiger status '(.*?)'", r"invalid status '\1'"),
    (r"ungültige verbindlichkeit '(.*?)'", r"invalid verbindlichkeit '\1'"),
    (r"ungültige anwendbarkeit_industriemaschinen '(.*?)'", r"invalid anwendbarkeit_industriemaschinen '\1'"),
    (r"begruendung_anwendbarkeit ist leer", "begruendung_anwendbarkeit is empty"),
    (r"Bei status 'entwurf' ist 'verfahrensstand' Pflicht", "with status 'entwurf', 'verfahrensstand' is required"),
    (r"keine Regelungen im Datensatz", "no regulations in the dataset"),
]


def meldung(text, sprache="de"):
    """Prüfmeldung in der gewünschten Sprache ('de' unverändert, 'en' übersetzt)."""
    if sprache != "en":
        return text
    for muster, ersatz in MELDUNGEN_EN:
        text = re.sub(muster, ersatz, text)
    return text


def pruefe_laender(liste, ref, fehler):
    for l in liste:
        if not re.fullmatch(r"[A-Z]{3}", l.get("iso3", "")):
            fehler.append(f"{ref}: ungültiger iso3 '{l.get('iso3')}'")
        if not re.fullmatch(r"\d{3}", l.get("iso_n3", "")):
            fehler.append(f"{ref}: ungültiger iso_n3 '{l.get('iso_n3')}' (dreistellig, String)")


def validiere_anerkennungen(daten, fehler, warnungen):
    ids = set()
    for i, a in enumerate(daten.get("anerkennungen", [])):
        ref = f"Abkommen #{i + 1} ({a.get('id', '?')})"
        for f in ANERKENNUNG_PFLICHT:
            if f not in a:
                fehler.append(f"{ref}: Feld '{f}' fehlt")
        if a.get("id") in ids:
            fehler.append(f"{ref}: doppelte id")
        ids.add(a.get("id"))
        if a.get("art") not in ART:
            fehler.append(f"{ref}: ungültige art '{a.get('art')}'")
        for k in ("mvo", "cra"):
            abd = (a.get("abdeckung") or {}).get(k) or {}
            if abd.get("stufe") not in ABDECKUNG:
                fehler.append(f"{ref}: abdeckung.{k}.stufe muss eines von {sorted(ABDECKUNG)} sein")
            if not str(abd.get("begruendung", "")).strip():
                fehler.append(f"{ref}: abdeckung.{k}.begruendung ist leer")
            # Optionales Zusatzmerkmal: durch die Rechtsabteilung zu klären (konkrete Frage, jede Stufe möglich)
            if "legal_frage" in abd and not str(abd.get("legal_frage") or "").strip():
                fehler.append(f"{ref}: abdeckung.{k}.legal_frage ist leer (Feld weglassen oder Frage angeben)")
            # Stufe beschreibt, ob EU-Konformität Marktzugang verschafft. Reine Prüfstellen-MRAs tun das nicht.
            if a.get("art") == "konformitaetsbewertung" and abd.get("stufe") in ("ja", "teilweise"):
                fehler.append(f"{ref}: bei art 'konformitaetsbewertung' genügt EU-Konformität nicht; "
                              f"abdeckung.{k}.stufe muss 'nein' oder 'offen' sein (Umfang in der Begründung nennen)")
        if not str(a.get("quelle", "")).startswith("https://"):
            fehler.append(f"{ref}: quelle muss eine https-URL sein")
        if a.get("geprueft_am") is not None and not ist_datum(a["geprueft_am"]):
            fehler.append(f"{ref}: geprueft_am ist kein ISO-Datum")
        if a.get("geprueft_am") is None:
            warnungen.append(f"{ref}: noch nicht gegen Primärquelle geprüft")
        pruefe_laender(a.get("laender", []), ref, fehler)
        for s in a.get("stichtage", []):
            if not ist_datum(s.get("datum")):
                fehler.append(f"{ref}: Stichtag mit ungültigem Datum '{s.get('datum')}'")
        for l in a.get("laender", []):
            if not str(l.get("name_en", "")).strip():
                warnungen.append(f"{ref}: englischer Ländername (name_en) fehlt für {l.get('iso3')}")
        en = a.get("en")
        if en is None:
            warnungen.append(f"{ref}: englische Übersetzung (en) fehlt")
            continue
        for f in ("abkommen", "kurzname"):
            if not str(en.get(f, "")).strip():
                fehler.append(f"{ref}: en.{f} fehlt oder ist leer")
        for k in ("mvo", "cra"):
            if not str((en.get("abdeckung") or {}).get(k, "")).strip():
                fehler.append(f"{ref}: en.abdeckung.{k} (Begründung) fehlt")
            if (a.get("abdeckung") or {}).get(k, {}).get("legal_frage") and \
                    not str((en.get("legal_frage") or {}).get(k, "")).strip():
                fehler.append(f"{ref}: en.legal_frage.{k} fehlt")
        if len(en.get("stichtage", [])) != len(a.get("stichtage", [])):
            fehler.append(f"{ref}: en.stichtage muss je Stichtag einen Ereignistext enthalten")


def pruefe_englisch(r, ref, fehler, warnungen):
    """Prüft den optionalen englischen Block 'en' und die Ländernamen 'name_en'."""
    for l in r.get("laender", []):
        if not str(l.get("name_en", "")).strip():
            warnungen.append(f"{ref}: englischer Ländername (name_en) fehlt für {l.get('iso3')}")
    en = r.get("en")
    if en is None:
        warnungen.append(f"{ref}: englische Übersetzung (en) fehlt, Dashboard zeigt Deutsch")
        return
    if not isinstance(en, dict):
        fehler.append(f"{ref}: 'en' muss ein Objekt sein")
        return
    for f in EN_TEXTFELDER:
        if not str(en.get(f, "")).strip():
            fehler.append(f"{ref}: en.{f} fehlt oder ist leer")
    if r.get("status") == "entwurf" and not str(en.get("verfahrensstand", "")).strip():
        fehler.append(f"{ref}: en.verfahrensstand fehlt (status 'entwurf')")
    if len(en.get("kernpflichten", [])) != len(r.get("kernpflichten", [])):
        fehler.append(f"{ref}: en.kernpflichten muss gleich viele Einträge haben wie kernpflichten")
    if len(en.get("stichtage", [])) != len(r.get("stichtage", [])):
        fehler.append(f"{ref}: en.stichtage muss je Stichtag einen Ereignistext enthalten (gleiche Reihenfolge)")
    if bool(str(r.get("hinweis", "")).strip()) != bool(str(en.get("hinweis", "")).strip()):
        warnungen.append(f"{ref}: hinweis und en.hinweis sind nicht beide gesetzt")


def validiere(daten):
    fehler, warnungen = [], []
    if not ist_datum(daten.get("stand")):
        fehler.append("'stand' fehlt oder ist kein ISO-Datum")
    ids = set()
    for i, r in enumerate(daten.get("regelungen", [])):
        ref = f"Regelung #{i + 1} ({r.get('id', '?')})"
        for f in PFLICHTFELDER:
            if f not in r:
                fehler.append(f"{ref}: Feld '{f}' fehlt")
        if r.get("id") in ids:
            fehler.append(f"{ref}: doppelte id")
        ids.add(r.get("id"))
        if r.get("status") not in STATUS:
            fehler.append(f"{ref}: ungültiger status '{r.get('status')}'")
        if r.get("verbindlichkeit") not in VERBINDLICHKEIT:
            fehler.append(f"{ref}: ungültige verbindlichkeit '{r.get('verbindlichkeit')}'")
        if r.get("anwendbarkeit_industriemaschinen") not in ANWENDBARKEIT:
            fehler.append(f"{ref}: ungültige anwendbarkeit_industriemaschinen "
                          f"'{r.get('anwendbarkeit_industriemaschinen')}'")
        if not str(r.get("begruendung_anwendbarkeit", "")).strip():
            fehler.append(f"{ref}: begruendung_anwendbarkeit ist leer")
        if r.get("status") == "entwurf" and not str(r.get("verfahrensstand", "")).strip():
            fehler.append(f"{ref}: Bei status 'entwurf' ist 'verfahrensstand' Pflicht")
        if not str(r.get("quelle", "")).startswith("https://"):
            fehler.append(f"{ref}: quelle muss eine https-URL sein")
        if r.get("geprueft_am") is not None and not ist_datum(r["geprueft_am"]):
            fehler.append(f"{ref}: geprueft_am ist kein ISO-Datum")
        if r.get("geprueft_am") is None:
            warnungen.append(f"{ref}: noch nicht gegen Primärquelle geprüft")
        for l in r.get("laender", []):
            if not re.fullmatch(r"[A-Z]{3}", l.get("iso3", "")):
                fehler.append(f"{ref}: ungültiger iso3 '{l.get('iso3')}'")
            if not re.fullmatch(r"\d{3}", l.get("iso_n3", "")):
                fehler.append(f"{ref}: ungültiger iso_n3 '{l.get('iso_n3')}' (dreistellig, String)")
        for s in r.get("stichtage", []):
            if not ist_datum(s.get("datum")):
                fehler.append(f"{ref}: Stichtag mit ungültigem Datum '{s.get('datum')}'")
        pruefe_englisch(r, ref, fehler, warnungen)
    if not daten.get("regelungen"):
        fehler.append("keine Regelungen im Datensatz")
    validiere_anerkennungen(daten, fehler, warnungen)
    validiere_meldungen(daten, fehler)
    return fehler, warnungen


def validiere_meldungen(daten, fehler):
    """Newsfeed: Meldungen zu Maschinenverordnung und CRA (Anzeige: 30 Tage bis meldungen_stand)."""
    stand = daten.get("meldungen_stand")
    if stand is not None and not ist_datum(stand):
        fehler.append("'meldungen_stand' ist kein ISO-Datum")
        stand = None
    ids = set()
    for i, m in enumerate(daten.get("meldungen", [])):
        ref = f"Meldung #{i + 1} ({m.get('id', '?')})"
        for f in MELDUNG_PFLICHT:
            if f not in m:
                fehler.append(f"{ref}: Feld '{f}' fehlt")
        if m.get("id") in ids:
            fehler.append(f"{ref}: doppelte id")
        ids.add(m.get("id"))
        if not ist_datum(m.get("datum")):
            fehler.append(f"{ref}: datum ist kein ISO-Datum")
        elif stand and m["datum"] > stand:
            fehler.append(f"{ref}: datum {m['datum']} liegt nach meldungen_stand {stand}")
        ra = m.get("rechtsakt")
        if not isinstance(ra, list) or not ra or not set(ra) <= RECHTSAKT:
            fehler.append(f"{ref}: rechtsakt muss eine nicht leere Liste aus {sorted(RECHTSAKT)} sein")
        if m.get("quellentyp") not in QUELLENTYP:
            fehler.append(f"{ref}: quellentyp muss eines von {sorted(QUELLENTYP)} sein")
        if not str(m.get("quelle", "")).startswith("https://"):
            fehler.append(f"{ref}: quelle muss eine https-URL sein")
        en = m.get("en") or {}
        for f in ("titel", "zusammenfassung"):
            if not str(en.get(f, "")).strip():
                fehler.append(f"{ref}: en.{f} fehlt")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=SKILL_DIR / "data" / "regulations.json", type=Path)
    ap.add_argument("--out", default=PLUGIN_DIR / "dist" / "cra-dashboard.html", type=Path)
    ap.add_argument("--anwendbarkeit", "--applicability", dest="anwendbarkeit", default=STANDARD_FILTER,
                    help="Kommagetrennte Werte von anwendbarkeit_industriemaschinen, die angezeigt werden "
                         f"(Standard: {STANDARD_FILTER}) / comma-separated applicability values, also "
                         "yes,partly,to_check,no")
    ap.add_argument("--sprache", "--lang", dest="sprache", choices=["auto", "de", "en"], default="auto",
                    help="Sprache der Meldungen / message language")
    args = ap.parse_args()
    if args.sprache == "auto":
        from list_country import systemsprache  # erst hier, list_country importiert render
        sprache = systemsprache()
    else:
        sprache = args.sprache
    en = sprache == "en"
    FEHLER, WARNUNG = ("ERROR", "WARNING") if en else ("FEHLER", "WARNUNG")
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")

    englisch = {"yes": "ja", "partly": "teilweise", "to_check": "zu_pruefen", "no": "nein"}
    filter_werte = {englisch.get(w.strip(), w.strip()) for w in args.anwendbarkeit.split(",") if w.strip()}
    if not filter_werte <= ANWENDBARKEIT:
        unbekannt = sorted(filter_werte - ANWENDBARKEIT)
        sys.exit(f"{FEHLER}: " + (f"unknown values for --applicability: {unbekannt}" if en
                                  else f"unbekannte Werte für --anwendbarkeit: {unbekannt}"))

    daten = json.loads(args.data.read_text(encoding="utf-8-sig"))
    fehler, warnungen = validiere(daten)
    for w in warnungen:
        print(f"{WARNUNG}: {meldung(w, sprache)}")
    if fehler:
        for f in fehler:
            print(f"{FEHLER}: {meldung(f, sprache)}", file=sys.stderr)
        sys.exit(1)

    angezeigt = [r for r in daten["regelungen"] if r["anwendbarkeit_industriemaschinen"] in filter_werte]
    if not angezeigt:
        sys.exit(f"{FEHLER}: " + ("no regulation left after the filter" if en
                                  else "nach dem Filter bleibt keine Regelung übrig"))
    daten = {
        **daten,
        "regelungen": angezeigt,
        "ausgeschlossen": [
            {k: r[k] for k in ("kurzname", "jurisdiktion", "anwendbarkeit_industriemaschinen",
                               "begruendung_anwendbarkeit", "en") if k in r}
            for r in daten["regelungen"] if r["anwendbarkeit_industriemaschinen"] not in filter_werte
        ],
    }

    vorlage = (SKILL_DIR / "assets" / "map-template.html").read_text(encoding="utf-8-sig")
    if PLATZHALTER not in vorlage:
        sys.exit("FEHLER: Platzhalter in der Vorlage nicht gefunden")
    # '</' escapen, damit Daten das <script>-Tag nicht schließen können
    json_text = json.dumps(daten, ensure_ascii=False).replace("</", "<\\/")
    seite = vorlage.replace(PLATZHALTER, json_text)
    karte = SKILL_DIR / "assets" / KARTE

    # 1) Vollständige Seite für die lokale Ansicht
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(seite, encoding="utf-8")
    shutil.copyfile(karte, args.out.parent / KARTE)

    # 2) Artifact-Variante: ohne doctype/html/head/body, da das Artifact-Gerüst diese selbst setzt
    art_dir = args.out.parent / "artifact"
    art_dir.mkdir(exist_ok=True)
    kopf = re.search(r"<head>(.*?)</head>", seite, re.S | re.I)
    rumpf = re.search(r"<body>(.*?)</body>", seite, re.S | re.I)
    if not (kopf and rumpf):
        sys.exit("FEHLER: <head>/<body> in der Vorlage nicht gefunden")
    kopf_inhalt = re.sub(r"<meta (charset|name=\"viewport\")[^>]*>\s*", "", kopf.group(1), flags=re.I)
    (art_dir / args.out.name).write_text(kopf_inhalt.strip() + "\n" + rumpf.group(1).strip() + "\n",
                                         encoding="utf-8")
    shutil.copyfile(karte, art_dir / KARTE)
    if en:
        print(f"OK: {len(angezeigt)} regulations shown, {len(daten['ausgeschlossen'])} excluded "
              f"(filter: {','.join(sorted(filter_werte))}) -> {args.out}")
    else:
        print(f"OK: {len(angezeigt)} Regelungen angezeigt, {len(daten['ausgeschlossen'])} ausgeschlossen "
              f"(Filter: {','.join(sorted(filter_werte))}) -> {args.out}")


if __name__ == "__main__":
    main()
