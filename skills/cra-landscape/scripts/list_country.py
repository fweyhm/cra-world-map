"""Gibt für ein Land alle erfassten Regelungen mit Links zu den Quellen aus (Markdown).
Lists all recorded regulations for a country with links to the sources (Markdown).

Aufruf / Usage:
    python list_country.py Deutschland
    python list_country.py CHE
    python list_country.py "United Kingdom" --sprache en --datei list-uk.md
    python list_country.py Japan --nur-anwendbar

Sprache / language: --sprache de|en|auto (Standard auto). Bei auto gilt:
Umgebungsvariable CRA_MAP_SPRACHE, sonst die Anzeigesprache des Betriebssystems
(Windows: Benutzeroberflächensprache; macOS/Linux: LANG/LC_ALL), sonst Englisch.
"""
import argparse
import difflib
import json
import locale
import os
import re
import sys
import unicodedata
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from render import SKILL_DIR  # noqa: E402

RANG = {"in_kraft": 0, "verabschiedet": 1, "freiwillig": 2, "entwurf": 3}

TEXTE = {
    "de": {
        "status": {"in_kraft": "In Kraft", "verabschiedet": "Verabschiedet", "entwurf": "In Vorbereitung",
                   "freiwillig": "Freiwillig"},
        "verb": {"pflicht": "Pflicht", "teilweise_pflicht": "Teilweise Pflicht", "freiwillig": "Freiwillig"},
        "anw": {"ja": "Anwendbar", "teilweise": "Teilweise anwendbar", "zu_pruefen": "Zu prüfen",
                "nein": "Nicht anwendbar"},
        "kopf": ["Regelung", "Jurisdiktion", "Status", "Verbindlichkeit", "Industriemaschinen",
                 "Nächster Stichtag", "Geprüft", "Quelle"],
        "offen": "offen", "primaer": "Primärquelle", "weitere": "weitere",
        "titel": "Regelungen", "datenstand": "Datenstand",
        "n_anwendbar": "{} auf Industriemaschinen anwendbar", "n_weitere": ", {} weitere erfasst",
        "h_anwendbar": "Auf Industriemaschinen anwendbar",
        "keine": "Keine erfasste Regelung ist auf Industriemaschinen anwendbar.",
        "h_weitere": "Weitere erfasste Regelungen (nicht oder noch nicht nachweislich anwendbar)",
        "h_details": "Details",
        "verfahrensstand": "Verfahrensstand", "geltungsbereich": "Geltungsbereich",
        "industriemaschinen": "Industriemaschinen", "kernpflichten": "Kernpflichten", "stichtage": "Stichtage",
        "quelle": "Quelle", "weitere_quelle": "Weitere Quelle", "hinweis": "Hinweis",
        "fuss": "Informationsübersicht ohne Anspruch auf Vollständigkeit; keine Rechtsberatung. "
                "Einträge mit „offen“ sind noch nicht vollständig gegen die Primärquelle geprüft.",
        "nicht_gefunden": "Für „{}“ ist im Datensatz keine Regelung erfasst.",
        "meinten": "Meinten Sie: {}?", "erfasst": "Erfasste Länder: {}", "geschrieben": "Geschrieben: {}",
    },
    "en": {
        "status": {"in_kraft": "In force", "verabschiedet": "Adopted", "entwurf": "In preparation",
                   "freiwillig": "Voluntary"},
        "verb": {"pflicht": "Mandatory", "teilweise_pflicht": "Partly mandatory", "freiwillig": "Voluntary"},
        "anw": {"ja": "Applicable", "teilweise": "Partly applicable", "zu_pruefen": "To be checked",
                "nein": "Not applicable"},
        "kopf": ["Regulation", "Jurisdiction", "Status", "Binding force", "Industrial machinery",
                 "Next deadline", "Verified", "Source"],
        "offen": "open", "primaer": "Primary source", "weitere": "further",
        "titel": "Regulations", "datenstand": "Data as of",
        "n_anwendbar": "{} applicable to industrial machinery", "n_weitere": ", {} further recorded",
        "h_anwendbar": "Applicable to industrial machinery",
        "keine": "No recorded regulation applies to industrial machinery.",
        "h_weitere": "Further recorded regulations (not, or not yet demonstrably, applicable)",
        "h_details": "Details",
        "verfahrensstand": "Procedure status", "geltungsbereich": "Scope",
        "industriemaschinen": "Industrial machinery", "kernpflichten": "Key obligations", "stichtage": "Deadlines",
        "quelle": "Source", "weitere_quelle": "Further source", "hinweis": "Note",
        "fuss": "Informational overview without claim to completeness; not legal advice. "
                "Entries marked \"open\" have not yet been fully verified against the primary source.",
        "nicht_gefunden": "No regulation is recorded for \"{}\".",
        "meinten": "Did you mean: {}?", "erfasst": "Recorded countries: {}", "geschrieben": "Written: {}",
    },
}

