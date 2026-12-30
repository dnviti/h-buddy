"""Symbols and footprints that KiCad does not have, or that are needed with a 3D model: everything ends up in library/."""
import json
import os
import re

import common as c

PINS = {int(k): v[0] for k, v in json.load(open(os.path.join(c.HERE, "checks/sources/module_wroom1_pins.json"), encoding="utf-8"))["pins"].items()}
MODULE = "ESP32-S31-WROOM-1"
DS = "https://documentation.espressif.com/esp32-s31-wroom-1_wroom-1u_datasheet_en.pdf"


def symbols():
    # Module: the 41 edge pins on the left/right in datasheet order, the 20 under the belly at the end.
    p = [("power_in", 0, 48.26, 270, "3V3", "2", False), ("power_in", 0, -55.88, 90, "GND", "1", False),
         ("passive", 0, -55.88, 90, "GND", "40", True), ("passive", 0, -55.88, 90, "GND", "41", True)]
    left = [3, 27, 26, 21, 22, 37, 36, None, 13, 14, 54, 55, None, 33, 30, 28, 56, 31, 32, 23, None, 5, 9]
    right = [n for n in range(1, 62) if n not in left + [1, 2, 40, 41]]
    for i, n in enumerate(left):
        if n:
            p.append(("input" if n == 3 else "bidirectional", -17.78, 40.64 - 2.54 * i, 0, PINS[n], str(n), False))
    for i, n in enumerate(right):
        p.append(("bidirectional", 17.78, 40.64 - 2.54 * i, 180, PINS[n], str(n), False))
    blocks = [c.box_symbol(MODULE, "U", f"h-buddy:{MODULE}", DS, "Wi-Fi 6 + Bluetooth module, PCB antenna, 16 MB flash, 16 MB PSRAM", p, 15.24, 45.72, -53.34)]
    blocks.append(c.box_symbol("IM73D122V01", "MK", "h-buddy:Infineon_PG-LLGA-5", "https://www.infineon.com/part/IM73D122", "PDM MEMS microphone, 73 dB(A), bottom port", [
        ("tri_state", 10.16, 2.54, 180, "DATA", "1", False), ("power_in", 0, 7.62, 270, "VDD", "2", False), ("input", -10.16, 2.54, 0, "CLOCK", "3", False),
        ("input", -10.16, -2.54, 0, "SELECT", "4", False), ("power_in", 0, -7.62, 90, "GND", "5", False)], 7.62, 5.08, -5.08))
    blocks.append(c.box_symbol("TPS2553DBV", "U", "Package_TO_SOT_SMD:SOT-23-6", "https://www.ti.com/lit/ds/symlink/tps2553.pdf", "Current-limited power switch with reverse blocking", [
        ("power_in", -12.7, 5.08, 0, "IN", "1", False), ("power_in", 0, -10.16, 90, "GND", "2", False), ("input", -12.7, 0, 0, "EN", "3", False),
        ("open_collector", 12.7, 0, 180, "~{FAULT}", "4", False), ("passive", 12.7, -5.08, 180, "ILIM", "5", False), ("power_out", 12.7, 5.08, 180, "OUT", "6", False)], 10.16, 7.62, -7.62))
    amp = c._block(open(f"{c.KSYM}/Audio.kicad_sym", encoding="utf-8").read(), "MAX98357A")
    blocks.append(amp.replace("(pin unspecified line", "(pin passive line"))      # the centre pad goes to ground: clean ERC
    with open(c.SYMBOLS, "w", encoding="utf-8") as f:
        f.write('(kicad_symbol_lib\n\t(version 20241209)\n\t(generator "generate_py")\n\t(generator_version "10.0")\n' + "\n".join(blocks) + "\n)\n")


def _model(name, off=(0, 0, 0), rot=(0, 0, 0)):
    return (f'\t(model "${{KIPRJMOD}}/../library/models/{name}.step"\n\t\t(offset (xyz {off[0]} {off[1]} {off[2]}))\n'
            f'\t\t(scale (xyz 1 1 1))\n\t\t(rotate (xyz {rot[0]} {rot[1]} {rot[2]}))\n\t)\n)\n')


