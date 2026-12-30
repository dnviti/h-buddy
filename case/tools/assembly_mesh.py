"""Assembly tests inside Blender; run through check_assembly.py."""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import mesh as M  # noqa: E402
from scene_base import load_assembly, copies  # noqa: E402

ARG = sys.argv[sys.argv.index("--") + 1:]
O = load_assembly(ARG[0], set(json.loads(ARG[1])))
q = math.sqrt(.5)
T = lambda x, y, z: Matrix.Translation((x, y, z))
Rz = lambda g: Matrix.Rotation(math.radians(-g), 4, "Z")      # clockwise seen from above, like the azimuths of the design


def travel(title, moving, fixed, steps):
    """steps = [(name, matrix)]; says where the parts touch along the way and how much."""
    worst, at_end, along = {}, 0.0, []
    for i, (name, m) in enumerate(steps):
        for k in moving:
            O[k].matrix_world = m
        bpy.context.view_layer.update()
        tot = 0.0
        for a in moving:
            for b in fixed:
                v, where = M.common_volume(O[a], O[b])
                if v > 0.02:
                    tot += v
                    if v > worst.get((a, b), (0,))[0]:
                        worst[a, b] = (v, name, where)
        if i == len(steps) - 1:
            at_end = tot
        elif tot > 0.02:
            along.append(name)
    for k in moving:
        O[k].matrix_world = Matrix()
    print(f"|{title}: {'clear all the way' if not along else f'touches in {len(along)} positions out of {len(steps)}, from {along[0]} to {along[-1]}'}; at the end of travel {at_end:.2f} mm3")
    for (a, b), (v, n, where) in sorted(worst.items(), key=lambda x: -x[1][0]):
        print(f"|      {a} / {b}: at most {v:.2f} mm3, {n}, around {where}")
    sys.stdout.flush()
    return not along


def key(title, screws, direction, against, r=1.6, long=60):
    """Does the hex key reach the head straight? A cylinder of length 'long' behind each head."""
    for v in screws:
        lo, hi = M.bbox(O[v])
        c = (lo + hi) / 2
        p = Vector((c[0], c[1], hi[2] + .1 if direction > 0 else lo[2] - .1))
        s = M.cylinder(p, (0, 0, direction), r, long)
        hit = [(k, round(M.common_volume(s, O[k])[0], 1)) for k in against]
        hit = [x for x in hit if x[1] > .02]
        print(f"|{title}, {v} at ({c[0]:.0f}, {c[1]:.0f}): {'key clear' if not hit else f'key BLOCKED by {hit}'}")
        bpy.data.objects.remove(s)


CAPS = copies(O, "Mic cap")
DISC = ["Top disc", "Light ring", "Button", "Control board", *CAPS, *copies(O, "Thread-forming screw 2x6")]
CHAMBER = {s: [f"{S} chamber, front shell", f"{S} chamber, rear shell", c, f"{S} grommet"] for s, S, c in (("left", "Left", "DMA45-8 speaker"), ("right", "Right", "DMA45-8 speaker (2)"))}
DUCTS = ["Left duct", "Right duct"]
V22 = copies(O, "Thread-forming screw 2.2x10")
num = lambda n: int(n.split("(")[1][:-1]) if "(" in n else 1
V1, V2, V4 = ([v for v in V22 if a <= num(v) <= b] for a, b in ((1, 8), (9, 16), (17, 20)))
V4B = copies(O, "Thread-forming screw 2.2x8")
UP = lambda start, step: [(f"z={z:g}", T(0, 0, z)) for z in np.arange(-start, .01, step)]

print("|--- PROPOSED ORDER")
travel("1 upper ring goes up into the dome from below", ["Upper ring"], ["Dome"], UP(60, 3))
travel("2 ducts in place with the dome and the upper ring", DUCTS, ["Dome", "Upper ring", *V2], [("in place", Matrix())])
travel("3 lower ring goes up around the ducts", ["Lower ring"], ["Dome", "Upper ring", *DUCTS, *V2], UP(40, 2))
in_front = ["Dome", "Upper ring", "Lower ring", *DUCTS, *V1, *V2]
for s, x in (("left", 1), ("right", -1)):
    other = [] if s == "left" else CHAMBER["left"]
    steps = [(f"z={z:g}, set back by 3", T(-3 * q * x, -3 * q, z)) for z in np.arange(-62, .1, 2)] + [(f"forward, {a} to go", T(-a * q * x, -a * q, 0)) for a in (2.5, 2, 1.5, 1, .5, 0)]
    travel(f"4 {s} chamber goes up set back and then moves forward", CHAMBER[s], in_front + other, steps)
travel("4 left chamber goes straight up, without setting back", CHAMBER["left"], in_front, UP(62, 2))
fitted = in_front + CHAMBER["left"] + CHAMBER["right"]
travel("5 complete top disc goes down into the mouth", DISC, fitted + V4B, [(f"z=+{z:g}", T(0, 0, z)) for z in np.arange(24, -.1, -1)])
for g in (90, 180, 270):
    travel(f"5 top disc turned by {g} degrees, 2 mm from the bottom", ["Top disc"], ["Upper ring"], [("at 2 mm", T(0, 0, 2) @ Rz(g)), ("at 2 mm", T(0, 0, 2) @ Rz(g))])
everything = fitted + DISC + V4 + V4B
travel("6 base goes up onto the lower ring", ["Base"], everything, UP(14, .5))
BOTTOM = ["Bottom", "Main board"]
travel("7 bottom with the board: goes up turned by 6.3 degrees, then turns", BOTTOM, everything + ["Base"],
       [(f"z={z:g}", T(0, 0, z) @ Rz(6.3)) for z in np.arange(-32, .01, 1)] + [(f"turning, {a:.1f} to go", Rz(a)) for a in np.linspace(6.3, 0, 12)])
travel("7 bottom turned the wrong way", BOTTOM, everything + ["Base"], [(f"z={z:g}", T(0, 0, z) @ Rz(-6.3)) for z in np.arange(-32, .01, 1)])
travel("7 bottom with the board: goes up already straight", BOTTOM, everything + ["Base"], UP(32, 2))
print("|--- KEYS")
key("upper ring screws from below, before the chambers", V2, -1, ["Dome", "Upper ring"])
key("upper ring screws from below, with the ducts", V2, -1, ["Dome", "Upper ring", *DUCTS])
key("lower ring screws from below", V1, -1, ["Dome", "Lower ring", *DUCTS])
key("high chamber screws, from the mouth without the top disc", V4B, 1, ["Dome", "Upper ring", "Lower ring"])
key("high chamber screws, from the mouth with the top disc", V4B, 1, ["Top disc", "Control board"])
key("low chamber screws", V4, -1, fitted)
key("low chamber screws, with the base", V4, -1, fitted + ["Base"])
key("upper ring screws from below, with the chambers", V2, -1, fitted)
print("|--- ALTERNATIVE ORDERS")
travel("upper ring AFTER the lower ring", ["Upper ring"], ["Dome", "Lower ring"], UP(60, 3))
travel("ducts AFTER the lower ring, going straight up", DUCTS, ["Dome", "Lower ring"], UP(60, 3))
travel("lower ring AFTER the chambers", ["Lower ring"], CHAMBER["left"] + CHAMBER["right"], UP(60, 3))
travel("chambers AFTER the base", CHAMBER["left"], in_front + ["Base"], [(f"z={z:g}", T(-3 * q, -3 * q, z)) for z in np.arange(-62, .1, 3)])
os._exit(0)