# Gängige Kurz- und Fremdbezeichnungen -> ISO-3166-alpha-3 (englische Namen kommen aus name_en)
ALIASE = {
    "uk": "GBR", "gb": "GBR", "grossbritannien": "GBR", "great britain": "GBR", "england": "GBR",
    "usa": "USA", "us": "USA", "amerika": "USA", "america": "USA",
    "suisse": "CHE", "turkei": "TUR", "turkey": "TUR", "holland": "NLD", "czech republic": "CZE",
}

SPRACHE = "de"


def t(k):
    return TEXTE[SPRACHE][k]


def systemsprache():
    """Sprache aus Umgebung bzw. Betriebssystem ermitteln: 'de' oder 'en'."""
    env = os.environ.get("CRA_MAP_SPRACHE", "").strip().lower()[:2]
    if env in TEXTE:
        return env
    if sys.platform == "win32":
        try:
            import ctypes
            lcid = ctypes.windll.kernel32.GetUserDefaultUILanguage()
            return "de" if (lcid & 0x3FF) == 0x07 else "en"  # primäre Sprach-ID 0x07 = Deutsch
        except (AttributeError, OSError):
            pass
    for var in ("LC_ALL", "LC_MESSAGES", "LANG", "LANGUAGE"):
        wert = os.environ.get(var, "")
        if wert and wert not in ("C", "POSIX"):
            return "de" if wert.lower().startswith("de") else "en"
    try:
        loc = locale.getlocale()[0] or ""
    except ValueError:
        loc = ""
    return "de" if loc.lower().startswith(("de", "german")) else "en"


def tx(r, feld):
    """Feld in der aktiven Sprache; fällt auf Deutsch zurück, wenn keine Übersetzung vorliegt."""
    if SPRACHE == "en":
        wert = (r.get("en") or {}).get(feld)
        if wert:
            return wert
    return r.get(feld)


def ereignis(r, i):
    if SPRACHE == "en":
        en = (r.get("en") or {}).get("stichtage") or []
        if i < len(en) and en[i]:
            return en[i]
    return r["stichtage"][i]["ereignis"]


def landname(l):
    return l.get("name_en") or l["name"] if SPRACHE == "en" else l["name"]


def norm(s):
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower()
    return re.sub(r"\s+", " ", s).strip()


def laenderindex(regelungen):
    idx = {}
    for r in regelungen:
        for l in r["laender"]:
            idx.setdefault(l["iso3"], l)
    return idx


def finde_land(eingabe, idx):
    e = norm(eingabe)
    for iso3, l in idx.items():
        if e in (norm(iso3), norm(l["iso_n3"]), norm(l["name"]), norm(l.get("name_en", ""))):
            return iso3
    if e in ALIASE and ALIASE[e] in idx:
        return ALIASE[e]
    if len(e) < 3:
        return None
    treffer = {iso3 for iso3, l in idx.items()
               if norm(l["name"]).startswith(e) or norm(l.get("name_en", "")).startswith(e)}
    return treffer.pop() if len(treffer) == 1 else None


def fmt_datum(iso):
    j, m, d = iso.split("-")
    return f"{d}.{m}.{j}" if SPRACHE == "de" else iso


def naechster_stichtag(r, heute):
    kuenftig = sorted((s["datum"], i) for i, s in enumerate(r["stichtage"]) if s["datum"] >= heute)
    return kuenftig[0] if kuenftig else None


def zelle(text):
    return str(text).replace("|", "\\|").replace("\n", " ")


def weitere_links(r):
    links = re.findall(r"https://[^\s)\"']+", r.get("hinweis", "") or "")
    return [u.rstrip(".,;") for u in links if u.rstrip(".,;") != r["quelle"]]


def tabelle(regs, heute):
    kopf = t("kopf")
    zeilen = ["| " + " | ".join(kopf) + " |", "|" + "---|" * len(kopf)]
    for r in regs:
        n = naechster_stichtag(r, heute)
        stichtag = f"{fmt_datum(n[0])} ({zelle(ereignis(r, n[1]))})" if n else "–"
        geprueft = fmt_datum(r["geprueft_am"]) if r["geprueft_am"] else t("offen")
        quellen = [f"[{t('primaer')}]({r['quelle']})"] + \
                  [f"[{t('weitere')} {i}]({u})" for i, u in enumerate(weitere_links(r), 1)]
        zeilen.append(f"| **{zelle(tx(r, 'name'))}** | {zelle(tx(r, 'jurisdiktion'))} | "
                      f"{t('status')[r['status']]} | {t('verb')[r['verbindlichkeit']]} | "
                      f"{t('anw')[r['anwendbarkeit_industriemaschinen']]} | "
                      f"{stichtag} | {geprueft} | {' · '.join(quellen)} |")
    return zeilen


