"""Scelte di stampa, profili di sistema, lettura e sagome degli STL. Non si lancia da solo: lo usano piatti.py, affetta.py e distinta.py."""
import glob
import json
import os
import re

import numpy as np
import shapely
from shapely.geometry import MultiPoint

from comuni import PROVE, SCATOLA, STL

USCITA = os.path.join(SCATOLA, "stampa", "h-buddy_piatti.3mf")
IMMAGINE = os.path.join(SCATOLA, "stampa", "anteprima_piatti.png")
SISTEMA = os.path.expanduser(os.environ.get("PROFILI_ELEGOO", "~/.config/ElegooSlicer/system"))
MACCHINA, PROCESSO = "Elegoo Centauri Carbon 2 0.4 nozzle", "0.20mm Standard @Elegoo CC2 0.4 nozzle"
STOFFA, SCURO, BIANCO, LUCE = 1, 2, 3, 4      # numero del filamento
FILAMENTI = {STOFFA: ("Elegoo PETG @ECC2", "#8A8D91"), SCURO: ("Elegoo PETG @ECC2", "#2B2D31"),
             BIANCO: ("Elegoo PETG @ECC2", "#FFFFFF"), LUCE: ("Elegoo PETG Translucent @ECC2", "#DCEBF2")}
COLORI = {STOFFA: "grigio come la stoffa", SCURO: "scuro", BIANCO: "bianco", LUCE: "naturale o trasparente"}
# impostazioni comuni di progetto.md, diverse dal profilo di sistema; pieno, bordo e supporti cambiano pezzo per pezzo
MODIFICHE = {"wall_loops": "4", "top_shell_layers": "5", "bottom_shell_layers": "5", "wall_generator": "arachne", "sparse_infill_density": "20%", "brim_type": "no_brim",
             "support_type": "normal(auto)", "support_on_build_plate_only": "1", "support_threshold_angle": "40"}
PETG = {"nozzle_temperature": "245", "nozzle_temperature_initial_layer": "245", "textured_plate_temp": "75", "textured_plate_temp_initial_layer": "75", "hot_plate_temp": "75",
        "hot_plate_temp_initial_layer": "75", "fan_min_speed": "30", "fan_max_speed": "50", "overhang_fan_speed": "60"}
MARGINE = 5.0
SCURI = ["base", "anello_basso", "fondo", "anello_alto"]
PASSO = 1.2                                   # distanza tra i piatti nello slicer, in larghezze di piatto


def _p(quanti, fil, pieno, supporti=False, brim=0.0, file=None):
    return dict(quanti=quanti, filamento=fil, pieno=pieno, supporti=supporti, brim=brim, file=file)


STAMPATI = {  # quantita', filamento, pieno %, supporti, bordo di adesione mm: tabella «Pezzi» di progetto.md
    "cupola": _p(1, STOFFA, 20, brim=4.0), "cappuccio": _p(4, STOFFA, 20, brim=4.0, file="cappuccio_x4"),
    "anello_alto": _p(1, SCURO, 100), "anello_basso": _p(1, SCURO, 100), "base": _p(1, SCURO, 100), "fondo": _p(1, SCURO, 100),
    "disco": _p(1, BIANCO, 20), "tasto": _p(1, BIANCO, 20), "anello_luce": _p(1, LUCE, 100),
    "camera_davanti_sinistra": _p(1, SCURO, 100, True), "camera_davanti_destra": _p(1, SCURO, 100, True),
    "camera_dietro_sinistra": _p(1, SCURO, 100), "camera_dietro_destra": _p(1, SCURO, 100), "condotto": _p(2, SCURO, 100, True, file="condotto_x2"),
}
PROVA = {n: _p(1, SCURO, 100) for n in ("prova_cupola", "prova_anello_basso", "prova_base", "prova_fondo", "prova_anello_alto", "prova_disco", "prova_microfono",
                                        "prova_giunto_linguetta", "prova_giunto_gola", "prova_tenuta_a", "prova_tenuta_b")}
PROVA["cappuccio_x1"] = _p(1, SCURO, 20, brim=4.0)
TUTTI = STAMPATI | PROVA
BRIM = {n: d["brim"] for n, d in TUTTI.items() if d["brim"]}


def file_stl(nome):
    return os.path.join(PROVE if nome in PROVA else STL, (TUTTI[nome]["file"] or nome) + ".stl")


