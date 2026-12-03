"""Newsfeed: Meldungen zu Maschinenverordnung und CRA der letzten N Tage (Standard 30) als Markdown.
News feed: items on the Machinery Regulation and the CRA from the last N days (default 30) as Markdown.

Aufruf / Usage:
    python list_news.py                          # 30 Tage bis meldungen_stand, beide Rechtsakte
    python list_news.py --nur cra --sprache en   # nur CRA, Englisch
    python list_news.py --tage 90 --datei news.md
"""
import argparse
import json
import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from render import SKILL_DIR  # noqa: E402
from list_country import systemsprache  # noqa: E402

TEXTE = {
    "de": {
        "titel": "Neuigkeiten zu Maschinenverordnung und CRA",
        "titel_mvo": "Neuigkeiten zur Maschinenverordnung (EU) 2023/1230",
        "titel_cra": "Neuigkeiten zum Cyber Resilience Act (EU) 2024/2847",
        "zeitraum": "Zeitraum {} bis {} ({} Tage)",
        "leer": "Keine Meldungen in diesem Zeitraum.",
        "kein_stand": "Der Newsfeed wurde noch nicht recherchiert. Mit `/cra-map news aktualisieren` starten.",
        "mvo": "Maschinenverordnung", "cra": "CRA",
        "sekundaer": "Sekundärquelle", "quelle": "Quelle", "herausgeber": "Herausgeber",
        "anzahl": "{} Meldungen",
        "fuss": "Informationsübersicht ohne Anspruch auf Vollständigkeit; keine Rechtsberatung. Meldungen aus "
                "Sekundärquellen sind gekennzeichnet.",
        "geschrieben": "Geschrieben: {}",
    },
    "en": {
        "titel": "News on the Machinery Regulation and the CRA",
        "titel_mvo": "News on the Machinery Regulation (EU) 2023/1230",
        "titel_cra": "News on the Cyber Resilience Act (EU) 2024/2847",
        "zeitraum": "Period {} to {} ({} days)",
        "leer": "No news in this period.",
        "kein_stand": "The news feed has not been researched yet. Start with `/cra-map news refresh`.",
        "mvo": "Machinery Regulation", "cra": "CRA",
        "sekundaer": "secondary source", "quelle": "Source", "herausgeber": "Publisher",
        "anzahl": "{} items",
        "fuss": "Informational overview without claim to completeness; not legal advice. Items from secondary "
                "sources are marked.",
        "geschrieben": "Written: {}",
    },
}
SPRACHE = "de"


def t(k):
    return TEXTE[SPRACHE][k]


def tx(m, feld):
    if SPRACHE == "en":
        wert = (m.get("en") or {}).get(feld)
        if wert:
            return wert
    return m[feld]


def fmt_datum(iso):
    j, mo, d = iso.split("-")
    return f"{d}.{mo}.{j}" if SPRACHE == "de" else iso


def main():
    global SPRACHE
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=SKILL_DIR / "data" / "regulations.json", type=Path)
    ap.add_argument("--nur", "--only", dest="nur", choices=["mvo", "cra", "machinery", "maschinen"],
                    help="nur Maschinenverordnung (mvo, machinery) oder CRA (cra) / only one act")
    ap.add_argument("--tage", "--days", dest="tage", type=int, default=30,
                    help="Zeitraum in Tagen bis meldungen_stand / period in days (Standard/default 30)")
    ap.add_argument("--datei", "--file", dest="datei", type=Path,
                    help="Ausgabe zusätzlich in diese Markdown-Datei schreiben / also write to this Markdown file")
    ap.add_argument("--sprache", "--lang", dest="sprache", choices=["auto", "de", "en"], default="auto")
    args = ap.parse_args()
    if args.nur in ("machinery", "maschinen"):
        args.nur = "mvo"
    SPRACHE = systemsprache() if args.sprache == "auto" else args.sprache
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    daten = json.loads(args.data.read_text(encoding="utf-8-sig"))
    titel = t("titel_" + args.nur) if args.nur else t("titel")
    aus = [f"# {titel}", ""]
    stand = daten.get("meldungen_stand")
    if not stand:
        aus += [t("kein_stand"), ""]
    else:
        bis = date.fromisoformat(stand)
        von = (bis - timedelta(days=args.tage)).isoformat()
        liste = [m for m in daten.get("meldungen", [])
                 if von <= m["datum"] <= stand and (not args.nur or args.nur in m["rechtsakt"])]
        liste.sort(key=lambda m: (m["datum"], m["id"]), reverse=True)
        aus += [t("zeitraum").format(fmt_datum(von), fmt_datum(stand), args.tage) + " · "
                + t("anzahl").format(len(liste)), ""]
        if not liste:
            aus += [t("leer"), ""]
        for m in liste:
            akte = ", ".join(t(k) for k in m["rechtsakt"])
            sek = f" · *{t('sekundaer')}*" if m["quellentyp"] == "sekundaer" else ""
            aus += [f"### {fmt_datum(m['datum'])} · {tx(m, 'titel')}",
                    f"{akte} · {m['herausgeber']}{sek}", "",
                    tx(m, "zusammenfassung"), "",
                    f"[{t('quelle')}]({m['quelle']})", ""]
    aus.append(t("fuss"))

    text = "\n".join(aus) + "\n"
    print(text)
    if args.datei:
        args.datei.write_text(text, encoding="utf-8")
        print(t("geschrieben").format(args.datei), file=sys.stderr)


if __name__ == "__main__":
    main()
