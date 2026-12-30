#!/usr/bin/env python3
"""3D models of the parts that the KiCad library does not have: simple solids made by us, without brands.

Writes library/models/{mic,ph2,tqfn,ts1187,usbc}.step with solidcraft-cli. Sizes in mm taken from the footprints and the outlines of the
parts; origin and orientation are those expected by the footprints. The sixth model, button_12x12x4.3.step, is ours too.
"""
import json
import os

import common as c

FOLDER = os.path.join(c.LIB, "models")
BLACK, DARK, METAL, GOLD, CREAM, LIGHT = "#1f1f1f", "#3a3a3a", "#c4c6c8", "#d4ad45", "#e6dcc8", "#e8e8e8"


class Model:
    """Collects the SolidCraft commands and the colour of each body."""

    def __init__(self):
        self.commands, self.colors = [], {}

    def run(self, comando, **k):
        self.commands.append({"command": comando, "params": k})

    def _body(self, name, color, operation, targets):
        if name and operation == "new":
            self.colors.setdefault(color, []).append(name)
            return {"operation": "new", "body_name": name}
        return {"operation": operation, "targets": targets}

    def box(self, x, y, z, name=None, color=None, operation="new", targets=None):
        self.run("solid.box", corner=[x[0], y[0], z[0]], length=round(x[1] - x[0], 3), width=round(y[1] - y[0], 3), height=round(z[1] - z[0], 3),
                 **self._body(name, color, operation, targets))

    def cylinder(self, x, y, z, r, name=None, color=None, operation="new", targets=None):
        self.run("solid.cylinder", base=[x, y, z[0]], radius=r, height=round(z[1] - z[0], 3), **self._body(name, color, operation, targets))

    def prism(self, plane, start, thickness, drawing, name=None, color=None, operation="new", targets=None):
        """Drawing (command, parameters) on the "XY" or "XZ" plane shifted by "start" along the normal, then extruded."""
        s = f"s{len(self.commands)}"
        self.run("sketch.create", plane=plane, offset=start, name=s)
        self.run(drawing[0], **drawing[1])
        self.run("sketch.finish")
        self.run("solid.extrude", sketch=s, distance=thickness, **self._body(name, color, operation, targets))

    def save(self, file):
        commands = self.commands + [{"command": "appearance.assign", "params": {"bodies": names, "color": k}} for k, names in self.colors.items()]
        c.execute("solidcraft-cli", "run", "-", "--out", os.path.join(FOLDER, file), "--quiet", input=json.dumps({"commands": commands}))


def microphone():
    """4 × 3 × 1.2 mm, sound port at the bottom, towards -y."""
    m = Model()
    m.box((-1.5, 1.5), (-2, 2), (0, .25), "base", BLACK)
    m.cylinder(0, -.68, (0, .25), .3, operation="cut", targets=["base"])
    m.box((-1.35, 1.35), (-1.85, 1.85), (.25, 1.2), "cover", METAL)
    m.run("solid.fillet", edges=[[x, y, .72] for x in (-1.35, 1.35) for y in (-1.85, 1.85)], radius=.35)
    m.run("solid.fillet", edges=[[1.35, 0, 1.2]], radius=.2)
    m.cylinder(0, -.68, (-.01, 0), 1.0, "ring", GOLD)
    m.cylinder(0, -.68, (-.01, 0), .55, operation="cut", targets=["ring"])
    for i, (x, y) in enumerate((x, y) for x in (-.85, .85) for y in (.8, 1.5)):
        m.box((x - .35, x + .35), (y - .225, y + .225), (-.01, 0), f"pad {i + 1}", GOLD)
    m.save("mic.step")


def speaker_connector():
    """2-pin JST PH, horizontal: mouth towards -y, solder pins at +y, mounting tabs on the sides."""
    m = Model()
    m.box((-4.75, 2.75), (-1.65, 4.35), (0, 5.5), "body", CREAM)
    m.box((-4.75, 2.75), (4.35, 6.0), (0, 3.0), operation="join", targets=["body"])
    m.box((-3.75, 1.75), (-1.65, 3.2), (.6, 4.6), operation="cut", targets=["body"])
    for x in (-3.5, .5):
        m.box((x, x + 1), (.2, 4.35), (4.6, 5.5), operation="cut", targets=["body"])
    for i, x in enumerate((-2, 0), 1):
        m.box((x - .25, x + .25), (-1.0, 3.2), (2.95, 3.45), f"post {i}", METAL)
        m.box((x - .25, x + .25), (6.0, 7.0), (0, .5), f"pin {i}", METAL)
    for i, x in enumerate((-5.0, 2.75), 1):
        m.box((x, x + .25), (-1.65, 1.65), (0, 2.75), f"tab {i}", METAL)
    m.save("ph2.step")


