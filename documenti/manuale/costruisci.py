#!/usr/bin/env python3
"""contenuto.py -> DOCX (con WordCraft per il sommario) -> PDF dallo stesso DOCX.

Uso: python3 costruisci.py          rifa' Manuale-H-Buddy.docx e .pdf, poi: python3 controlla.py
Testi in contenuto.py, prezzi in prezzi.json, tutto il resto letto da scatola/, pcb/ e firmware/. Serve wordcraft-cli.
"""
import html
import json
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

from PIL import Image

QUI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(QUI))
sys.dont_write_bytecode = True
import contenuto  # noqa: E402
import fonti as F  # noqa: E402
import immagini as IMM  # noqa: E402

DOCX, PDF = QUI.parent / "Manuale-H-Buddy.docx", QUI.parent / "Manuale-H-Buddy.pdf"
TITOLO, SOTTO, DATA = "H-Buddy", "Manuale di costruzione", "30 dicembre 2026"
AUTORE = "Daniele Viti"
REVISIONE = 7        # +1 a ogni consegna
NOVITA = "la voce richiede un'integrazione di Home Assistant non ancora pubblicata; l'indirizzo di Home Assistant si scrive nella pagina; licenze del progetto; nuovi disegni delle schede e nuove schermate; altri rischi di sicurezza da sapere; costo del primo H-Buddy e di ognuno facendone cinque"
FONT, MONO = "IBM Plex Sans", "Source Code Pro"
ACC, INK, GREY, LIGHT, RIGA = "1F5F6B", "1C2733", "55636D", "EDF3F4", "C5CFD4"
TONI = {"info": (ACC, "EDF3F4"), "attento": ("B86E00", "FDF3E1"), "pericolo": ("B3261E", "FBEBE9")}
NS = ('xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
      'xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
      'xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture"')
tw = lambda mm: round(mm / 25.4 * 1440)
emu = lambda mm: round(mm * 36000)
esc = lambda s: html.escape(s, quote=True)
FOGLIO = {"vert": (210, 297, 18, 18, 20), "orizz": (297, 210, 13, 12, 9)}      # larghezza, altezza, margini alto, basso, lati
UTILE = 170


# ---------------------------------------------------------------- numeri di capitoli, figure e tabelle
NUM, ROMPI = {}, set()


def numera():
    h, f, t = [0, 0], 0, 0
    for tipo, a, k in contenuto.C:
        if tipo == "h":
            liv, id_, testo = a
            if liv == 1:
                h = [h[0] + 1, 0]
                NUM["cap", id_] = (f"{h[0]}", f"capitolo {h[0]}")
            elif liv == 2:
                h[1] += 1
                NUM["cap", id_] = (f"{h[0]}.{h[1]}", f"§\u00a0{h[0]}.{h[1]}")
            else:
                NUM["cap", id_] = ("", f"«{testo}»")
        elif tipo in ("fig", "tab"):
            f, t = (f + 1, t) if tipo == "fig" else (f, t + 1)
            assert (tipo, a[0]) not in NUM, a[0]
            NUM[tipo, a[0]] = (f if tipo == "fig" else t, f"figura {f}" if tipo == "fig" else f"tabella {t}")


