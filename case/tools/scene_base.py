"""Loads the assembly inside Blender: one object per part, with short names. Not run on its own: the scenes of images.py and check_assembly.py use it."""
import math
import re

import bpy

import mesh as M


def load_assembly(obj, ours):
    """{name: object}. "Name", "Name (2)"...; the real boards become "Main board" and "Control board"."""
    M.clear()
    out, boards = {}, {"Main board": [], "Control board": []}
    for o in M.load_bodies(obj):
        short = re.sub(r"\.\d{3}$", "", o.name)
        m = re.search(r"/([^/]+)\)$", short)
        head = short.split(" (H-Buddy")[0]
        base = re.sub(r" \(\d+\)$", "", head)
        if base in ours:
            k = re.search(r"\((\d+)\)$", m[1]) if m else None
            name = base + (f" ({k[1]})" if k else "")
            assert name not in out, name
            o.name = name
            out[name] = o
        else:
            boards["Main board" if M.bbox(o)[0][2] < 40 else "Control board"].append(o)
    for n, l in boards.items():
        out[n] = M.join(l, n)
    return out


def smooth(o, degrees=30):
    for p in o.data.polygons:
        p.use_smooth = True
    o.data.set_sharp_from_angle(angle=math.radians(degrees))
    m = o.modifiers.new("flat faces", "WEIGHTED_NORMAL")      # the large faces stay flat even next to fillets
    m.keep_sharp, m.weight = True, 100


def copies(O, *names):
    """All the copies of the given parts."""
    return [k for k in O if re.sub(r" \(\d+\)$", "", k) in names]
