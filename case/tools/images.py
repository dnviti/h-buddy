#!/usr/bin/env python3
"""Makes the pictures images/*.png with Blender, from the SolidCraft assembly. Usage: python3 images.py [name ...]   (without names it makes them all)"""
import json
import os
import subprocess
import sys

sys.dont_write_bytecode = True
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

import profile  # noqa: E402
from common import PARTS, TEST_PIECES, CASE, temp_dir, export_assembly, in_blender  # noqa: E402

OUT = os.path.join(CASE, "images")
SIDE_BY_SIDE = {"chamber_exploded": ("The parts of a chamber", "The joint seen from above"), "bottom_lock": ("1. Goes up turned by 6 degrees", "2. Turn clockwise, seen from below", "A hook under its tooth, from inside", "The snap tongue, from below"), "m_06": ("From below", "From the mouth, before the top disc")}


def font(h):
    f = ImageFont.truetype(subprocess.run(["fc-match", "Noto Sans", "-f", "%{file}"], capture_output=True, text=True, check=True).stdout, h)
    try:
        f.set_variation_by_axes([600])
    except OSError:                           # not a variable font
        pass
    return f


def wrap(d, t, f, wide):
    """At most three lines, without exceeding 'wide'."""
    rows = [""]
    for p in t.replace("  ", "\u00a0\u00a0").split(" "):
        if rows[-1] and d.textlength(rows[-1] + " " + p, f) > wide:
            rows.append(p)
        else:
            rows[-1] = (rows[-1] + " " + p).strip(" ")
    return "\n".join(rows)


def text_box(d, x, y, t, f):
    """Text on white, with x, y = top left corner; returns its size."""
    b = d.multiline_textbbox((0, 0), t, f, spacing=4)
    d.rectangle((x - 6, y - 6, x + b[2] + 6, y + b[3] + 8), (255, 255, 255))
    d.multiline_text((x, y), t, (30, 34, 40), f, spacing=4)