def details(regs):
    zeilen = []
    for r in regs:
        zeilen.append(f"### {tx(r, 'name')}")
        if r.get("verfahrensstand"):
            zeilen.append(f"- **{t('verfahrensstand')}:** {tx(r, 'verfahrensstand')}")
        zeilen.append(f"- **{t('geltungsbereich')}:** {tx(r, 'geltungsbereich')}")
        zeilen.append(f"- **{t('industriemaschinen')}:** {t('anw')[r['anwendbarkeit_industriemaschinen']]}. "
                      f"{tx(r, 'begruendung_anwendbarkeit')}")
        pflichten = tx(r, "kernpflichten") or []
        if pflichten:
            zeilen.append(f"- **{t('kernpflichten')}:** " + "; ".join(pflichten))
        if r["stichtage"]:
            zeilen.append(f"- **{t('stichtage')}:** " + "; ".join(
                f"{fmt_datum(s['datum'])} {ereignis(r, i)}" for i, s in enumerate(r["stichtage"])))
        zeilen.append(f"- **{t('quelle')}:** {r['quelle']}")
        for u in weitere_links(r):
            zeilen.append(f"- **{t('weitere_quelle')}:** {u}")
        if r.get("hinweis"):
            zeilen.append(f"- **{t('hinweis')}:** {tx(r, 'hinweis')}")
        zeilen.append("")
    return zeilen


def main():
    global SPRACHE
    ap = argparse.ArgumentParser()
    ap.add_argument("land", help="Ländername (deutsch oder englisch), ISO-3-Code (DEU) oder numerischer Code (276)")
    ap.add_argument("--data", default=SKILL_DIR / "data" / "regulations.json", type=Path)
    ap.add_argument("--nur-anwendbar", "--applicable-only", dest="nur_anwendbar", action="store_true",
                    help="nur Regelungen, die auf Industriemaschinen anwendbar sind / applicable regulations only")
    ap.add_argument("--ohne-details", "--no-details", dest="ohne_details", action="store_true",
                    help="nur die Tabelle ausgeben / table only")
    ap.add_argument("--datei", "--file", dest="datei", type=Path,
                    help="Ausgabe zusätzlich in diese Markdown-Datei schreiben / also write to this Markdown file")
    ap.add_argument("--sprache", "--lang", dest="sprache", choices=["auto", "de", "en"], default="auto",
                    help="Ausgabesprache (Standard: auto = Betriebssystemsprache)")
    args = ap.parse_args()
    SPRACHE = systemsprache() if args.sprache == "auto" else args.sprache
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")  # Windows-Konsole: Sonderzeichen wie „ “ und ★

    daten = json.loads(args.data.read_text(encoding="utf-8-sig"))
    idx = laenderindex(daten["regelungen"])
    iso3 = finde_land(args.land, idx)
    if not iso3:
        namen = sorted(landname(l) for l in idx.values())
        alle_namen = sorted({n for l in idx.values() for n in (l["name"], l.get("name_en")) if n})
        vorschlaege = difflib.get_close_matches(args.land, alle_namen, n=3, cutoff=0.5)
        print(t("nicht_gefunden").format(args.land))
        if vorschlaege:
            print(t("meinten").format(", ".join(vorschlaege)))
        print(t("erfasst").format(", ".join(namen)))
        sys.exit(2)

    heute = date.today().isoformat()
    regs = [r for r in daten["regelungen"] if any(l["iso3"] == iso3 for l in r["laender"])]
    regs.sort(key=lambda r: (RANG[r["status"]], tx(r, "name")))
    anwendbar = [r for r in regs if r["anwendbarkeit_industriemaschinen"] in ("ja", "teilweise")]
    weitere = [r for r in regs if r not in anwendbar]

    land = landname(idx[iso3])
    aus = [f"# {t('titel')}: {land} ({iso3})", "",
           f"{t('datenstand')} {fmt_datum(daten['stand'])} · {t('n_anwendbar').format(len(anwendbar))}"
           + ("" if args.nur_anwendbar else t("n_weitere").format(len(weitere))), ""]
    if anwendbar:
        aus += [f"## {t('h_anwendbar')}", ""] + tabelle(anwendbar, heute) + [""]
    else:
        aus += [t("keine"), ""]
    if weitere and not args.nur_anwendbar:
        aus += [f"## {t('h_weitere')}", ""] + tabelle(weitere, heute) + [""]
    if not args.ohne_details:
        gezeigt = anwendbar + ([] if args.nur_anwendbar else weitere)
        aus += [f"## {t('h_details')}", ""] + details(gezeigt)
    aus.append(t("fuss"))

    text = "\n".join(aus) + "\n"
    print(text)
    if args.datei:
        args.datei.write_text(text, encoding="utf-8")
        print(t("geschrieben").format(args.datei), file=sys.stderr)


if __name__ == "__main__":
    main()
