#!/usr/bin/env python3
"""Joins the sources into a single compressed file and writes its HTTP headers.

Usage: build.py           creates generated/page.html.gz and generated/page.h
       build.py --check   fails if the generated files do not match the sources
Standard library only: the firmware build can call it too.
"""
import base64
import gzip
import hashlib
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCES, GENERATED = ROOT / "src", ROOT / "generated"
LIMIT = 60_000


def squeeze_css(text: str) -> str:
    text = re.sub(r"/\*(?!ROUNDED).*?\*/", "", text, flags=re.S)
    text = re.sub(r"\s*\n\s*", "", text)
    return text.replace(";}", "}")


def squeeze_js(text: str) -> str:
    lines = (r.strip() for r in text.splitlines())
    return "\n".join(r for r in lines if r and not r.startswith("//"))


def fingerprint(text: str) -> str:
    return "'sha256-" + base64.b64encode(hashlib.sha256(text.encode()).digest()).decode() + "'"


def build() -> tuple[bytes, str, dict]:
    css = "".join(squeeze_css(f.read_text("utf-8")) for f in sorted(SOURCES.glob("*.css")))
    for weight in ("500", "700"):
        data = base64.b64encode((SOURCES / f"rounded-{weight}.woff2").read_bytes()).decode()
        css = css.replace(f"/*ROUNDED{weight}*/", "data:font/woff2;base64," + data)
    js = "'use strict';{\n" + "\n".join(squeeze_js(f.read_text("utf-8")) for f in sorted(SOURCES.glob("*.js"))) + "\n}"
    if "</script" in js or "</style" in css:
        raise SystemExit("The sources cannot contain a closing script or style tag.")
    shell = "".join(r.strip() for r in (SOURCES / "index.html").read_text("utf-8").splitlines())
    page = shell.replace("/*STYLE*/", css).replace("/*SCRIPT*/", js).encode()
    # mtime=0 and no name: same sources, same file. Byte 9 is fixed: it changes between Python versions.
    packed = bytearray(gzip.compress(page, 9, mtime=0))
    packed[9] = 255
    csp = "; ".join([
        "default-src 'none'", "script-src " + fingerprint(js), "style-src " + fingerprint(css), "font-src data:", "img-src data:",
        "connect-src 'self'", "base-uri 'none'", "form-action 'none'", "frame-ancestors 'none'"])
    etag = '"' + hashlib.sha256(packed).hexdigest()[:16] + '"'
    header = f"""// Created by ui/tools/build.py: do not edit by hand.
#pragma once
#define PAGE_TYPE "text/html; charset=utf-8"
#define PAGE_ENCODING "gzip"
#define PAGE_ETAG "\\"{etag[1:-1]}\\""
#define PAGE_CSP "{csp}"
"""
    return bytes(packed), header, {"csp": csp, "etag": etag, "full": len(page), "packed": len(packed)}


def main() -> None:
    packed, header, info = build()
    if info["packed"] > LIMIT:
        raise SystemExit(f"Too large: {info['packed']} bytes, the limit is {LIMIT}.")
    outputs = {GENERATED / "page.html.gz": packed, GENERATED / "page.h": header.encode()}
    if "--check" in sys.argv:
        stale = [f.name for f, d in outputs.items() if not f.exists() or f.read_bytes() != d]
        if stale:
            raise SystemExit("Needs regenerating: " + ", ".join(stale))
    else:
        GENERATED.mkdir(exist_ok=True)
        for f, d in outputs.items():
            if not f.exists() or f.read_bytes() != d:
                f.write_bytes(d)
    print(f"Page: {info['full']} bytes, compressed {info['packed']} bytes")


if __name__ == "__main__":
    main()
