"""Gibt für ein Land alle erfassten Regelungen mit Links zu den Quellen aus (Markdown).

Aufruf:
    python list_country.py Deutschland
    python list_country.py CHE
    python list_country.py "Vereinigtes Königreich" --datei liste-uk.md
    python list_country.py Japan --nur-anwendbar
"""
import argparse
import difflib
import json
import re
import sys
import unicodedata
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from render import SKILL_DIR  # noqa: E402

STATUS = {"in_kraft": "In Kraft", "verabschiedet": "Verabschiedet", "entwurf": "In Vorbereitung",
          "freiwillig": "Freiwillig"}
VERB = {"pflicht": "Pflicht", "teilweise_pflicht": "Teilweise Pflicht", "freiwillig": "Freiwillig"}
ANW = {"ja": "Anwendbar", "teilweise": "Teilweise anwendbar", "zu_pruefen": "Zu prüfen",
       "nein": "Nicht anwendbar"}
RANG = {"in_kraft": 0, "verabschiedet": 1, "freiwillig": 2, "entwurf": 3}

# Gängige Kurz- und Fremdbezeichnungen -> ISO-3166-alpha-3
ALIASE = {
    "uk": "GBR", "gb": "GBR", "grossbritannien": "GBR", "england": "GBR", "united kingdom": "GBR",
    "usa": "USA", "us": "USA", "vereinigte staaten": "USA", "amerika": "USA", "united states": "USA",
    "schweiz": "CHE", "switzerland": "CHE", "suisse": "CHE",
    "turkei": "TUR", "turkiye": "TUR", "turkey": "TUR",
    "germany": "DEU", "france": "FRA", "italy": "ITA", "spain": "ESP", "netherlands": "NLD",
    "holland": "NLD", "austria": "AUT", "norway": "NOR", "iceland": "ISL", "japan": "JPN",
    "australia": "AUS", "singapore": "SGP", "sweden": "SWE", "poland": "POL", "belgium": "BEL",
}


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
        if e in (norm(iso3), norm(l["iso_n3"]), norm(l["name"])):
            return iso3
    if e in ALIASE and ALIASE[e] in idx:
        return ALIASE[e]
    treffer = [iso3 for iso3, l in idx.items() if norm(l["name"]).startswith(e) and len(e) >= 3]
    return treffer[0] if len(treffer) == 1 else None


def naechster_stichtag(r, heute):
    kuenftig = sorted(s for s in r["stichtage"] if s["datum"] >= heute)
    return kuenftig[0] if kuenftig else None


def de_datum(iso):
    j, m, t = iso.split("-")
    return f"{t}.{m}.{j}"


def zelle(text):
    return str(text).replace("|", "\\|").replace("\n", " ")


def weitere_links(r):
    links = re.findall(r"https://[^\s)\"']+", r.get("hinweis", "") or "")
    return [u.rstrip(".,;") for u in links if u.rstrip(".,;") != r["quelle"]]


def tabelle(regs, heute):
    zeilen = ["| Regelung | Jurisdiktion | Status | Verbindlichkeit | Industriemaschinen | Nächster Stichtag | Geprüft | Quelle |",
              "|---|---|---|---|---|---|---|---|"]
    for r in regs:
        n = naechster_stichtag(r, heute)
        stichtag = f"{de_datum(n['datum'])} ({zelle(n['ereignis'])})" if n else "–"
        geprueft = de_datum(r["geprueft_am"]) if r["geprueft_am"] else "offen"
        quellen = [f"[Primärquelle]({r['quelle']})"] + [f"[weitere {i}]({u})" for i, u in enumerate(weitere_links(r), 1)]
        zeilen.append(f"| **{zelle(r['name'])}** | {zelle(r['jurisdiktion'])} | {STATUS[r['status']]} | "
                      f"{VERB[r['verbindlichkeit']]} | {ANW[r['anwendbarkeit_industriemaschinen']]} | "
                      f"{stichtag} | {geprueft} | {' · '.join(quellen)} |")
    return zeilen