def leggi_stl(nome):
    with open(file_stl(nome), "rb") as f:
        f.seek(80)
        n = int.from_bytes(f.read(4), "little")
        d = np.fromfile(f, np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]), n)
    return d["v"] + 0.0                       # il + 0.0 toglie i "meno zero"


def ombra(t):
    """Impronta vera vista dall'alto, fori compresi."""
    xy = t[:, :, :2].astype(float)
    a, b = xy[:, 1] - xy[:, 0], xy[:, 2] - xy[:, 0]
    return shapely.union_all(shapely.polygons(xy[a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0] > 1e-7]))


def gira(p, quarti):
    """Rotazione attorno a Z di quarti di giro: numeri esatti."""
    c, s = [(1, 0), (0, 1), (-1, 0), (0, -1)][quarti]
    return p @ np.array([[c, s], [-s, c]], float)


# ---------------------------------------------------------------- profili
def profilo(tipo, nome, _indice={}):
    """Profilo di sistema con tutta la catena 'inherits' gia' risolta."""
    if not _indice:
        for f in (f for d in ("OrcaFilamentLibrary", "Elegoo") for f in glob.glob(f"{SISTEMA}/{d}/**/*.json", recursive=True)):
            with open(f, encoding="utf-8") as h:
                d = json.load(h)
            _indice[d.get("type"), d.get("name")] = d
    d = _indice[tipo, nome]
    return {**(profilo(tipo, d["inherits"]) if d.get("inherits") else {}), **d}


def impostazioni():
    via = {"type", "name", "inherits", "from", "instantiation", "setting_id", "filament_id", "compatible_printers",
           "compatible_prints", "compatible_printers_condition", "compatible_prints_condition", "renamed_from", "description"}
    m, p = profilo("machine", MACCHINA), profilo("process", PROCESSO)
    fil = [{**profilo("filament", n), **{k: [v] for k, v in PETG.items()}} for n, _ in FILAMENTI.values()]
    n = len(fil)
    c = {k: v for k, v in {**m, **p, **MODIFICHE}.items() if k not in via}
    for k in sorted(set().union(*fil) - via):
        c[k] = [v[0] if isinstance(v := f[k], list) else v for f in fil]
    c.update({
        "name": "project_settings", "from": "project", "version": "1.5.3.5",
        "printer_settings_id": MACCHINA, "print_settings_id": PROCESSO, "filament_settings_id": [x for x, _ in FILAMENTI.values()],
        "filament_ids": [f.get("filament_id", "") for f in fil], "filament_colour": [x for _, x in FILAMENTI.values()],
        "filament_self_index": [str(i + 1) for i in range(n)], "filament_map": ["1"] * n,
        "filament_extruder_variant": ["Direct Drive Standard"] * n,
        "print_compatible_printers": [MACCHINA], "inherits_group": [""] * (n + 2),
        "different_settings_to_system": [";".join(sorted(MODIFICHE))] + [";".join(sorted(PETG))] * n + [""],
        "curr_bed_type": "Textured PEI Plate", "flush_multiplier": ["1"], "flush_volumes_vector": ["140"] * 2 * n,
        "flush_volumes_matrix": ["0" if i == j else "280" for i in range(n) for j in range(n)]})
    assert c["layer_height"] == "0.2" and c["enable_support"] == "0", "il profilo di sistema e' cambiato"
    return {k: v for k, v in c.items() if not re.match("print_?host", k)}


def area(c):
    """(lato x, lato y, zona vietata) dal profilo della stampante."""
    punti = lambda k: np.array([[float(x) for x in s.split("x")] for s in c[k]])
    a = punti("printable_area")
    assert (a.min(0) == 0).all()
    return a[:, 0].max(), a[:, 1].max(), punti("bed_exclude_area")


def sagoma(nome, quarti, _cache={}):
    """Vertici dell'inviluppo convesso, brim compreso, con il pezzo centrato sul suo riquadro."""
    if nome not in _cache:
        v = np.unique(leggi_stl(nome)[:, :, :2].reshape(-1, 2), axis=0).astype(float)
        v -= (v.min(0) + v.max(0)) / 2
        _cache[nome] = np.array(MultiPoint(v).convex_hull.buffer(BRIM.get(nome, 0)).exterior.coords)
    return gira(_cache[nome], quarti)