class Doc:
    def __init__(self):
        self.x, self.rel, self.media, self.id = [], {}, {}, 0
        self.liste, self.orient = [], "vert"

    def nuovo(self):
        self.id += 1
        return self.id

    def link(self, url):
        return self.rel.setdefault(("link", url), f"rIdL{len(self.rel) + 1}")

    def img(self, file):
        self.media.setdefault(file, f"image{len(self.media) + 1}{pathlib.Path(file).suffix}")
        return self.rel.setdefault(("img", self.media[file]), f"rIdL{len(self.rel) + 1}")

    # ---- testo
    def run(self, t, b=False, mono=False, stile="", extra=""):
        pr = (f'<w:rStyle w:val="{stile}"/>' if stile else "") + (f'<w:rFonts w:ascii="{MONO}" w:hAnsi="{MONO}" w:cs="{MONO}"/>' if mono or t in "☐" else "") + ("<w:b/>" if b else "") + extra
        return f'<w:r>{f"<w:rPr>{pr}</w:rPr>" if pr else ""}<w:t xml:space="preserve">{esc(t)}</w:t></w:r>'

    def testo(self, s, b=False, extra=""):
        s = re.sub(r"\{(\w+)\}", lambda m: str(F.NUMERI[m[1]]), s)
        s = re.sub(r"(?<=\d) (?=(?:mm|cm|m|V|A|W|Ω|kΩ|µF|g|h|min|€|°C|AWG|dB)\b|€|Ω|kΩ|°C)", "\u00a0", s)
        out = []
        for p in re.split(r"(\*\*.+?\*\*|`[^`]+`|\[[^\]]+\]\(\S+?\)(?=[^)]|$)|\{\w+:\w+\})", s):
            if not p:
                continue
            if p.startswith("**"):
                out.append(self.testo(p[2:-2], True, extra))
            elif p.startswith("`"):
                out.append(self.run(p[1:-1], b, True, extra=extra))
            elif m := re.fullmatch(r"\[([^\]]+)\]\((\S+)\)", p):
                out.append(f'<w:hyperlink r:id="{self.link(m[2])}" w:history="1">{self.run(m[1], b, stile="Hyperlink")}</w:hyperlink>')
            elif m := re.fullmatch(r"\{(\w+):(\w+)\}", p):
                t = NUM[m[1], m[2]][1]
                out.append(f'<w:hyperlink w:anchor="{m[1]}_{m[2]}" w:history="1">{self.run(t, b, stile="Rimando")}</w:hyperlink>')
            else:
                out.append(self.run(p, b, extra=extra))
        return "".join(out)

    def par(self, contenuto_, stile="", ppr=""):
        pr = (f'<w:pStyle w:val="{stile}"/>' if stile else "") + ppr
        return f"<w:p>{f'<w:pPr>{pr}</w:pPr>' if pr else ''}{contenuto_}</w:p>"

    def segna(self, nome, dentro):
        i = self.nuovo()
        return f'<w:bookmarkStart w:id="{i}" w:name="{nome}"/>{dentro}<w:bookmarkEnd w:id="{i}"/>'

    def campo(self, istr, valore, rpr=""):
        r = lambda x: f"<w:r>{rpr}{x}</w:r>"
        return (r('<w:fldChar w:fldCharType="begin"/>') + r(f'<w:instrText xml:space="preserve"> {istr} </w:instrText>') + r('<w:fldChar w:fldCharType="separate"/>')
                + r(f"<w:t>{valore}</w:t>") + r('<w:fldChar w:fldCharType="end"/>'))

    def didascalia(self, tipo, id_, testo, prima, rompi=False):
        nome = {"fig": "Figura", "tab": "Tabella"}[tipo]
        c = self.segna(f"{tipo}_{id_}", self.run(nome + " ", True) + self.campo(f"SEQ {nome} \\* ARABIC", NUM[tipo, id_][0], "<w:rPr><w:b/></w:rPr>")) + self.run(". ", True) + self.testo(testo)
        return self.par(c, "Caption", ("<w:pageBreakBefore/>" if rompi else "") + '<w:keepNext/><w:spacing w:before="160" w:after="70"/>' if prima else "")

    def figura(self, file, mm, alt):
        file = IMM.apri(file)
        with Image.open(file) as i:
            w, h = i.size
        hh = mm * h / w
        n = self.nuovo()
        return (f'<w:r><w:drawing><wp:inline distT="0" distB="0" distL="0" distR="0"><wp:extent cx="{emu(mm)}" cy="{emu(hh)}"/><wp:docPr id="{n}" name="Immagine {n}" descr="{esc(alt)}"/>'
                f'<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture"><pic:pic><pic:nvPicPr><pic:cNvPr id="{n}" name="{file.name}" descr="{esc(alt)}"/><pic:cNvPicPr/></pic:nvPicPr>'
                f'<pic:blipFill><a:blip r:embed="{self.img(file)}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill><pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{emu(mm)}" cy="{emu(hh)}"/></a:xfrm>'
                f'<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr></pic:pic></a:graphicData></a:graphic></wp:inline></w:drawing></w:r>')

    # ---- blocchi
    def tabella(self, testa, righe, largh, destra=(), centro=(), ultima=False):
        assert sum(largh) <= UTILE + 1, sum(largh)
        k = UTILE / sum(largh)
        L = [tw(x * k) for x in largh]
        bordi = "".join(f'<w:{s} w:val="single" w:sz="4" w:space="0" w:color="{RIGA}"/>' for s in ("top", "left", "bottom", "right", "insideH", "insideV"))
        o = [f'<w:tbl><w:tblPr><w:tblW w:w="{sum(L)}" w:type="dxa"/><w:tblBorders>{bordi}</w:tblBorders><w:tblLayout w:type="fixed"/><w:tblCellMar><w:top w:w="35" w:type="dxa"/><w:left w:w="85" w:type="dxa"/>'
             f'<w:bottom w:w="35" w:type="dxa"/><w:right w:w="85" w:type="dxa"/></w:tblCellMar><w:tblLook w:val="0420" w:firstRow="1" w:lastRow="0" w:firstColumn="0" w:lastColumn="0" w:noHBand="0" w:noVBand="1"/></w:tblPr>'
             "<w:tblGrid>" + "".join(f'<w:gridCol w:w="{x}"/>' for x in L) + "</w:tblGrid>"]

        def riga(celle, tipo, tieni):
            c = []
            for i, t in enumerate(celle):
                t, stato = t if isinstance(t, tuple) else (t, "")
                fill = stato or {"testa": ACC, "somma": LIGHT}.get(tipo) or ("F7F9FA" if tipo % 2 else "")
                jc = '<w:jc w:val="right"/>' if i in destra else '<w:jc w:val="center"/>' if i in centro or t in ("☐",) else ""
                x = self.testo(t, True, '<w:color w:val="FFFFFF"/>') if tipo == "testa" else self.testo(t, tipo == "somma")
                c.append(f'<w:tc><w:tcPr><w:tcW w:w="{L[i]}" w:type="dxa"/>' + (f'<w:shd w:val="clear" w:color="auto" w:fill="{fill}"/>' if fill else "") + '<w:vAlign w:val="center"/></w:tcPr>'
                         + self.par(x, "Cella", ("<w:keepNext/>" if tieni else "") + jc) + "</w:tc>")
            return f'<w:tr><w:trPr><w:cantSplit/>{"<w:tblHeader/>" if tipo == "testa" else ""}</w:trPr>{"".join(c)}</w:tr>'
        n = len(righe)
        o.append(riga(testa, "testa", True))
        for i, r in enumerate(righe):
            assert len(r) == len(testa), r
            o.append(riga(r, "somma" if ultima and i == n - 1 else i, i < n - 1 and (n <= 14 or i < 2 or i > n - 4)))
        return "".join(o) + "</w:tbl>" + self.par("", "Dopo")

    def nota(self, titolo, testo, tono):
        col, fondo = TONI[tono]
        L = tw(UTILE)
        return (f'<w:tbl><w:tblPr><w:tblW w:w="{L}" w:type="dxa"/><w:tblBorders><w:left w:val="single" w:sz="36" w:space="0" w:color="{col}"/></w:tblBorders><w:tblLayout w:type="fixed"/>'
                f'<w:tblCellMar><w:top w:w="90" w:type="dxa"/><w:left w:w="170" w:type="dxa"/><w:bottom w:w="90" w:type="dxa"/><w:right w:w="170" w:type="dxa"/></w:tblCellMar></w:tblPr><w:tblGrid><w:gridCol w:w="{L}"/></w:tblGrid>'
                f'<w:tr><w:trPr><w:cantSplit/></w:trPr><w:tc><w:tcPr><w:tcW w:w="{L}" w:type="dxa"/><w:shd w:val="clear" w:color="auto" w:fill="{fondo}"/></w:tcPr>'
                + self.par(self.run(titolo, True, extra=f'<w:color w:val="{col}"/>'), "Nota", "<w:keepNext/>") + self.par(self.testo(testo), "Nota") + "</w:tc></w:tr></w:tbl>" + self.par("", "Dopo"))

    def lista(self, tipo, voci, continua=False):
        if tipo == "ol" and not continua:
            self.liste.append(10 + len(self.liste))
        num = {"ul": 1, "ck": 2}.get(tipo) or self.liste[-1]
        n = len(voci)
        return "".join(self.par(self.testo(v), "Elenco", (f'<w:keepNext/>' if i == 0 or i == n - 2 else "") + f'<w:keepLines/><w:numPr><w:ilvl w:val="0"/><w:numId w:val="{num}"/></w:numPr>') for i, v in enumerate(voci))

    def sezione(self, orient, prima=False):
        w, h, su, giu, lato = FOGLIO[orient]
        l = lambda mm: tw(mm)
        return (f'<w:sectPr>{"".join(f"""<w:{t}Reference w:type="default" r:id="{r}"/>""" for t, r in (("header", "rIdH"), ("footer", "rIdF")))}<w:type w:val="nextPage"/>'
                f'<w:pgSz w:w="{l(w)}" w:h="{l(h)}"{" w:orient=" + chr(34) + "landscape" + chr(34) if orient == "orizz" else ""}/>'
                f'<w:pgMar w:top="{l(su)}" w:right="{l(lato)}" w:bottom="{l(giu)}" w:left="{l(lato)}" w:header="{l(8)}" w:footer="{l(7)}" w:gutter="0"/>{"<w:titlePg/>" if prima else ""}</w:sectPr>')