def details(regs):
    zeilen = []
    for r in regs:
        zeilen.append(f"### {r['name']}")
        if r.get("verfahrensstand"):
            zeilen.append(f"- **Verfahrensstand:** {r['verfahrensstand']}")
        zeilen.append(f"- **Geltungsbereich:** {r['geltungsbereich']}")
        zeilen.append(f"- **Industriemaschinen:** {ANW[r['anwendbarkeit_industriemaschinen']]}. {r['begruendung_anwendbarkeit']}")
        if r.get("kernpflichten"):
            zeilen.append("- **Kernpflichten:** " + "; ".join(r["kernpflichten"]))
        if r["stichtage"]:
            zeilen.append("- **Stichtage:** " + "; ".join(f"{de_datum(s['datum'])} {s['ereignis']}" for s in r["stichtage"]))
        zeilen.append(f"- **Quelle:** {r['quelle']}")
        for u in weitere_links(r):
            zeilen.append(f"- **Weitere Quelle:** {u}")
        if r.get("hinweis"):
            zeilen.append(f"- **Hinweis:** {r['hinweis']}")
        zeilen.append("")
    return zeilen


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("land", help="Ländername (deutsch), ISO-3-Code (DEU) oder numerischer Code (276)")
    ap.add_argument("--data", default=SKILL_DIR / "data" / "regulations.json", type=Path)
    ap.add_argument("--nur-anwendbar", action="store_true",
                    help="nur Regelungen, die auf Industriemaschinen anwendbar sind (ja/teilweise)")
    ap.add_argument("--ohne-details", action="store_true", help="nur die Tabelle ausgeben")
    ap.add_argument("--datei", type=Path, help="Ausgabe zusätzlich in diese Markdown-Datei schreiben")
    args = ap.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")  # Windows-Konsole: Sonderzeichen wie „ “ und ★

    daten = json.loads(args.data.read_text(encoding="utf-8-sig"))
    idx = laenderindex(daten["regelungen"])
    iso3 = finde_land(args.land, idx)
    if not iso3:
        namen = sorted(l["name"] for l in idx.values())
        vorschlaege = difflib.get_close_matches(args.land, namen, n=3, cutoff=0.5)
        print(f"Für „{args.land}“ ist im Datensatz keine Regelung erfasst.")
        if vorschlaege:
            print("Meinten Sie: " + ", ".join(vorschlaege) + "?")
        print("Erfasste Länder: " + ", ".join(namen))
        sys.exit(2)

    heute = date.today().isoformat()
    regs = [r for r in daten["regelungen"] if any(l["iso3"] == iso3 for l in r["laender"])]
    regs.sort(key=lambda r: (RANG[r["status"]], r["name"]))
    anwendbar = [r for r in regs if r["anwendbarkeit_industriemaschinen"] in ("ja", "teilweise")]
    weitere = [r for r in regs if r not in anwendbar]

    land = idx[iso3]["name"]
    aus = [f"# Regelungen: {land} ({iso3})", "",
           f"Datenstand {de_datum(daten['stand'])} · {len(anwendbar)} auf Industriemaschinen anwendbar"
           + ("" if args.nur_anwendbar else f", {len(weitere)} weitere erfasst"), ""]
    if anwendbar:
        aus += ["## Auf Industriemaschinen anwendbar", ""] + tabelle(anwendbar, heute) + [""]
    else:
        aus += ["Keine erfasste Regelung ist auf Industriemaschinen anwendbar.", ""]
    if weitere and not args.nur_anwendbar:
        aus += ["## Weitere erfasste Regelungen (nicht oder noch nicht nachweislich anwendbar)", ""] \
               + tabelle(weitere, heute) + [""]
    if not args.ohne_details:
        gezeigt = anwendbar + ([] if args.nur_anwendbar else weitere)
        aus += ["## Details", ""] + details(gezeigt)
    aus.append("Informationsübersicht ohne Anspruch auf Vollständigkeit; keine Rechtsberatung. "
               "Einträge mit „offen“ sind noch nicht vollständig gegen die Primärquelle geprüft.")

    text = "\n".join(aus) + "\n"
    print(text)
    if args.datei:
        args.datei.write_text(text, encoding="utf-8")
        print(f"Geschrieben: {args.datei}", file=sys.stderr)


if __name__ == "__main__":
    main()
