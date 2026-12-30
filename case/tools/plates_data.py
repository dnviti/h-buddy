"""Print choices, system profiles, reading and silhouettes of the STLs. Not run on its own: plates.py, slice.py and bom.py use it."""
import glob
import json
import os
import re

import numpy as np
import shapely
from shapely.geometry import MultiPoint

from common import TEST_PIECES, CASE, STL

OUTPUT = os.path.join(CASE, "print", "h-buddy_plates.3mf")
IMAGE = os.path.join(CASE, "print", "plates_preview.png")
SYSTEM = os.path.expanduser(os.environ.get("ELEGOO_PROFILES", "~/.config/ElegooSlicer/system"))
MACHINE, PROCESS = "Elegoo Centauri Carbon 2 0.4 nozzle", "0.20mm Standard @Elegoo CC2 0.4 nozzle"
FABRIC, DARK, WHITE, LIGHT = 1, 2, 3, 4      # filament number
FILAMENTS = {FABRIC: ("Elegoo PETG @ECC2", "#8A8D91"), DARK: ("Elegoo PETG @ECC2", "#2B2D31"),
             WHITE: ("Elegoo PETG @ECC2", "#FFFFFF"), LIGHT: ("Elegoo PETG Translucent @ECC2", "#DCEBF2")}
COLORS = {FABRIC: "gray like the fabric", DARK: "dark", WHITE: "white", LIGHT: "natural or clear"}
# common settings from design.md that differ from the system profile; infill, brim and supports change part by part
OVERRIDES = {"wall_loops": "4", "top_shell_layers": "5", "bottom_shell_layers": "5", "wall_generator": "arachne", "sparse_infill_density": "20%", "brim_type": "no_brim",
             "support_type": "normal(auto)", "support_on_build_plate_only": "1", "support_threshold_angle": "40"}
PETG = {"nozzle_temperature": "245", "nozzle_temperature_initial_layer": "245", "textured_plate_temp": "75", "textured_plate_temp_initial_layer": "75", "hot_plate_temp": "75",
        "hot_plate_temp_initial_layer": "75", "fan_min_speed": "30", "fan_max_speed": "50", "overhang_fan_speed": "60"}
MARGIN = 5.0
DARK_PARTS = ["base", "lower_ring", "bottom", "upper_ring"]
SPACING = 1.2                                 # distance between plates in the slicer, in plate widths


def _p(count, fil, infill, supports=False, brim=0.0, file=None):
    return dict(count=count, filament=fil, infill=infill, supports=supports, brim=brim, file=file)


PRINTED = {  # quantity, filament, infill %, supports, brim mm: the "Parts" table of design.md
    "dome": _p(1, FABRIC, 20, brim=4.0), "mic_cap": _p(4, FABRIC, 20, brim=4.0, file="mic_cap_x4"),
    "upper_ring": _p(1, DARK, 100), "lower_ring": _p(1, DARK, 100), "base": _p(1, DARK, 100), "bottom": _p(1, DARK, 100),
    "top_disc": _p(1, WHITE, 20), "button": _p(1, WHITE, 20), "light_ring": _p(1, LIGHT, 100),
    "chamber_front_left": _p(1, DARK, 100, True), "chamber_front_right": _p(1, DARK, 100, True),
    "chamber_rear_left": _p(1, DARK, 100), "chamber_rear_right": _p(1, DARK, 100), "duct": _p(2, DARK, 100, True, file="duct_x2"),
}
TESTS = {n: _p(1, DARK, 100) for n in ("test_dome", "test_lower_ring", "test_base", "test_bottom", "test_upper_ring", "test_disc", "test_mic",
                                       "test_joint_tongue", "test_joint_groove", "test_seal_a", "test_seal_b")}
TESTS["mic_cap_x1"] = _p(1, DARK, 20, brim=4.0)
ALL = PRINTED | TESTS
BRIM = {n: d["brim"] for n, d in ALL.items() if d["brim"]}


def stl_file(name):
    return os.path.join(TEST_PIECES if name in TESTS else STL, (ALL[name]["file"] or name) + ".stl")