def rompe(i):
    """Interruzione di pagina calcolata da impagina() per il blocco i."""
    return i in ROMPI


def impagina(pdf):
    """Primo titolo o titolo di tabella rimasto solo a fondo pagina: WordCraft non lo tiene unito alla tabella che segue."""
    pagine = subprocess.run(["pdftotext", "-layout", str(pdf), "-"], capture_output=True, text=True, check=True).stdout.split("\f")
    for n, p in enumerate(pagine):
        r = [" ".join(x.split()) for x in p.splitlines() if x.strip() and not re.match(r"\s*Pagina \d+ di", x)]
        if n < 3 or not r:
            continue
        for i, (tipo, a, _) in enumerate(contenuto.C):
            if tipo == "tab" and re.match(rf"Tabella {NUM['tab', a[0]][0]}\. ", r[-1]):
                while contenuto.C[i - 1][0] == "h" or contenuto.C[i - 1][0] == "p" and contenuto.C[i - 2][0] == "h":
                    i -= 1
                return i
            if tipo == "h" and r[-1] == " ".join(f"{NUM['cap', a[1]][0]} {a[2]}".split()):
                return i
    return None


def corpo(d):
    x = [d.par(d.run(SOTTO), "Subtitle"), d.par(d.run(TITOLO), "Title"),
         d.par(d.figura("chiuso", UTILE, "H-Buddy finito: un sasso tondo rivestito di stoffa grigia, con il disco bianco dei comandi in alto"), "Figura"),
         d.par(d.testo("L'altoparlante di casa per parlare con l'assistente e ascoltare musica. Con chip ESP32-S31 e quattro microfoni: che cosa comprare, come ordinare le schede, stampare, montare e provare."), "Apertura"),
         d.nota(f"Revisione {REVISIONE} · {DATA}", f"Novità: {NOVITA}. **Se hai una copia stampata con un numero più basso, o senza numero, è superata:** il numero è in cima a ogni pagina.", "info"),
         d.nota("Stato: progetto", "Scatola, schede e programma sono controllati solo al computer: niente è stato ancora comprato, stampato, montato o provato. **Forze e temperature sono stime.**", "attento"),
         d.par(d.run("Indice"), "TitoloIndice", "<w:pageBreakBefore/>"), d.par(d.run("@@TOC@@"))]
    prima, sez_prima, salta = True, True, False
    for i, (tipo, a, k) in enumerate(contenuto.C):
        if tipo == "sezione":
            x.append(d.par("", "Fine", d.sezione(d.orient, sez_prima)))
            d.orient, sez_prima, salta = a[0], False, True
            continue
        if tipo == "salto":
            x.append(d.par("", "Fine", "<w:pageBreakBefore/>"))
            continue
        if tipo == "h":
            liv, id_, t = a
            n = NUM["cap", id_][0]
            rompi = (liv == 1 or k.get("nuova") or rompe(i)) and not salta
            x.append(d.par(d.segna("cap_" + id_, d.run((n + ("  " if liv == 1 else " ") if n else "") + t)), f"Heading{liv}", "<w:pageBreakBefore/>" if rompi else ""))
        elif tipo == "p":
            x.append(d.par(d.testo(a[0]), "", ("<w:pageBreakBefore/>" if rompe(i) else "") + "<w:keepNext/>" if a[0].endswith(":") or contenuto.C[min(i + 1, len(contenuto.C) - 1)][0] in ("lista", "tab", "codice", "fig") else "<w:pageBreakBefore/>" if rompe(i) else ""))
        elif tipo == "lista":
            x.append(d.lista(*a, **k))
        elif tipo == "nota":
            x.append(d.nota(*a))
        elif tipo == "codice":
            x += [d.par(d.run(r, mono=True), "Codice", "<w:keepNext/>" if j < len(a[0]) - 1 else "") for j, r in enumerate(a[0])] + [d.par("", "Dopo")]
        elif tipo == "tab":
            id_, cap, testa, righe, largh = a
            x += [d.didascalia("tab", id_, cap, True, rompe(i)), d.tabella(testa, righe, largh, **k)]
        elif tipo == "fig":
            id_, file, cap, mm, alt = a
            if isinstance(file, list):
                g = d.run("  ").join(d.figura(f, (mm - 3) / len(file), alt) for f in file)
            else:
                g = d.figura(file, mm, alt)
            x += [d.par(g, "Figura"), d.didascalia("fig", id_, cap, False)]
        salta = False
    return "".join(x) + d.sezione(d.orient, sez_prima)