def _copy(lib, name, new_name, model=None):
    t = open(f"{c.KFP}/{lib}.pretty/{name}.kicad_mod", encoding="utf-8").read().replace(f'(footprint "{name}"', f'(footprint "{new_name}"', 1)
    if model:
        t = re.sub(r'\t\(model "[\s\S]*\Z', "", t)
        t = t.rstrip()
        t = (t[:-1] if t.endswith("\n)") else t).rstrip() + "\n" + model
    return t


def _without_silkscreen(t):
    """The socket overhangs the board: its lines would fall outside."""
    return re.sub(r'\t\(fp_line(?:(?!\n\t\)).)*?\(layer "F\.SilkS"\)(?:(?!\n\t\)).)*?\n\t\)\n', "", t, flags=re.S)


def _split_paste(t):
    """Two strips of paste instead of four small squares: in between there is room for the ground vias under the chip."""
    t, n = re.subn(r'\t\(pad "" smd(?:(?!\n\t\)).)*?\(layers "F\.Paste"\)(?:(?!\n\t\)).)*?\n\t\)\n', "", t, flags=re.S)
    if n != 4:
        raise SystemExit("KiCad TQFN footprint has changed: paste windows not found")
    i = t.index("\t(model")
    return t[:i] + "".join(f'\t(pad "" smd rect (at 0 {y}) (size 1.1 0.34) (layers "F.Paste"))\n' for y in (-.42, .42)) + t[i:]


def _lines(layer, w, *p):
    return "".join(f'\t(fp_line (start {a[0]:.3f} {a[1]:.3f}) (end {b[0]:.3f} {b[1]:.3f}) (stroke (width {w}) (type solid)) (layer "{layer}"))\n' for a, b in zip(p, p[1:]))


def _header(name, descr, smd=True, ref_y=-14, val_y=14):
    e = "(effects (font (size 1 1) (thickness 0.15)))"
    return (f'(footprint "{name}"\n\t(version 20241229)\n\t(generator "generate_py")\n\t(layer "F.Cu")\n\t(descr "{descr}")\n'
            f'\t(property "Reference" "REF**" (at 0 {ref_y} 0) (layer "F.SilkS") {e})\n\t(property "Value" "{name}" (at 0 {val_y} 0) (layer "F.Fab") {e})\n'
            f'\t(attr smd)\n')


def _pad(n, x, y, w, h, extra="", layers='"F.Cu" "F.Paste" "F.Mask"', shape="rect"):
    return f'\t(pad "{n}" smd {shape} (at {x:.3f} {y:.3f}) (size {w} {h}) (layers {layers}){extra})\n'


def module():
    """Figure 11-1 of the datasheet. Origin at the centre of the module (18 × 25.5), antenna up."""
    Y = -12.75      # antenna edge
    t = _header(MODULE, "ESP32-S31-WROOM-1, 18 x 25.5 x 3.1 mm, datasheet v0.5 fig. 11-1", ref_y=-14, val_y=14.5)
    for i in range(14):
        t += _pad(1 + i, -8.75, Y + 7.49 + 1.27 * i, 1.5, .9)
        t += _pad(27 + i, 8.75, Y + 24.0 - 1.27 * i, 1.5, .9)
    for i in range(12):
        t += _pad(15 + i, -6.985 + 1.27 * i, Y + 25.25, .9, 1.5)
    cx, cy = -1.5, Y + 15.21
    for i in range(8):
        t += _pad(42 + i, cx + 2.8 - .8 * i, cy - 2.6, .4, .8)
    for i in range(6):
        t += _pad(50 + i, cx - 2.6, cy - 1.6 + .8 * i, .8, .4)
        t += _pad(56 + i, cx + 2.6, cy + 2.4 - .8 * i, .8, .4)
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            t += _pad(41, cx + 1.4 * i, cy + 1.4 * j, .9, .9)
    a, b = Y + 6, Y + 25.5
    t += _lines("F.Fab", .1, (-9, Y), (9, Y), (9, b), (-9, b), (-9, Y)) + _lines("F.Fab", .1, (-9, a), (9, a))
    t += _lines("F.SilkS", .12, (-9.12, b - .6), (-9.12, b + .12), (-7.7, b + .12))
    t += _lines("F.SilkS", .12, (9.12, b - .6), (9.12, b + .12), (7.7, b + .12))
    t += '\t(fp_circle (center -10.1 -5.26) (end -9.9 -5.26) (stroke (width 0.2) (type solid)) (fill solid) (layer "F.SilkS"))\n'
    t += _lines("F.CrtYd", .05, (-9.75, Y - .25), (9.75, Y - .25), (9.75, b + .75), (-9.75, b + .75), (-9.75, Y - .25))
    return t + ('\t(model "${KICAD10_3DMODEL_DIR}/RF_Module.3dshapes/ESP32-S3-WROOM-1.step"\n\t\t(offset (xyz 0 0 0))\n\t\t(scale (xyz 1 1 1))\n\t\t(rotate (xyz 0 0 0))\n\t)\n)\n')


