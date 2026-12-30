#!/usr/bin/env python3
"""content.py -> DOCX (with WordCraft for the table of contents) -> PDF from the same DOCX.

Usage: python3 build.py          rebuilds H-Buddy-Manual.docx and .pdf, then: python3 check.py
Text in content.py, prices in prices.json, everything else read from case/, pcb/ and firmware/. Needs wordcraft-cli.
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

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
import content  # noqa: E402
import sources as F  # noqa: E402
import images as IMG  # noqa: E402

DOCX, PDF = HERE.parent / "H-Buddy-Manual.docx", HERE.parent / "H-Buddy-Manual.pdf"
TITLE, SUBTITLE, DATE = "H-Buddy", "Build manual", "30 December 2026"
AUTHOR = "Daniele Viti"
REVISION = 8        # +1 at every delivery
NEWS = "everything is now in English, with protocol 2 and firmware 0.5.0, which are not compatible with the earlier names; files and folders renamed; board texts main v1.2 and control v1.1, same copper"
FONT, MONO = "IBM Plex Sans", "Source Code Pro"
ACC, INK, GREY, LIGHT, RULE = "1F5F6B", "1C2733", "55636D", "EDF3F4", "C5CFD4"
TONES = {"info": (ACC, "EDF3F4"), "warning": ("B86E00", "FDF3E1"), "danger": ("B3261E", "FBEBE9")}
NS = ('xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
      'xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
      'xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture"')
tw = lambda mm: round(mm / 25.4 * 1440)
emu = lambda mm: round(mm * 36000)
esc = lambda s: html.escape(s, quote=True)
PAGE = {"portrait": (210, 297, 18, 18, 20), "landscape": (297, 210, 13, 12, 9)}      # width, height, top, bottom and side margins
USABLE = 170


# ---------------------------------------------------------------- numbers of chapters, figures and tables
NUM, BREAKS = {}, set()


def number():
    h, f, t = [0, 0], 0, 0
    for kind, a, k in content.C:
        if kind == "h":
            level, id_, text = a
            if level == 1:
                h = [h[0] + 1, 0]
                NUM["sec", id_] = (f"{h[0]}", f"chapter {h[0]}")
            elif level == 2:
                h[1] += 1
                NUM["sec", id_] = (f"{h[0]}.{h[1]}", f"§\u00a0{h[0]}.{h[1]}")
            else:
                NUM["sec", id_] = ("", f"\"{text}\"")
        elif kind in ("fig", "tab"):
            f, t = (f + 1, t) if kind == "fig" else (f, t + 1)
            assert (kind, a[0]) not in NUM, a[0]
            NUM[kind, a[0]] = (f if kind == "fig" else t, f"figure {f}" if kind == "fig" else f"table {t}")


class Doc:
    def __init__(self):
        self.x, self.rel, self.media, self.id = [], {}, {}, 0
        self.lists, self.orient = [], "portrait"

    def new_id(self):
        self.id += 1
        return self.id

    def link(self, url):
        return self.rel.setdefault(("link", url), f"rIdL{len(self.rel) + 1}")

    def img(self, file):
        self.media.setdefault(file, f"image{len(self.media) + 1}{pathlib.Path(file).suffix}")
        return self.rel.setdefault(("img", self.media[file]), f"rIdL{len(self.rel) + 1}")

    # ---- text
    def run(self, t, b=False, mono=False, style="", extra=""):
        pr = (f'<w:rStyle w:val="{style}"/>' if style else "") + (f'<w:rFonts w:ascii="{MONO}" w:hAnsi="{MONO}" w:cs="{MONO}"/>' if mono or t in "☐" else "") + ("<w:b/>" if b else "") + extra
        return f'<w:r>{f"<w:rPr>{pr}</w:rPr>" if pr else ""}<w:t xml:space="preserve">{esc(t)}</w:t></w:r>'

    def text(self, s, b=False, extra=""):
        s = re.sub(r"\{(\w+)\}", lambda m: str(F.NUMBERS[m[1]]), s)
        s = re.sub(r"(?<=\d) (?=(?:mm|cm|m|V|A|W|Ω|kΩ|µF|g|h|min|°C|AWG|dB)\b|Ω|kΩ|°C)", "\u00a0", s)
        out = []
        for p in re.split(r"(\*\*.+?\*\*|`[^`]+`|\[[^\]]+\]\(\S+?\)(?=[^)]|$)|\{\w+:\w+\})", s):
            if not p:
                continue
            if p.startswith("**"):
                out.append(self.text(p[2:-2], True, extra))
            elif p.startswith("`"):
                out.append(self.run(p[1:-1], b, True, extra=extra))
            elif m := re.fullmatch(r"\[([^\]]+)\]\((\S+)\)", p):
                out.append(f'<w:hyperlink r:id="{self.link(m[2])}" w:history="1">{self.run(m[1], b, style="Hyperlink")}</w:hyperlink>')
            elif m := re.fullmatch(r"\{(\w+):(\w+)\}", p):
                t = NUM[m[1], m[2]][1]
                out.append(f'<w:hyperlink w:anchor="{m[1]}_{m[2]}" w:history="1">{self.run(t, b, style="CrossRef")}</w:hyperlink>')
            else:
                out.append(self.run(p, b, extra=extra))
        return "".join(out)

    def par(self, inner, style="", ppr=""):
        pr = (f'<w:pStyle w:val="{style}"/>' if style else "") + ppr
        return f"<w:p>{f'<w:pPr>{pr}</w:pPr>' if pr else ''}{inner}</w:p>"

    def mark(self, name, inside):
        i = self.new_id()
        return f'<w:bookmarkStart w:id="{i}" w:name="{name}"/>{inside}<w:bookmarkEnd w:id="{i}"/>'

    def field(self, instr, value, rpr=""):
        r = lambda x: f"<w:r>{rpr}{x}</w:r>"
        return (r('<w:fldChar w:fldCharType="begin"/>') + r(f'<w:instrText xml:space="preserve"> {instr} </w:instrText>') + r('<w:fldChar w:fldCharType="separate"/>')
                + r(f"<w:t>{value}</w:t>") + r('<w:fldChar w:fldCharType="end"/>'))

    def caption(self, kind, id_, text, first, page_break=False):
        name = {"fig": "Figure", "tab": "Table"}[kind]
        c = self.mark(f"{kind}_{id_}", self.run(name + " ", True) + self.field(f"SEQ {name} \\* ARABIC", NUM[kind, id_][0], "<w:rPr><w:b/></w:rPr>")) + self.run(". ", True) + self.text(text)
        return self.par(c, "Caption", ("<w:pageBreakBefore/>" if page_break else "") + '<w:keepNext/><w:spacing w:before="160" w:after="70"/>' if first else "")

    def figure(self, file, mm, alt):
        file = IMG.open_image(file)
        with Image.open(file) as i:
            w, h = i.size
        hh = mm * h / w
        n = self.new_id()
        return (f'<w:r><w:drawing><wp:inline distT="0" distB="0" distL="0" distR="0"><wp:extent cx="{emu(mm)}" cy="{emu(hh)}"/><wp:docPr id="{n}" name="Picture {n}" descr="{esc(alt)}"/>'
                f'<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture"><pic:pic><pic:nvPicPr><pic:cNvPr id="{n}" name="{file.name}" descr="{esc(alt)}"/><pic:cNvPicPr/></pic:nvPicPr>'
                f'<pic:blipFill><a:blip r:embed="{self.img(file)}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill><pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{emu(mm)}" cy="{emu(hh)}"/></a:xfrm>'
                f'<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr></pic:pic></a:graphicData></a:graphic></wp:inline></w:drawing></w:r>')

    # ---- blocks
    def table(self, head, rows, widths, right=(), center=(), total_row=False):
        assert sum(widths) <= USABLE + 1, sum(widths)
        k = USABLE / sum(widths)
        L = [tw(x * k) for x in widths]
        borders = "".join(f'<w:{s} w:val="single" w:sz="4" w:space="0" w:color="{RULE}"/>' for s in ("top", "left", "bottom", "right", "insideH", "insideV"))
        o = [f'<w:tbl><w:tblPr><w:tblW w:w="{sum(L)}" w:type="dxa"/><w:tblBorders>{borders}</w:tblBorders><w:tblLayout w:type="fixed"/><w:tblCellMar><w:top w:w="35" w:type="dxa"/><w:left w:w="85" w:type="dxa"/>'
             f'<w:bottom w:w="35" w:type="dxa"/><w:right w:w="85" w:type="dxa"/></w:tblCellMar><w:tblLook w:val="0420" w:firstRow="1" w:lastRow="0" w:firstColumn="0" w:lastColumn="0" w:noHBand="0" w:noVBand="1"/></w:tblPr>'
             "<w:tblGrid>" + "".join(f'<w:gridCol w:w="{x}"/>' for x in L) + "</w:tblGrid>"]

        def row(cells, kind, keep):
            c = []
            for i, t in enumerate(cells):
                t, state = t if isinstance(t, tuple) else (t, "")
                fill = state or {"head": ACC, "total": LIGHT}.get(kind) or ("F7F9FA" if kind % 2 else "")
                jc = '<w:jc w:val="right"/>' if i in right else '<w:jc w:val="center"/>' if i in center or t in ("☐",) else ""
                x = self.text(t, True, '<w:color w:val="FFFFFF"/>') if kind == "head" else self.text(t, kind == "total")
                c.append(f'<w:tc><w:tcPr><w:tcW w:w="{L[i]}" w:type="dxa"/>' + (f'<w:shd w:val="clear" w:color="auto" w:fill="{fill}"/>' if fill else "") + '<w:vAlign w:val="center"/></w:tcPr>'
                         + self.par(x, "Cell", ("<w:keepNext/>" if keep else "") + jc) + "</w:tc>")
            return f'<w:tr><w:trPr><w:cantSplit/>{"<w:tblHeader/>" if kind == "head" else ""}</w:trPr>{"".join(c)}</w:tr>'
        n = len(rows)
        o.append(row(head, "head", True))
        for i, r in enumerate(rows):
            assert len(r) == len(head), r
            o.append(row(r, "total" if total_row and i == n - 1 else i, i < n - 1 and (n <= 14 or i < 2 or i > n - 4)))
        return "".join(o) + "</w:tbl>" + self.par("", "After")

    def note(self, title, text, tone):
        col, background = TONES[tone]
        L = tw(USABLE)
        return (f'<w:tbl><w:tblPr><w:tblW w:w="{L}" w:type="dxa"/><w:tblBorders><w:left w:val="single" w:sz="36" w:space="0" w:color="{col}"/></w:tblBorders><w:tblLayout w:type="fixed"/>'
                f'<w:tblCellMar><w:top w:w="90" w:type="dxa"/><w:left w:w="170" w:type="dxa"/><w:bottom w:w="90" w:type="dxa"/><w:right w:w="170" w:type="dxa"/></w:tblCellMar></w:tblPr><w:tblGrid><w:gridCol w:w="{L}"/></w:tblGrid>'
                f'<w:tr><w:trPr><w:cantSplit/></w:trPr><w:tc><w:tcPr><w:tcW w:w="{L}" w:type="dxa"/><w:shd w:val="clear" w:color="auto" w:fill="{background}"/></w:tcPr>'
                + self.par(self.run(title, True, extra=f'<w:color w:val="{col}"/>'), "Note", "<w:keepNext/>") + self.par(self.text(text), "Note") + "</w:tc></w:tr></w:tbl>" + self.par("", "After"))

    def bullets(self, kind, items, resume=False):
        if kind == "ol" and not resume:
            self.lists.append(10 + len(self.lists))
        num = {"ul": 1, "ck": 2}.get(kind) or self.lists[-1]
        n = len(items)
        return "".join(self.par(self.text(v), "ListItem", (f'<w:keepNext/>' if i == 0 or i == n - 2 else "") + f'<w:keepLines/><w:numPr><w:ilvl w:val="0"/><w:numId w:val="{num}"/></w:numPr>') for i, v in enumerate(items))

    def section(self, orient, first=False):
        w, h, top, bottom, side = PAGE[orient]
        l = lambda mm: tw(mm)
        return (f'<w:sectPr>{"".join(f"""<w:{t}Reference w:type="default" r:id="{r}"/>""" for t, r in (("header", "rIdH"), ("footer", "rIdF")))}<w:type w:val="nextPage"/>'
                f'<w:pgSz w:w="{l(w)}" w:h="{l(h)}"{" w:orient=" + chr(34) + "landscape" + chr(34) if orient == "landscape" else ""}/>'
                f'<w:pgMar w:top="{l(top)}" w:right="{l(side)}" w:bottom="{l(bottom)}" w:left="{l(side)}" w:header="{l(8)}" w:footer="{l(7)}" w:gutter="0"/>{"<w:titlePg/>" if first else ""}</w:sectPr>')


def breaks(i):
    """Page break computed by paginate() for block i."""
    return i in BREAKS


def paginate(pdf):
    """First heading or table caption left alone at the foot of a page: WordCraft does not keep it with the table that follows."""
    pages = subprocess.run(["pdftotext", "-layout", str(pdf), "-"], capture_output=True, text=True, check=True).stdout.split("\f")
    for n, p in enumerate(pages):
        r = [" ".join(x.split()) for x in p.splitlines() if x.strip() and not re.match(r"\s*Page \d+ of", x)]
        if n < 3 or not r:
            continue
        for i, (kind, a, _) in enumerate(content.C):
            if kind == "tab" and re.match(rf"Table {NUM['tab', a[0]][0]}\. ", r[-1]):
                while content.C[i - 1][0] == "h" or content.C[i - 1][0] == "p" and content.C[i - 2][0] == "h":
                    i -= 1
                return i
            if kind == "h" and r[-1] == " ".join(f"{NUM['sec', a[1]][0]} {a[2]}".split()):
                return i
    return None


def body(d):
    x = [d.par(d.run(SUBTITLE), "Subtitle"), d.par(d.run(TITLE), "Title"),
         d.par(d.figure("closed", USABLE, "H-Buddy finished: a round pebble covered in grey fabric, with the white control disc on top"), "Figure"),
         d.par(d.text("The home speaker for talking to the assistant and listening to music. With an ESP32-S31 chip and four microphones: what to buy, how to order the boards, print, assemble and test."), "Opening"),
         d.note(f"Revision {REVISION} · {DATE}", f"New: {NEWS}. **If you have a printed copy with a lower number, or with none, it is out of date:** the number is at the top of every page.", "info"),
         d.note("Status: design", "Case, boards and program are checked only on the computer: nothing has yet been bought, printed, assembled or tried. **Forces and temperatures are estimates.**", "warning"),
         d.par(d.run("Contents"), "ContentsTitle", "<w:pageBreakBefore/>"), d.par(d.run("@@TOC@@"))]
    first, section_first, skip = True, True, False
    for i, (kind, a, k) in enumerate(content.C):
        if kind == "section":
            x.append(d.par("", "End", d.section(d.orient, section_first)))
            d.orient, section_first, skip = a[0], False, True
            continue
        if kind == "break":
            x.append(d.par("", "End", "<w:pageBreakBefore/>"))
            continue
        if kind == "h":
            level, id_, t = a
            n = NUM["sec", id_][0]
            page_break = (level == 1 or k.get("new_page") or breaks(i)) and not skip
            x.append(d.par(d.mark("sec_" + id_, d.run((n + ("  " if level == 1 else " ") if n else "") + t)), f"Heading{level}", "<w:pageBreakBefore/>" if page_break else ""))
        elif kind == "p":
            x.append(d.par(d.text(a[0]), "", ("<w:pageBreakBefore/>" if breaks(i) else "") + "<w:keepNext/>" if a[0].endswith(":") or content.C[min(i + 1, len(content.C) - 1)][0] in ("list", "tab", "code", "fig") else "<w:pageBreakBefore/>" if breaks(i) else ""))
        elif kind == "list":
            x.append(d.bullets(*a, **k))
        elif kind == "note":
            x.append(d.note(*a))
        elif kind == "code":
            x += [d.par(d.run(r, mono=True), "Code", "<w:keepNext/>" if j < len(a[0]) - 1 else "") for j, r in enumerate(a[0])] + [d.par("", "After")]
        elif kind == "tab":
            id_, cap, head, rows, widths = a
            x += [d.caption("tab", id_, cap, True, breaks(i)), d.table(head, rows, widths, **k)]
        elif kind == "fig":
            id_, file, cap, mm, alt = a
            if isinstance(file, list):
                g = d.run("  ").join(d.figure(f, (mm - 3) / len(file), alt) for f in file)
            else:
                g = d.figure(file, mm, alt)
            x += [d.par(g, "Figure"), d.caption("fig", id_, cap, False)]
        skip = False
    return "".join(x) + d.section(d.orient, section_first)


def styles():
    def s(id_, name, base="Normal", ppr="", rpr="", kind="paragraph", seg="", extra=""):
        return (f'<w:style w:type="{kind}" w:styleId="{id_}"><w:name w:val="{name}"/>' + (f'<w:basedOn w:val="{base}"/>' if base else "") + (f'<w:next w:val="{seg}"/>' if seg else "")
                + extra + "<w:qFormat/>" + (f"<w:pPr>{ppr}</w:pPr>" if ppr else "") + (f"<w:rPr>{rpr}</w:rPr>" if rpr else "") + "</w:style>")
    sz = lambda p: f'<w:sz w:val="{round(p * 2)}"/><w:szCs w:val="{round(p * 2)}"/>'
    sp = lambda a, b_, l=None: f'<w:spacing w:before="{a * 20:.0f}" w:after="{b_ * 20:.0f}"' + (f' w:line="{l}" w:lineRule="auto"' if l else "") + "/>"
    col = lambda c: f'<w:color w:val="{c}"/>'
    toc = lambda n, ind, r, first: s(f"TOC{n}", f"toc {n}", ppr=f'<w:tabs><w:tab w:val="right" w:leader="dot" w:pos="{tw(USABLE)}"/></w:tabs>{sp(first, 0, 216)}<w:ind w:left="{ind}"/>', rpr=r)
    return (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:styles {NS}><w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="{FONT}" w:hAnsi="{FONT}" w:cs="{FONT}" w:eastAsia="{FONT}"/>{col(INK)}{sz(10.5)}'
            f'<w:lang w:val="en-GB" w:eastAsia="en-GB" w:bidi="ar-SA"/></w:rPr></w:rPrDefault><w:pPrDefault/></w:docDefaults>'
            f'<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/><w:qFormat/><w:pPr>{sp(0, 6, 276)}</w:pPr></w:style>'
            '<w:style w:type="character" w:default="1" w:styleId="DefaultParagraphFont"><w:name w:val="Default Paragraph Font"/></w:style>'
            + s("Title", "Title", ppr=sp(0, 14, 216), rpr="<w:b/>" + col(INK) + sz(34)) + s("Subtitle", "Subtitle", ppr=sp(26, 2), rpr=col(ACC) + sz(15))
            + s("Opening", "Opening", ppr=sp(12, 16, 288), rpr=col(GREY) + sz(13))
            + s("Heading1", "heading 1", ppr="<w:keepNext/><w:keepLines/>" + sp(0, 10, 240) + '<w:outlineLvl w:val="0"/>', rpr="<w:b/>" + col(ACC) + sz(22), seg="Normal")
            + s("Heading2", "heading 2", ppr="<w:keepNext/><w:keepLines/>" + sp(15, 5, 240) + '<w:outlineLvl w:val="1"/>', rpr="<w:b/>" + col(INK) + sz(14.5), seg="Normal")
            + s("Heading3", "heading 3", ppr="<w:keepNext/><w:keepLines/>" + sp(11, 4, 240) + '<w:outlineLvl w:val="2"/>', rpr="<w:b/>" + col(ACC) + sz(11.5), seg="Normal")
            + s("ContentsTitle", "Contents title", ppr="<w:keepNext/>" + sp(0, 4), rpr="<w:b/>" + col(ACC) + sz(22))
            + toc(1, 0, "<w:b/>" + sz(10), 3) + toc(2, 300, sz(9), 0)
            + s("Caption", "caption", ppr="<w:keepLines/>" + sp(3, 9, 240), rpr=col(GREY) + sz(9.5)) + s("Figure", "Figure", ppr="<w:keepNext/>" + sp(6, 2, 240) + '<w:jc w:val="left"/>')
            + s("Cell", "Cell", ppr=sp(0, 0, 247), rpr=sz(9.5)) + s("Note", "Note", ppr="<w:keepLines/>" + sp(0, 2, 264), rpr=sz(10))
            + s("After", "After table", ppr=sp(0, 0, 120), rpr=sz(5)) + s("End", "Section end", ppr=sp(0, 0, 20), rpr=sz(1))
            + s("ListItem", "ListItem", ppr=sp(0, 4, 269)) + s("Code", "Code", ppr=f'<w:shd w:val="clear" w:color="auto" w:fill="F1F4F5"/>{sp(0, 0, 264)}', rpr=f'<w:rFonts w:ascii="{MONO}" w:hAnsi="{MONO}" w:cs="{MONO}"/>' + sz(9))
            + s("Header", "header", ppr=sp(0, 0, 240), rpr=col(GREY) + sz(8.5)) + s("Footer", "footer", ppr=sp(0, 0, 240) + '<w:jc w:val="center"/>', rpr=col(GREY) + sz(8.5))
            + s("Hyperlink", "Hyperlink", "DefaultParagraphFont", rpr=col("0B5CAD") + '<w:u w:val="single"/>', kind="character") + s("CrossRef", "Cross reference", "DefaultParagraphFont", rpr=col(ACC), kind="character") + "</w:styles>")


def numbering(d):
    def abstract(i, fmt, text, rpr=""):
        return (f'<w:abstractNum w:abstractNumId="{i}"><w:multiLevelType w:val="singleLevel"/><w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="{fmt}"/><w:lvlText w:val="{text}"/><w:lvlJc w:val="left"/>'
                f'<w:pPr><w:ind w:left="{tw(8)}" w:hanging="{tw(8)}"/></w:pPr><w:rPr>{rpr}</w:rPr></w:lvl></w:abstractNum>')
    a = abstract(1, "bullet", "•", f'<w:color w:val="{ACC}"/>') + abstract(2, "bullet", "☐", f'<w:rFonts w:ascii="{MONO}" w:hAnsi="{MONO}" w:cs="{MONO}"/><w:sz w:val="24"/>')
    a += "".join(abstract(n, "decimal", "%1.", f'<w:b/><w:color w:val="{ACC}"/>') for n in d.lists)
    return f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:numbering {NS}>{a}' + "".join(f'<w:num w:numId="{n}"><w:abstractNumId w:val="{n}"/></w:num>' for n in [1, 2, *d.lists]) + "</w:numbering>"


def write(where):
    d = Doc()
    c = body(d)
    R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    rel = "".join(f'<Relationship Id="{i}" Type="{R}/{"hyperlink" if t == "link" else "image"}" Target="{esc(v) if t == "link" else "media/" + v}"{" TargetMode=" + chr(34) + "External" + chr(34) if t == "link" else ""}/>' for (t, v), i in d.rel.items())
    rel += "".join(f'<Relationship Id="{i}" Type="{R}/{t}" Target="{f}.xml"/>' for i, t, f in (("rIdS", "styles", "styles"), ("rIdN", "numbering", "numbering"), ("rIdE", "settings", "settings"), ("rIdH", "header", "header1"), ("rIdF", "footer", "footer1")))
    X = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    ct = "application/vnd.openxmlformats-officedocument.wordprocessingml."
    parts = {
        "[Content_Types].xml": X + '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/>'
        '<Default Extension="png" ContentType="image/png"/><Default Extension="jpg" ContentType="image/jpeg"/>' + f'<Override PartName="/word/document.xml" ContentType="{ct}document.main+xml"/>'
        + "".join(f'<Override PartName="/word/{f}.xml" ContentType="{ct}{t}+xml"/>' for f, t in (("styles", "styles"), ("numbering", "numbering"), ("settings", "settings"), ("header1", "header"), ("footer1", "footer")))
        + '<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/></Types>',
        "_rels/.rels": X + f'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="{R}/officeDocument" Target="word/document.xml"/>'
        '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/></Relationships>',
        "docProps/core.xml": X + '<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/">'
        f"<dc:title>{esc(TITLE)}. {SUBTITLE}</dc:title><dc:creator>{AUTHOR}</dc:creator><dc:language>en-GB</dc:language></cp:coreProperties>",
        "word/_rels/document.xml.rels": X + f'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">{rel}</Relationships>',
        "word/document.xml": X + f"<w:document {NS}><w:body>{c}</w:body></w:document>", "word/styles.xml": styles(), "word/numbering.xml": numbering(d),
        "word/settings.xml": X + f'<w:settings {NS}><w:compat><w:compatSetting w:name="compatibilityMode" w:uri="http://schemas.microsoft.com/office/word" w:val="15"/></w:compat></w:settings>',
        "word/header1.xml": X + f'<w:hdr {NS}>{d.par(d.run(f"{TITLE} · {SUBTITLE} · Revision {REVISION} · {DATE}"), "Header")}</w:hdr>',
        "word/footer1.xml": X + f'<w:ftr {NS}>{d.par(d.run("Page ") + d.field("PAGE", 1) + d.run(" of ") + d.field("NUMPAGES", 1), "Footer")}</w:ftr>'}
    with zipfile.ZipFile(where, "w", zipfile.ZIP_DEFLATED) as z:
        for n, t in parts.items():
            z.writestr(n, t)
        for f, n in d.media.items():
            z.write(f, "word/media/" + n, zipfile.ZIP_STORED)
    return d


def main():
    number()
    for attempt in range(25):
        i = build_once()
        if i is None:
            break
        assert i not in BREAKS, ("heading that does not move", content.C[i])
        BREAKS.add(i)
        print("page break before", content.C[i][1][:3])
    print(DOCX, PDF, sep="\n")


def clean(p):
    """Removes the empty heading that WordCraft puts above the contents, and tool names from the metadata."""
    with zipfile.ZipFile(p) as z:
        chunks = {i.filename: z.read(i) for i in z.infolist()}
    x = chunks["word/document.xml"].decode()
    x, n = re.subn(r'<w:p><w:pPr><w:pStyle w:val="TOCHeading"/></w:pPr></w:p>', "", x)
    assert n == 1, "contents heading"
    chunks["word/document.xml"] = x.encode()
    chunks["docProps/core.xml"] = re.sub(rb"<cp:lastModifiedBy>.*?</cp:lastModifiedBy>", b"", chunks["docProps/core.xml"])
    with zipfile.ZipFile(p, "w", zipfile.ZIP_DEFLATED) as z:
        for k, v in chunks.items():
            z.writestr(k, v)


def build_once():
    with tempfile.TemporaryDirectory(prefix="manual_") as t:
        t = pathlib.Path(t)
        write(t / "a.docx")
        cmd = [("edit.find", dict(text="@@TOC@@")), ("text.insert", dict(text="")), ("references.toc", dict(levels=2, title="")), ("references.updateFields", dict(all=True))]
        (t / "s.json").write_text(json.dumps({"file": "a.docx", "commands": [{"command": c, "params": p} for c, p in cmd], "save": ["b.docx"]}))
        r = subprocess.run(["wordcraft-cli", "run", "--script", "s.json", "--print"], cwd=t, capture_output=True, text=True)
        if r.returncode:
            raise SystemExit("WordCraft: " + (r.stderr or r.stdout)[-2000:])
        clean(t / "b.docx")
        subprocess.run(["wordcraft-cli", "validate", "b.docx"], cwd=t, check=True, stdout=subprocess.DEVNULL)
        subprocess.run(["wordcraft-cli", "convert", "b.docx", "b.pdf"], cwd=t, check=True, stdout=subprocess.DEVNULL)
        shutil.copyfile(t / "b.docx", DOCX)
        shutil.copyfile(t / "b.pdf", PDF)
        return paginate(PDF)


if __name__ == "__main__":
    main()
