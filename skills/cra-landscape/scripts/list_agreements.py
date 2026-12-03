"""Listet Länder, in denen die Erfüllung von EU-Maschinenverordnung und/oder CRA über Abkommen
oder Anerkennungsregelungen Marktzugang verschafft (Markdown).
Lists countries where compliance with the EU Machinery Regulation and/or CRA gives market access
via agreements or recognition arrangements.

Aufruf / Usage:
    python list_agreements.py                  # beide Rechtsakte
    python list_agreements.py --nur mvo        # nur Maschinenverordnung
    python list_agreements.py --nur cra --sprache en --datei abkommen-cra.md
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from render import SKILL_DIR  # noqa: E402
from list_country import systemsprache  # noqa: E402

RANG = {"ja": 0, "teilweise": 1, "offen": 2, "nein": 3}
ART_RANG = ["gleiches_recht", "zollunion", "gegenseitige_anerkennung", "einseitige_anerkennung",
            "assoziierung", "nationale_regelung", "konformitaetsbewertung"]

TEXTE = {
    "de": {
        "titel": "Anerkennung über Abkommen: Maschinenverordnung und CRA",
        "titel_mvo": "Anerkennung über Abkommen: Maschinenverordnung (EU) 2023/1230",
        "titel_cra": "Anerkennung über Abkommen: Cyber Resilience Act (EU) 2024/2847",
        "einleitung": "Länder außerhalb der EU, in denen die Erfüllung der EU-Vorgaben über ein Abkommen oder "
                      "eine Anerkennungsregelung den Marktzugang ermöglicht oder erleichtert. In den "
                      "EU-Mitgliedstaaten gelten beide Verordnungen unmittelbar.",
        "datenstand": "Datenstand",
        "h_abgedeckt": "Abgedeckt (ganz oder teilweise)",
        "h_rest": "Offen oder nicht abgedeckt",
        "keine": "Keine Einträge.",
        "kopf": ["Land", "Abkommen", "Art", "Maschinenverordnung", "CRA", "Geprüft", "Quelle"],
        "h_details": "Details",
        "h_arten": "Arten der Anerkennung",
        "stufe": {"ja": "Ja", "teilweise": "Teilweise", "offen": "Offen", "nein": "Nein"},
        "art": {
            "gleiches_recht": "Gleiches Recht",
            "zollunion": "Zollunion",
            "gegenseitige_anerkennung": "Gegenseitige Anerkennung",
            "einseitige_anerkennung": "Einseitige Anerkennung",
            "assoziierung": "Assoziierung",
            "konformitaetsbewertung": "Nur Konformitätsbewertung",
            "nationale_regelung": "Nationale Regelung",
        },
        "art_erkl": {
            "gleiches_recht": "Die EU-Verordnung gilt dort ebenfalls (z. B. EWR-Übernahme, Windsor-Rahmen); "
                              "EU-Konformität genügt.",
            "zollunion": "Angleichung der technischen Vorschriften im Rahmen einer Zollunion; "
                         "CE-gekennzeichnete Produkte werden akzeptiert, soweit das Recht übernommen ist.",
            "gegenseitige_anerkennung": "Abkommen über die gegenseitige Anerkennung bei gleichwertigem Recht; "
                                        "EU-Konformitätsbewertung und Kennzeichnung werden anerkannt.",
            "einseitige_anerkennung": "Das Land akzeptiert die EU-Konformität einseitig; jederzeit änderbar.",
            "assoziierung": "Assoziierungs- bzw. Binnenmarktabkommen mit Pflicht zur Rechtsangleichung.",
            "konformitaetsbewertung": "Nur Prüfstellen werden gegenseitig anerkannt: EU-Stellen dürfen nach den "
                                      "Vorschriften des Partnerlands prüfen. EU-Konformität allein genügt nicht.",
            "nationale_regelung": "Kein Abkommen; nationales Recht ohne allgemeine Anerkennung der EU-Konformität. "
                                  "EU-Unterlagen können Grundlage für das nationale Verfahren sein.",
        },
        "art_label": "Art", "mvo": "Maschinenverordnung", "cra": "CRA", "stichtage": "Stichtage",
        "quelle": "Quelle", "hinweis": "Hinweis", "laender": "Länder", "offen": "offen",
        "primaer": "Primärquelle",
        "fuss": "Informationsübersicht ohne Anspruch auf Vollständigkeit; keine Rechtsberatung. Ob ein konkretes "
                "Produkt im Zielland ohne weitere Prüfung in Verkehr gebracht werden darf, ist im Einzelfall "
                "mit der Rechtsabteilung bzw. Product Security / Compliance zu klären.",
        "leer": "Im Datensatz sind noch keine Abkommen erfasst. Mit `/cra-map abkommen aktualisieren` "
                "recherchieren lassen.",
        "geschrieben": "Geschrieben: {}",
        "legal_marke": "Legal klären",
        "h_legal": "Durch Legal zu klären",
        "legal_einl": "Fälle, in denen die Rechtslage eine Auslegung erfordert, widersprüchlich ist oder eine "
                      "Übergangslücke besteht. Die Stufe in den Tabellen bleibt die fachliche Einschätzung; vor "
                      "einer Entscheidung die Frage durch die Rechtsabteilung klären lassen.",
        "legal_kopf": ["Land", "Abkommen", "Rechtsakt", "Stufe", "Frage an Legal"],
        "legal_label": "Legal klären",
    },
    "en": {
        "titel": "Recognition via agreements: Machinery Regulation and CRA",
        "titel_mvo": "Recognition via agreements: Machinery Regulation (EU) 2023/1230",
        "titel_cra": "Recognition via agreements: Cyber Resilience Act (EU) 2024/2847",
        "einleitung": "Countries outside the EU where meeting the EU requirements gives or facilitates market "
                      "access through an agreement or recognition arrangement. Both regulations apply directly "
                      "in the EU Member States.",
        "datenstand": "Data as of",
        "h_abgedeckt": "Covered (fully or partly)",
        "h_rest": "Open or not covered",
        "keine": "No entries.",
        "kopf": ["Country", "Agreement", "Type", "Machinery Regulation", "CRA", "Verified", "Source"],
        "h_details": "Details",
        "h_arten": "Types of recognition",
        "stufe": {"ja": "Yes", "teilweise": "Partly", "offen": "Open", "nein": "No"},
        "art": {
            "gleiches_recht": "Same law",
            "zollunion": "Customs union",
            "gegenseitige_anerkennung": "Mutual recognition",
            "einseitige_anerkennung": "Unilateral recognition",
            "assoziierung": "Association",
            "konformitaetsbewertung": "Conformity assessment only",
            "nationale_regelung": "National rules",
        },
        "art_erkl": {
            "gleiches_recht": "The EU regulation applies there as well (e.g. EEA incorporation, Windsor "
                              "Framework); EU compliance suffices.",
            "zollunion": "Alignment of technical legislation within a customs union; CE-marked products are "
                         "accepted to the extent the law has been transposed.",
            "gegenseitige_anerkennung": "Mutual recognition agreement based on equivalent legislation; EU "
                                        "conformity assessment and marking are recognised.",
            "einseitige_anerkennung": "The country accepts EU conformity unilaterally; may be changed at any time.",
            "assoziierung": "Association or internal-market agreement with an obligation to align legislation.",
            "konformitaetsbewertung": "Only conformity assessment bodies are mutually recognised: EU bodies may "
                                      "certify against the partner's rules. EU compliance alone is not enough.",
            "nationale_regelung": "No agreement; national law without general recognition of EU conformity. EU "
                                  "documentation may serve as the basis for the national procedure.",
        },
        "art_label": "Type", "mvo": "Machinery Regulation", "cra": "CRA", "stichtage": "Deadlines",
        "quelle": "Source", "hinweis": "Note", "laender": "Countries", "offen": "open",
        "primaer": "Primary source",
        "fuss": "Informational overview without claim to completeness; not legal advice. Whether a specific "
                "product may be placed on the market in the target country without further checks must be "
                "clarified case by case with the legal department or Product Security / Compliance.",
        "leer": "No agreements are recorded in the dataset yet. Run `/cra-map abkommen aktualisieren` to research them.",
        "geschrieben": "Written: {}",
        "legal_marke": "legal review",
        "h_legal": "To be clarified by Legal",
        "legal_einl": "Cases where the legal position needs interpretation, is contradictory or has a transition "
                      "gap. The level in the tables remains the technical assessment; have the question clarified "
                      "by the legal department before deciding.",
        "legal_kopf": ["Country", "Agreement", "Act", "Level", "Question for Legal"],
        "legal_label": "Legal review",
    },
}

SPRACHE = "de"


def t(k):
    return TEXTE[SPRACHE][k]


def tx(a, feld):
    if SPRACHE == "en":
        wert = (a.get("en") or {}).get(feld)
        if wert:
            return wert
    return a.get(feld)


def begruendung(a, k):
    if SPRACHE == "en":
        wert = ((a.get("en") or {}).get("abdeckung") or {}).get(k)
        if wert:
            return wert
    return a["abdeckung"][k]["begruendung"]


def legal_frage(a, k):
    """Frage an die Rechtsabteilung oder None."""
    frage = a["abdeckung"][k].get("legal_frage")
    if frage and SPRACHE == "en":
        frage = ((a.get("en") or {}).get("legal_frage") or {}).get(k) or frage
    return frage


def stufe_text(a, k):
    text = t("stufe")[a["abdeckung"][k]["stufe"]]
    return f"{text} ⚖ {t('legal_marke')}" if a["abdeckung"][k].get("legal_frage") else text


def ereignis(a, i):
    if SPRACHE == "en":
        en = (a.get("en") or {}).get("stichtage") or []
        if i < len(en) and en[i]:
            return en[i]
    return a["stichtage"][i]["ereignis"]


def landname(l):
    return (l.get("name_en") or l["name"]) if SPRACHE == "en" else l["name"]


def fmt_datum(iso):
    j, m, d = iso.split("-")
    return f"{d}.{m}.{j}" if SPRACHE == "de" else iso


def zelle(text):
    return str(text).replace("|", "\\|").replace("\n", " ")


def bester_rang(a, nur):
    keys = [nur] if nur else ["mvo", "cra"]
    return min(RANG[a["abdeckung"][k]["stufe"]] for k in keys)


def zeilen_tabelle(paare):
    kopf = t("kopf")
    z = ["| " + " | ".join(kopf) + " |", "|" + "---|" * len(kopf)]
    for land, a in paare:
        geprueft = fmt_datum(a["geprueft_am"]) if a.get("geprueft_am") else t("offen")
        z.append(f"| **{zelle(landname(land))}** | {zelle(tx(a, 'kurzname'))} | {t('art')[a['art']]} | "
                 f"{stufe_text(a, 'mvo')} | {stufe_text(a, 'cra')} | "
                 f"{geprueft} | [{t('primaer')}]({a['quelle']}) |")
    return z


def main():
    global SPRACHE
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=SKILL_DIR / "data" / "regulations.json", type=Path)
    ap.add_argument("--nur", "--only", dest="nur", choices=["mvo", "cra", "machinery", "maschinen"],
                    help="nur Maschinenverordnung (mvo, machinery) oder CRA (cra) / only one act")
    ap.add_argument("--ohne-details", "--no-details", dest="ohne_details", action="store_true",
                    help="nur die Tabellen ausgeben / tables only")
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
    abkommen = daten.get("anerkennungen") or []
    titel = t("titel_" + args.nur) if args.nur else t("titel")
    aus = [f"# {titel}", "", f"{t('datenstand')} {fmt_datum(daten['stand'])}", "", t("einleitung"), ""]
    if not abkommen:
        aus += [t("leer"), ""]
    else:
        def sortkey(p):
            land, a = p
            return (bester_rang(a, args.nur), ART_RANG.index(a["art"]), landname(land))
        paare = sorted(((l, a) for a in abkommen for l in a["laender"]), key=sortkey)
        abgedeckt = [p for p in paare if bester_rang(p[1], args.nur) <= RANG["teilweise"]]
        rest = [p for p in paare if p not in abgedeckt]
        aus += [f"## {t('h_abgedeckt')}", ""] + (zeilen_tabelle(abgedeckt) if abgedeckt else [t("keine")]) + [""]
        if rest:
            aus += [f"## {t('h_rest')}", ""] + zeilen_tabelle(rest) + [""]
        keys = [args.nur] if args.nur else ["mvo", "cra"]
        legal = [(a, k) for a in sorted(abkommen, key=lambda a: (bester_rang(a, args.nur),
                                                                   ART_RANG.index(a["art"])))
                 for k in keys if legal_frage(a, k)]
        if legal:
            kopf = t("legal_kopf")
            aus += [f"## {t('h_legal')}", "", t("legal_einl"), "",
                    "| " + " | ".join(kopf) + " |", "|" + "---|" * len(kopf)]
            for a, k in legal:
                laender = ", ".join(landname(l) for l in a["laender"])
                aus.append(f"| **{zelle(laender)}** | {zelle(tx(a, 'kurzname'))} | {t(k)} | "
                           f"{t('stufe')[a['abdeckung'][k]['stufe']]} | {zelle(legal_frage(a, k))} |")
            aus.append("")
        if not args.ohne_details:
            aus += [f"## {t('h_details')}", ""]
            for a in sorted(abkommen, key=lambda a: (bester_rang(a, args.nur), ART_RANG.index(a["art"]))):
                aus.append(f"### {tx(a, 'abkommen')}")
                aus.append(f"- **{t('laender')}:** " + ", ".join(landname(l) for l in a["laender"]))
                aus.append(f"- **{t('art_label')}:** {t('art')[a['art']]}")
                for k in ([args.nur] if args.nur else ["mvo", "cra"]):
                    aus.append(f"- **{t(k)}:** {t('stufe')[a['abdeckung'][k]['stufe']]}. {begruendung(a, k)}")
                    if legal_frage(a, k):
                        aus.append(f"  - **⚖ {t('legal_label')}:** {legal_frage(a, k)}")
                if a["stichtage"]:
                    aus.append(f"- **{t('stichtage')}:** " + "; ".join(
                        f"{fmt_datum(s['datum'])} {ereignis(a, i)}" for i, s in enumerate(a["stichtage"])))
                aus.append(f"- **{t('quelle')}:** {a['quelle']}")
                if a.get("hinweis"):
                    aus.append(f"- **{t('hinweis')}:** {tx(a, 'hinweis')}")
                aus.append("")
        arten = [k for k in ART_RANG if any(a["art"] == k for a in abkommen)]
        aus += [f"## {t('h_arten')}", ""] + [f"- **{t('art')[k]}:** {t('art_erkl')[k]}" for k in arten] + [""]
    aus.append(t("fuss"))

    text = "\n".join(aus) + "\n"
    print(text)
    if args.datei:
        args.datei.write_text(text, encoding="utf-8")
        print(t("geschrieben").format(args.datei), file=sys.stderr)


if __name__ == "__main__":
    main()
