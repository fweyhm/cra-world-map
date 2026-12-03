"""Exportiert das Dashboard (Karte, Kennzahlen, Tabellen) als PDF, A4 quer.
Exports the dashboard (map, key figures, tables) as PDF, A4 landscape.

Nutzt Edge oder Chrome ohne Fenster (headless). Keine Python-Pakete nötig.
Uses Edge or Chrome in headless mode. No Python packages required.

Aufruf / Usage:
    python export_pdf.py                                  # Ansicht Regelungen, Systemsprache
    python export_pdf.py --ansicht mvo --sprache de       # Anerkennung Maschinenverordnung
    python export_pdf.py --view cra --lang en --file cra-recognition.pdf

Browser: Umgebungsvariable CRA_MAP_BROWSER, sonst Edge/Chrome/Chromium an üblichen Orten.
Internetzugang nötig (D3 und topojson-client werden von cdnjs/jsDelivr geladen).
"""
import argparse
import functools
import http.server
import os
import shutil
import subprocess
import sys
import tempfile
import threading
from pathlib import Path
from urllib.parse import urlencode

sys.path.insert(0, str(Path(__file__).resolve().parent))
from render import PLUGIN_DIR, SKILL_DIR  # noqa: E402
from list_country import systemsprache  # noqa: E402

ANSICHTEN = {"regelungen": "regelungen", "regulations": "regelungen",
             "mvo": "mvo", "machinery": "mvo", "maschinen": "mvo", "cra": "cra"}

TEXTE = {
    "de": {
        "kein_browser": "FEHLER: Kein Edge/Chrome/Chromium gefunden. Pfad über die Umgebungsvariable "
                        "CRA_MAP_BROWSER angeben.",
        "render": "FEHLER: Rendern fehlgeschlagen.",
        "browser": "FEHLER: Der Browser hat kein PDF erzeugt (Exit-Code {}).",
        "ok": "OK: PDF erzeugt ({} KB, Ansicht {}, Sprache {}) -> {}",
    },
    "en": {
        "kein_browser": "ERROR: No Edge/Chrome/Chromium found. Set its path in the environment variable "
                        "CRA_MAP_BROWSER.",
        "render": "ERROR: Rendering failed.",
        "browser": "ERROR: The browser did not produce a PDF (exit code {}).",
        "ok": "OK: PDF created ({} KB, view {}, language {}) -> {}",
    },
}


def finde_browser():
    kandidaten = [os.environ.get("CRA_MAP_BROWSER", "")]
    pf = [os.environ.get(v, "") for v in ("ProgramFiles(x86)", "ProgramFiles", "LOCALAPPDATA")]
    for basis in filter(None, pf):
        kandidaten += [os.path.join(basis, "Microsoft", "Edge", "Application", "msedge.exe"),
                       os.path.join(basis, "Google", "Chrome", "Application", "chrome.exe")]
    kandidaten += ["/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
                   "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"]
    kandidaten += [shutil.which(n) or "" for n in ("msedge", "microsoft-edge", "google-chrome", "chrome",
                                                   "chromium", "chromium-browser")]
    return next((k for k in kandidaten if k and os.path.isfile(k)), None)


class LeiserHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=SKILL_DIR / "data" / "regulations.json", type=Path)
    ap.add_argument("--ansicht", "--view", dest="ansicht", default="regelungen", choices=sorted(ANSICHTEN),
                    help="Kartenansicht / map view: regelungen|regulations, mvo|machinery, cra")
    ap.add_argument("--sprache", "--lang", dest="sprache", choices=["auto", "de", "en"], default="auto")
    ap.add_argument("--datei", "--file", "--out", dest="datei", type=Path,
                    help="Zieldatei / output file (Standard: dist/cra-karte-<ansicht>-<sprache>.pdf)")
    ap.add_argument("--anwendbarkeit", "--applicability", dest="anwendbarkeit", default="ja,teilweise")
    args = ap.parse_args()
    sprache = systemsprache() if args.sprache == "auto" else args.sprache
    ansicht = ANSICHTEN[args.ansicht]
    T = TEXTE[sprache]
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")

    browser = finde_browser()
    if not browser:
        sys.exit(T["kein_browser"])
    ziel = (args.datei or PLUGIN_DIR / "dist" / f"cra-karte-{ansicht}-{sprache}.pdf").resolve()
    ziel.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="cra-pdf-") as tmp:
        tmp = Path(tmp)
        seite = tmp / "web" / "cra-dashboard.html"
        r = subprocess.run([sys.executable, str(Path(__file__).with_name("render.py")), "--data", str(args.data),
                            "--out", str(seite), "--anwendbarkeit", args.anwendbarkeit, "--lang", sprache],
                           capture_output=True, text=True, encoding="utf-8")
        if r.returncode != 0:
            sys.stderr.write(r.stderr)
            sys.exit(T["render"])

        # Kartendaten werden per fetch geladen, daher über einen lokalen Webserver ausliefern
        handler = functools.partial(LeiserHandler, directory=str(seite.parent))
        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            query = urlencode({"lang": sprache, "ansicht": ansicht, "druck": "1"})
            url = f"http://127.0.0.1:{server.server_address[1]}/cra-dashboard.html?{query}"
            if ziel.exists():
                ziel.unlink()
            b = subprocess.run([browser, "--headless=new", "--disable-gpu", "--no-first-run",
                                "--no-default-browser-check", "--disable-extensions",
                                f"--user-data-dir={tmp / 'profil'}", "--no-pdf-header-footer",
                                "--run-all-compositor-stages-before-draw", "--virtual-time-budget=15000",
                                f"--print-to-pdf={ziel}", url],
                               capture_output=True, text=True, timeout=120)
        finally:
            server.shutdown()
            server.server_close()

    if not ziel.exists() or ziel.stat().st_size == 0:
        sys.exit(T["browser"].format(b.returncode))
    print(T["ok"].format(round(ziel.stat().st_size / 1024), ansicht, sprache, ziel))


if __name__ == "__main__":
    main()