def stili():
    def s(id_, nome, base="Normal", ppr="", rpr="", tipo="paragraph", seg="", extra=""):
        return (f'<w:style w:type="{tipo}" w:styleId="{id_}"><w:name w:val="{nome}"/>' + (f'<w:basedOn w:val="{base}"/>' if base else "") + (f'<w:next w:val="{seg}"/>' if seg else "")
                + extra + "<w:qFormat/>" + (f"<w:pPr>{ppr}</w:pPr>" if ppr else "") + (f"<w:rPr>{rpr}</w:rPr>" if rpr else "") + "</w:style>")
    sz = lambda p: f'<w:sz w:val="{round(p * 2)}"/><w:szCs w:val="{round(p * 2)}"/>'
    sp = lambda a, b_, l=None: f'<w:spacing w:before="{a * 20:.0f}" w:after="{b_ * 20:.0f}"' + (f' w:line="{l}" w:lineRule="auto"' if l else "") + "/>"
    col = lambda c: f'<w:color w:val="{c}"/>'
    toc = lambda n, ind, r, prima: s(f"TOC{n}", f"toc {n}", ppr=f'<w:tabs><w:tab w:val="right" w:leader="dot" w:pos="{tw(UTILE)}"/></w:tabs>{sp(prima, 0, 216)}<w:ind w:left="{ind}"/>', rpr=r)
    return (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:styles {NS}><w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="{FONT}" w:hAnsi="{FONT}" w:cs="{FONT}" w:eastAsia="{FONT}"/>{col(INK)}{sz(10.5)}'
            f'<w:lang w:val="it-IT" w:eastAsia="it-IT" w:bidi="ar-SA"/></w:rPr></w:rPrDefault><w:pPrDefault/></w:docDefaults>'
            f'<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/><w:qFormat/><w:pPr>{sp(0, 6, 276)}</w:pPr></w:style>'
            '<w:style w:type="character" w:default="1" w:styleId="DefaultParagraphFont"><w:name w:val="Default Paragraph Font"/></w:style>'
            + s("Title", "Title", ppr=sp(0, 14, 216), rpr="<w:b/>" + col(INK) + sz(34)) + s("Subtitle", "Subtitle", ppr=sp(26, 2), rpr=col(ACC) + sz(15))
            + s("Apertura", "Apertura", ppr=sp(12, 16, 288), rpr=col(GREY) + sz(13))
            + s("Heading1", "heading 1", ppr="<w:keepNext/><w:keepLines/>" + sp(0, 10, 240) + '<w:outlineLvl w:val="0"/>', rpr="<w:b/>" + col(ACC) + sz(22), seg="Normal")
            + s("Heading2", "heading 2", ppr="<w:keepNext/><w:keepLines/>" + sp(15, 5, 240) + '<w:outlineLvl w:val="1"/>', rpr="<w:b/>" + col(INK) + sz(14.5), seg="Normal")
            + s("Heading3", "heading 3", ppr="<w:keepNext/><w:keepLines/>" + sp(11, 4, 240) + '<w:outlineLvl w:val="2"/>', rpr="<w:b/>" + col(ACC) + sz(11.5), seg="Normal")
            + s("TitoloIndice", "Titolo indice", ppr="<w:keepNext/>" + sp(0, 4), rpr="<w:b/>" + col(ACC) + sz(22))
            + toc(1, 0, "<w:b/>" + sz(10), 3) + toc(2, 300, sz(9), 0)
            + s("Caption", "caption", ppr="<w:keepLines/>" + sp(3, 9, 240), rpr=col(GREY) + sz(9.5)) + s("Figura", "Figura", ppr="<w:keepNext/>" + sp(6, 2, 240) + '<w:jc w:val="left"/>')
            + s("Cella", "Cella", ppr=sp(0, 0, 247), rpr=sz(9.5)) + s("Nota", "Nota", ppr="<w:keepLines/>" + sp(0, 2, 264), rpr=sz(10))
            + s("Dopo", "Dopo tabella", ppr=sp(0, 0, 120), rpr=sz(5)) + s("Fine", "Fine sezione", ppr=sp(0, 0, 20), rpr=sz(1))
            + s("Elenco", "Elenco", ppr=sp(0, 4, 269)) + s("Codice", "Codice", ppr=f'<w:shd w:val="clear" w:color="auto" w:fill="F1F4F5"/>{sp(0, 0, 264)}', rpr=f'<w:rFonts w:ascii="{MONO}" w:hAnsi="{MONO}" w:cs="{MONO}"/>' + sz(9))
            + s("Header", "header", ppr=sp(0, 0, 240), rpr=col(GREY) + sz(8.5)) + s("Footer", "footer", ppr=sp(0, 0, 240) + '<w:jc w:val="center"/>', rpr=col(GREY) + sz(8.5))
            + s("Hyperlink", "Hyperlink", "DefaultParagraphFont", rpr=col("0B5CAD") + '<w:u w:val="single"/>', tipo="character") + s("Rimando", "Rimando", "DefaultParagraphFont", rpr=col(ACC), tipo="character") + "</w:styles>")