def idc():
    """XFCN BH254VS-10P: pads 4.0 × 1.1 over 10.5 mm in all (drawing A1 of 19 July 2024)."""
    t = _copy("Connector_IDC", "IDC-Header_2x05_P2.54mm_Vertical_SMD", "IDC_BH254VS-10P")
    t = re.sub(r'\(at (-?)3\.8 ([-\d.]+)\)\n(\s*)\(size 5 1\.02\)', r'(at \g<1>3.25 \2)\n\3(size 4 1.1)', t)
    assert t.count("(size 4 1.1)") == 10
    t = re.sub(r"(-?)6\.8 (-?\d)", r"\g<1>5.5 \2", t)        # courtyard from the edge of the real pads
    return t


def footprints():
    os.makedirs(c.PRETTY, exist_ok=True)
    for f in os.listdir(c.PRETTY):
        os.remove(os.path.join(c.PRETTY, f))
    J = "Connector_JST", "JST_PH_S{0}B-PH-SM4-TB_1x0{0}-1MP_P2.00mm_Horizontal"
    done = {
        MODULE: module(),
        # hole 0.75 and not 0.80: this leaves 0.205 mm from the ring copper, the JLCPCB minimum is 0.2
        "Infineon_PG-LLGA-5": _copy("Sensor_Audio", "Infineon_PG-LLGA-5-2", "Infineon_PG-LLGA-5", _model("mic", (0, 0, 0), (0, 0, 270)))
        .replace("(size 0.8 0.8)", "(size 0.75 0.75)").replace("(drill 0.8)", "(drill 0.75)"),
        "IDC_BH254VS-10P": idc(),
        "USB_C_TYPE-C-31-M-12": _without_silkscreen(_copy("Connector_USB", "USB_C_Receptacle_HRO_TYPE-C-31-M-12", "USB_C_TYPE-C-31-M-12", _model("usbc", (0, -1.0, 0), (0, 0, 180)))),
        "Button_B3F-4000": _copy("Button_Switch_THT", "SW_SPST_Omron_B3F-40xx", "Button_B3F-4000", _model("button_12x12x4.3", (6.25, -2.5, 0))),
        "TQFN-16_MAX98357A": _split_paste(_copy("Package_DFN_QFN", "TQFN-16-1EP_3x3mm_P0.5mm_EP1.23x1.23mm", "TQFN-16_MAX98357A", _model("tqfn", (0, 0, 0), (0, 0, 90)))),
        "JST_PH_2": _copy(J[0], J[1].format(2), "JST_PH_2", _model("ph2", (1.0, -2.8, 0))),
        "Button_TS-1187A": _copy("Button_Switch_SMD", "SW_Push_1P1T_XKB_TS-1187A", "Button_TS-1187A", _model("ts1187")),
    }
    for n, t in done.items():
        open(os.path.join(c.PRETTY, f"{n}.kicad_mod"), "w", encoding="utf-8").write(t)


def build_all():
    symbols()
    footprints()