def amplifier():
    """TQFN-16 3 × 3 × 0.75, pitch 0.5, centre pad 1.5 × 1.5, pin 1 dot towards -x, -y."""
    m = Model()
    m.box((-1.5, 1.5), (-1.5, 1.5), (0, .75), "body", DARK)
    n = 0
    for v in (-.75, -.25, .25, .75):
        q = (v - .125, v + .125)
        for x, y in (((-1.51, -1.1), q), ((1.1, 1.51), q), (q, (-1.51, -1.1)), (q, (1.1, 1.51))):
            n += 1
            m.box(x, y, (-.01, .2), operation="cut", targets=["body"])
            m.box(x, y, (-.01, .2), f"pin {n}", METAL)
    m.box((-.75, .75), (-.75, .75), (-.01, 0), "pad", METAL)
    m.cylinder(-1.2, -1.15, (.74, .75), .14, operation="cut", targets=["body"])
    m.cylinder(-1.2, -1.15, (.74, .75), .14, "dot", LIGHT)
    m.save("tqfn.step")


def push_button():
    """XKB TS-1187A: body 5.2 × 5.2, 1.5 high with the round button, four pins (6.5 tip to tip)."""
    m = Model()
    points = [[1.29, 2.6], [-1.29, 2.6], [-2.6, 1.29], [-2.6, -1.29], [-1.29, -2.6], [1.29, -2.6], [2.6, -1.29], [2.6, 1.29]]
    octagon = ("sketch.line", {"points": points, "closed": True})
    m.prism("XY", 0, .7, octagon, "base", BLACK)
    m.prism("XY", .7, .5, octagon, "plate", METAL)
    m.cylinder(0, 0, (1.2, 1.5), 1.0, "button", DARK)
    for i, (sx, sy) in enumerate(((1, 1), (1, -1), (-1, 1), (-1, -1)), 1):
        x, y = sorted((1.9 * sx, 3.25 * sx)), sorted((1.6 * sy, 2.1 * sy))
        m.box(x, y, (-.05, .2), operation="cut", targets=["base"])
        m.box(x, y, (-.05, .2), f"pin {i}", METAL)
    m.save("ts1187.step")


def usb_socket():
    """Horizontal 16-contact USB-C (HRO TYPE-C-31-M-12): mouth towards +y, solder contacts towards -y."""
    m = Model()
    mouth = ("sketch.slot.center_to_center", {"p0": [-2.89, -1.63], "p1": [2.89, -1.63], "width": 2.56})     # on the XZ plane: drawing y = -z
    m.box((-4.47, 4.47), (-4.7, 2.6), (0, 3.25), "shell", METAL)
    m.run("solid.fillet", edges=[[x, -1.05, z] for x in (-4.47, 4.47) for z in (0, 3.25)], radius=1.2)
    m.prism("XZ", -4.7, 7.3, mouth, operation="cut", targets=["shell"])
    for x in (-4.47, 4.17):
        for y in ((-4.7, -3.7), (-.45, .35)):
            m.box((x, x + .3), y, (-.85, 1.3), operation="join", targets=["shell"])
    m.prism("XZ", -4.7, 1.1, mouth, "insulating back", BLACK)
    m.box((-3.35, 3.35), (-3.6, 1.8), (1.28, 1.98), "tongue", DARK)
    for i, x in enumerate((-2.89, 2.89), 1):
        m.cylinder(x, -3.66, (-.85, 0), .25, f"peg {i}", BLACK)
    contacts = [(s * x, w) for x, w in ((3.2, .4), (2.4, .4), (1.75, .25), (1.25, .25), (.75, .25), (.25, .25)) for s in (-1, 1)]
    for i, (x, w) in enumerate(contacts, 1):
        m.box((x - w / 2, x + w / 2), (-5.3, -4.7), (0, .15), f"contact {i}", GOLD)
    m.save("usbc.step")


if __name__ == "__main__":
    for f in (microphone, speaker_connector, amplifier, push_button, usb_socket):
        f()
        print(" ", f.__name__)