def numerazioni(d):
    def astratto(i, fmt, testo, rpr=""):
        return (f'<w:abstractNum w:abstractNumId="{i}"><w:multiLevelType w:val="singleLevel"/><w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="{fmt}"/><w:lvlText w:val="{testo}"/><w:lvlJc w:val="left"/>'
                f'<w:pPr><w:ind w:left="{tw(8)}" w:hanging="{tw(8)}"/></w:pPr><w:rPr>{rpr}</w:rPr></w:lvl></w:abstractNum>')
    a = astratto(1, "bullet", "•", f'<w:color w:val="{ACC}"/>') + astratto(2, "bullet", "☐", f'<w:rFonts w:ascii="{MONO}" w:hAnsi="{MONO}" w:cs="{MONO}"/><w:sz w:val="24"/>')
    a += "".join(astratto(n, "decimal", "%1.", f'<w:b/><w:color w:val="{ACC}"/>') for n in d.liste)
    return f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:numbering {NS}>{a}' + "".join(f'<w:num w:numId="{n}"><w:abstractNumId w:val="{n}"/></w:num>' for n in [1, 2, *d.liste]) + "</w:numbering>"


def scrivi(dove):
    d = Doc()
    c = corpo(d)
    R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    rel = "".join(f'<Relationship Id="{i}" Type="{R}/{"hyperlink" if t == "link" else "image"}" Target="{esc(v) if t == "link" else "media/" + v}"{" TargetMode=" + chr(34) + "External" + chr(34) if t == "link" else ""}/>' for (t, v), i in d.rel.items())
    rel += "".join(f'<Relationship Id="{i}" Type="{R}/{t}" Target="{f}.xml"/>' for i, t, f in (("rIdS", "styles", "styles"), ("rIdN", "numbering", "numbering"), ("rIdE", "settings", "settings"), ("rIdH", "header", "header1"), ("rIdF", "footer", "footer1")))
    X = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    ct = "application/vnd.openxmlformats-officedocument.wordprocessingml."
    pezzi = {
        "[Content_Types].xml": X + '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/>'
        '<Default Extension="png" ContentType="image/png"/><Default Extension="jpg" ContentType="image/jpeg"/>' + f'<Override PartName="/word/document.xml" ContentType="{ct}document.main+xml"/>'
        + "".join(f'<Override PartName="/word/{f}.xml" ContentType="{ct}{t}+xml"/>' for f, t in (("styles", "styles"), ("numbering", "numbering"), ("settings", "settings"), ("header1", "header"), ("footer1", "footer")))
        + '<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/></Types>',
        "_rels/.rels": X + f'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="{R}/officeDocument" Target="word/document.xml"/>'
        '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/></Relationships>',
        "docProps/core.xml": X + '<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/">'
        f"<dc:title>{esc(TITOLO)}. {SOTTO}</dc:title><dc:creator>{AUTORE}</dc:creator><dc:language>it-IT</dc:language></cp:coreProperties>",
        "word/_rels/document.xml.rels": X + f'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">{rel}</Relationships>',
        "word/document.xml": X + f"<w:document {NS}><w:body>{c}</w:body></w:document>", "word/styles.xml": stili(), "word/numbering.xml": numerazioni(d),
        "word/settings.xml": X + f'<w:settings {NS}><w:compat><w:compatSetting w:name="compatibilityMode" w:uri="http://schemas.microsoft.com/office/word" w:val="15"/></w:compat></w:settings>',
        "word/header1.xml": X + f'<w:hdr {NS}>{d.par(d.run(f"{TITOLO} · {SOTTO} · Revisione {REVISIONE} · {DATA}"), "Header")}</w:hdr>',
        "word/footer1.xml": X + f'<w:ftr {NS}>{d.par(d.run("Pagina ") + d.campo("PAGE", 1) + d.run(" di ") + d.campo("NUMPAGES", 1), "Footer")}</w:ftr>'}
    with zipfile.ZipFile(dove, "w", zipfile.ZIP_DEFLATED) as z:
        for n, t in pezzi.items():
            z.writestr(n, t)
        for f, n in d.media.items():
            z.write(f, "word/media/" + n, zipfile.ZIP_STORED)
    return d