def read_stl(name):
    with open(stl_file(name), "rb") as f:
        f.seek(80)
        n = int.from_bytes(f.read(4), "little")
        d = np.fromfile(f, np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]), n)
    return d["v"] + 0.0                       # the + 0.0 removes "minus zero"


def outline(t):
    """True footprint seen from above, holes included."""
    xy = t[:, :, :2].astype(float)
    a, b = xy[:, 1] - xy[:, 0], xy[:, 2] - xy[:, 0]
    return shapely.union_all(shapely.polygons(xy[a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0] > 1e-7]))


def rotate(p, quarters):
    """Rotation about Z in quarter turns: exact numbers."""
    c, s = [(1, 0), (0, 1), (-1, 0), (0, -1)][quarters]
    return p @ np.array([[c, s], [-s, c]], float)


# ---------------------------------------------------------------- profiles
def system_profile(kind, name, _index={}):
    """System profile with the whole 'inherits' chain already resolved."""
    if not _index:
        for f in (f for d in ("OrcaFilamentLibrary", "Elegoo") for f in glob.glob(f"{SYSTEM}/{d}/**/*.json", recursive=True)):
            with open(f, encoding="utf-8") as h:
                d = json.load(h)
            _index[d.get("type"), d.get("name")] = d
    d = _index[kind, name]
    return {**(system_profile(kind, d["inherits"]) if d.get("inherits") else {}), **d}


def settings():
    skip = {"type", "name", "inherits", "from", "instantiation", "setting_id", "filament_id", "compatible_printers",
            "compatible_prints", "compatible_printers_condition", "compatible_prints_condition", "renamed_from", "description"}
    m, p = system_profile("machine", MACHINE), system_profile("process", PROCESS)
    fil = [{**system_profile("filament", n), **{k: [v] for k, v in PETG.items()}} for n, _ in FILAMENTS.values()]
    n = len(fil)
    c = {k: v for k, v in {**m, **p, **OVERRIDES}.items() if k not in skip}
    for k in sorted(set().union(*fil) - skip):
        c[k] = [v[0] if isinstance(v := f[k], list) else v for f in fil]
    c.update({
        "name": "project_settings", "from": "project", "version": "1.5.3.5",
        "printer_settings_id": MACHINE, "print_settings_id": PROCESS, "filament_settings_id": [x for x, _ in FILAMENTS.values()],
        "filament_ids": [f.get("filament_id", "") for f in fil], "filament_colour": [x for _, x in FILAMENTS.values()],
        "filament_self_index": [str(i + 1) for i in range(n)], "filament_map": ["1"] * n,
        "filament_extruder_variant": ["Direct Drive Standard"] * n,
        "print_compatible_printers": [MACHINE], "inherits_group": [""] * (n + 2),
        "different_settings_to_system": [";".join(sorted(OVERRIDES))] + [";".join(sorted(PETG))] * n + [""],
        "curr_bed_type": "Textured PEI Plate", "flush_multiplier": ["1"], "flush_volumes_vector": ["140"] * 2 * n,
        "flush_volumes_matrix": ["0" if i == j else "280" for i in range(n) for j in range(n)]})
    assert c["layer_height"] == "0.2" and c["enable_support"] == "0", "the system profile has changed"
    return {k: v for k, v in c.items() if not re.match("print_?host", k)}


def area(c):
    """(x side, y side, excluded area) from the printer profile."""
    points = lambda k: np.array([[float(x) for x in s.split("x")] for s in c[k]])
    a = points("printable_area")
    assert (a.min(0) == 0).all()
    return a[:, 0].max(), a[:, 1].max(), points("bed_exclude_area")


def silhouette(name, quarters, _cache={}):
    """Vertices of the convex hull, brim included, with the part centered on its bounding box."""
    if name not in _cache:
        v = np.unique(read_stl(name)[:, :, :2].reshape(-1, 2), axis=0).astype(float)
        v -= (v.min(0) + v.max(0)) / 2
        _cache[name] = np.array(MultiPoint(v).convex_hull.buffer(BRIM.get(name, 0)).exterior.coords)
    return rotate(_cache[name], quarters)
