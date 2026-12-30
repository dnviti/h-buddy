#!/usr/bin/env python3
"""Unisce i sorgenti in un solo file compresso e ne scrive le intestazioni HTTP.

Uso: costruisci.py            crea generati/pagina.html.gz e generati/pagina.h
     costruisci.py --verifica  fallisce se i file generati non corrispondono ai sorgenti
Solo libreria standard: lo può chiamare anche la compilazione del firmware.
"""
import base64
import gzip
import hashlib
import re
import sys
from pathlib import Path

RADICE = Path(__file__).resolve().parent.parent
SORGENTI, GENERATI = RADICE / "sorgenti", RADICE / "generati"
LIMITE = 60_000


def stringi_css(testo: str) -> str:
    testo = re.sub(r"/\*(?!TONDO).*?\*/", "", testo, flags=re.S)
    testo = re.sub(r"\s*\n\s*", "", testo)
    return testo.replace(";}", "}")


def stringi_js(testo: str) -> str:
    righe = (r.strip() for r in testo.splitlines())
    return "\n".join(r for r in righe if r and not r.startswith("//"))


def impronta(testo: str) -> str:
    return "'sha256-" + base64.b64encode(hashlib.sha256(testo.encode()).digest()).decode() + "'"


def costruisci() -> tuple[bytes, str, dict]:
    css = "".join(stringi_css(f.read_text("utf-8")) for f in sorted(SORGENTI.glob("*.css")))
    for peso in ("500", "700"):
        dati = base64.b64encode((SORGENTI / f"tondo-{peso}.woff2").read_bytes()).decode()
        css = css.replace(f"/*TONDO{peso}*/", "data:font/woff2;base64," + dati)
    js = "'use strict';{\n" + "\n".join(stringi_js(f.read_text("utf-8")) for f in sorted(SORGENTI.glob("*.js"))) + "\n}"
    if "</script" in js or "</style" in css:
        raise SystemExit("I sorgenti non possono contenere la chiusura di script o style.")
    guscio = "".join(r.strip() for r in (SORGENTI / "index.html").read_text("utf-8").splitlines())
    pagina = guscio.replace("/*STILE*/", css).replace("/*PROGRAMMA*/", js).encode()
    # mtime=0 e niente nome: stessi sorgenti, stesso file. Byte 9 fisso: cambia tra versioni di Python.
    compressa = bytearray(gzip.compress(pagina, 9, mtime=0))
    compressa[9] = 255
    csp = "; ".join([
        "default-src 'none'", "script-src " + impronta(js), "style-src " + impronta(css), "font-src data:", "img-src data:",
        "connect-src 'self'", "base-uri 'none'", "form-action 'none'", "frame-ancestors 'none'"])
    etag = '"' + hashlib.sha256(compressa).hexdigest()[:16] + '"'
    intestazione = f"""// Creato da interfaccia/strumenti/costruisci.py: non modificare a mano.
#pragma once
#define PAGINA_TIPO "text/html; charset=utf-8"
#define PAGINA_COMPRESSIONE "gzip"
#define PAGINA_ETAG "\\"{etag[1:-1]}\\""
#define PAGINA_CSP "{csp}"
"""
    return bytes(compressa), intestazione, {"csp": csp, "etag": etag, "intera": len(pagina), "compressa": len(compressa)}


def main() -> None:
    compressa, intestazione, info = costruisci()
    if info["compressa"] > LIMITE:
        raise SystemExit(f"Troppo grande: {info['compressa']} byte, il limite è {LIMITE}.")
    uscite = {GENERATI / "pagina.html.gz": compressa, GENERATI / "pagina.h": intestazione.encode()}
    if "--verifica" in sys.argv:
        vecchi = [f.name for f, d in uscite.items() if not f.exists() or f.read_bytes() != d]
        if vecchi:
            raise SystemExit("Da rigenerare: " + ", ".join(vecchi))
    else:
        GENERATI.mkdir(exist_ok=True)
        for f, d in uscite.items():
            if not f.exists() or f.read_bytes() != d:
                f.write_bytes(d)
    print(f"Pagina: {info['intera']} byte, compressa {info['compressa']} byte")


if __name__ == "__main__":
    main()