def main():
    numera()
    for giro in range(25):
        i = costruisci()
        if i is None:
            break
        assert i not in ROMPI, ("titolo che non si sposta", contenuto.C[i])
        ROMPI.add(i)
        print("interruzione prima di", contenuto.C[i][1][:3])
    print(DOCX, PDF, sep="\n")


def pulisci(p):
    """Toglie il titolo vuoto che WordCraft mette sopra l'indice e i nomi degli strumenti dai metadati."""
    with zipfile.ZipFile(p) as z:
        parti = {i.filename: z.read(i) for i in z.infolist()}
    x = parti["word/document.xml"].decode()
    x, n = re.subn(r'<w:p><w:pPr><w:pStyle w:val="TOCHeading"/></w:pPr></w:p>', "", x)
    assert n == 1, "titolo dell'indice"
    parti["word/document.xml"] = x.encode()
    parti["docProps/core.xml"] = re.sub(rb"<cp:lastModifiedBy>.*?</cp:lastModifiedBy>", b"", parti["docProps/core.xml"])
    with zipfile.ZipFile(p, "w", zipfile.ZIP_DEFLATED) as z:
        for k, v in parti.items():
            z.writestr(k, v)


def costruisci():
    with tempfile.TemporaryDirectory(prefix="manuale_") as t:
        t = pathlib.Path(t)
        scrivi(t / "a.docx")
        cmd = [("edit.find", dict(text="@@TOC@@")), ("text.insert", dict(text="")), ("references.toc", dict(levels=2, title="")), ("references.updateFields", dict(all=True))]
        (t / "s.json").write_text(json.dumps({"file": "a.docx", "commands": [{"command": c, "params": p} for c, p in cmd], "save": ["b.docx"]}))
        r = subprocess.run(["wordcraft-cli", "run", "--script", "s.json", "--print"], cwd=t, capture_output=True, text=True)
        if r.returncode:
            raise SystemExit("WordCraft: " + (r.stderr or r.stdout)[-2000:])
        pulisci(t / "b.docx")
        subprocess.run(["wordcraft-cli", "validate", "b.docx"], cwd=t, check=True, stdout=subprocess.DEVNULL)
        subprocess.run(["wordcraft-cli", "convert", "b.docx", "b.pdf"], cwd=t, check=True, stdout=subprocess.DEVNULL)
        shutil.copyfile(t / "b.docx", DOCX)
        shutil.copyfile(t / "b.pdf", PDF)
        return impagina(PDF)


if __name__ == "__main__":
    main()