def leader(d, a, b, W):
    d.line([a, b], (60, 66, 74), max(2, W // 700))
    r = max(5, W // 280)
    d.ellipse((b[0] - r, b[1] - r, b[0] + r, b[1] + r), (23, 105, 209), (255, 255, 255), 2)


def annotate(im, labels, h):
    """Texts on both sides, or above and below if the picture is very wide. "#text" is written right there."""
    W, H = im.size
    f = font(h)
    labels = [tuple(v) for v in labels]
    if W / H > 2.1 and not labels[0][0].startswith("#"):
        tall = round(h * 4.2)
        im2 = Image.new("RGB", (W, H + 2 * tall), (255, 255, 255))
        im2.paste(im, (0, tall))
        im, d = im2, ImageDraw.Draw(im2)
        ordered = sorted((x, y + tall, t) for t, x, y in labels)
        for side in (0, 1):
            col = ordered[side::2]
            texts = [wrap(d, t, f, W / len(col) * .86) for *_, t in col]
            widths = [d.multiline_textbbox((0, 0), t, f, spacing=4)[2] for t in texts]
            xs = []
            for (x, *_), w in zip(col, widths):
                xs.append(max(x - w / 2, xs[-1][1] + 24 if xs else 10))
                xs[-1] = (xs[-1], xs[-1] + w)
            limit = W - 10
            for i in reversed(range(len(xs))):
                s = min(xs[i][0], limit - widths[i])
                xs[i], limit = (s, s + widths[i]), s - 24
            for (x, y, _), t, (s, e) in zip(col, texts, xs):
                b = d.multiline_textbbox((0, 0), t, f, spacing=4)[3]
                ty = tall - b - 26 if not side else H + tall + 14
                leader(d, ((s + e) / 2, ty + b + 6 if not side else ty), (x, y), W)
                text_box(d, s, ty, t, f)
        return im
    d = ImageDraw.Draw(im)
    for t, x, y in labels:
        if t.startswith("#"):
            d.text((x, y), t[1:], (40, 44, 50), f, anchor="mm")
    for side in (0, 1):
        col = sorted((v for v in labels if not v[0].startswith("#") and (v[1] >= W / 2) == side), key=lambda v: v[2])
        texts = [wrap(d, t, f, W * .2) for t, *_ in col]
        sizes = [d.multiline_textbbox((0, 0), t, f, spacing=4)[2:] for t in texts]
        ys = []
        for (_, _, y), (_, b) in zip(col, sizes):
            ys.append(max(y - b / 2, ys[-1][1] + h * .7 if ys else 8))
            ys[-1] = (ys[-1], ys[-1] + b)
        limit = H - 12
        for i in reversed(range(len(ys))):
            s = min(ys[i][0], limit - sizes[i][1])
            ys[i], limit = (s, s + sizes[i][1]), s - h * .7
        for (_, x, y), t, (w, b), (s, e) in zip(col, texts, sizes, ys):
            tx = 14 if not side else W - 14 - w
            leader(d, (tx + w + 8 if not side else tx - 8, (s + e) / 2 + 3), (x, y), W)
            text_box(d, tx, s, t, f)
    return im


def finish(folder):
    labels = json.load(open(os.path.join(folder, "labels.json")))
    done = {}
    for n, v in labels.items():
        im = Image.open(os.path.join(folder, n + ".png")).convert("RGBA")
        white = Image.new("RGBA", im.size, (255, 255, 255, 255))
        im = Image.alpha_composite(white, im).convert("RGB")
        side_by_side = n[:-2] in SIDE_BY_SIDE
        done[n] = annotate(im, v, 32 if side_by_side else round(im.width / 56)) if v else im
    for base, titles in SIDE_BY_SIDE.items():
        pieces = [done.pop(f"{base}_{k}") for k in range(1, len(titles) + 1) if f"{base}_{k}" in done]
        if not pieces:
            continue
        head, columns = 70, 2
        rows = [pieces[k:k + columns] for k in range(0, len(pieces), columns)]
        heights = [max(p.height for p in r) + head for r in rows]
        im = Image.new("RGB", (max(sum(p.width + 30 for p in r) - 30 for r in rows), sum(heights)), (255, 255, 255))
        d, y, titles = ImageDraw.Draw(im), 0, iter(titles)
        for r, tall in zip(rows, heights):
            x = 0
            for p in r:
                d.text((x + p.width / 2, y + head / 2), next(titles), (23, 105, 209), font(38), anchor="mm")
                im.paste(p, (x, y + head + (tall - head - p.height) // 2))
                x += p.width + 30
            y += tall
        done[base] = im
    for n, im in done.items():
        im.save(os.path.join(OUT, n + ".png"), optimize=True)
        print(n, im.size)


def main():
    os.makedirs(OUT, exist_ok=True)
    loop = profile.section(profile.triangles("Stoffa cupola", 0.02), 160)[0]
    rim = max(range(len(loop)), key=lambda i: (loop[i][0] > 83.9, -abs(loop[i][1] - 32.5)))
    prof = loop[rim:] + loop[:rim]
    if prof[len(prof) // 10][1] < prof[0][1]:
        prof = [prof[0], *prof[:0:-1]]
    end = next(i for i, p in enumerate(prof) if p[0] < 50 and p[1] < 82)
    with temp_dir() as t:
        data = dict(obj=os.environ.get("ASSEMBLY_OBJ") or export_assembly(t), output=t, only=sys.argv[1:], names=[v[0] for v in PARTS.values()], profile=prof[:end][::-1], tests=TEST_PIECES, samples=int(os.environ.get("SAMPLES", "72")))
        f = os.path.join(t, "data.json")
        json.dump(data, open(f, "w"))
        in_blender("scenes.py", f)
        finish(t)


if __name__ == "__main__":
    main()
