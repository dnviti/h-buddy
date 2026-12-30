"""The S31 firmware and components.json must say the same thing: pins, microphone positions, lines, axes towards ESP-SR.

Runs before every S31 build and with "./hb test". The firmware values are read by compiling board.h, not by searching the text.
"""
import json
import math
from pathlib import Path
import re
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent.parent
PRINTER = r"""
#include <cstdio>
#include <iterator>
#include "axes.h"
int main() {
    printf("{\"gpio\":{\"PDM_CLK\":%d,\"MIC_A\":%d,\"MIC_B\":%d,\"BCLK\":%d,\"WS\":%d,\"AMP_DIN\":%d,\"BUTTON\":%d,\"LED\":%d},\"microphones\":[",
           pins::PDM_CLK, pins::MIC_SD_A, pins::MIC_SD_B, pins::AUDIO_BCLK, pins::AUDIO_WS, pins::AMP_DIN, pins::BUTTON, pins::LED);
    for (size_t i = 0; i < std::size(geometry::MICROPHONES_MM); i++)
        printf("%s{\"mm\":[%f,%f],\"espsr\":[%f,%f,%f]}", i ? "," : "", geometry::MICROPHONES_MM[i][0], geometry::MICROPHONES_MM[i][1],
               axes::espsr(i).x, axes::espsr(i).y, axes::espsr(i).z);
    printf("],\"direction\":[");
    for (int g = 0; g < 360; g++) printf("%s%f", g ? "," : "", axes::direction(g));
    puts("]}");
}
"""
EXPECTED = {"front": 0, "right": 90, "back": 180, "left": -90}  # degrees in the page


def firmware(board: str) -> dict:
    with tempfile.TemporaryDirectory() as t:
        subprocess.run(["g++", "-std=c++20", "-x", "c++", "-", f"-I{HERE}/components/common/include", f"-I{HERE}/boards/{board}", "-o", f"{t}/s"],
                       input=PRINTER, text=True, check=True)
        return json.loads(subprocess.run([f"{t}/s"], capture_output=True, text=True, check=True).stdout)


def errors(circuit: dict, fw: dict, slots: list[int]) -> list[str]:
    e = [f"GPIO {n}: components.json {circuit['circuit']['gpio'].get(n)}, firmware {v}"
         for n, v in fw["gpio"].items() if circuit["circuit"]["gpio"].get(n) != v]
    positions = circuit["microphone"]["positions"]
    names = sorted(n for n in positions if re.fullmatch(r"M\d", n))
    if len(names) != len(fw["microphones"]):
        return [*e, f"microphones: components.json {len(names)}, firmware {len(fw['microphones'])}"]
    expected = []
    for i, n in enumerate(names):
        p, f = positions[n], fw["microphones"][i]
        if math.dist((p["x"], p["y"]), f["mm"]) > 0.01:
            e.append(f"{n}: components.json ({p['x']}, {p['y']}), firmware {f['mm']}")
        # The angle ESP-SR would give to a voice on the side of that microphone must come back as "front", "right"… in the page.
        x, y, z = f["espsr"]
        angle = round(math.degrees(math.atan2(y, x))) % 360
        if z or fw["direction"][angle] != EXPECTED[p["where"]]:
            e.append(f"{n} ({p['where']}): ESP-SR {angle} degrees, page {fw['direction'][angle]}")
        # On the same PDM line the one with SELECT at 3.3 V arrives first, then the one with it to ground.
        expected.append({"A": 0, "B": 2}[p["line"]] + {"VDD": 0, "GND": 1}[p["SELECT"]])
    if slots != expected:
        e.append(f"kSlot: from the circuit {expected}, firmware {slots}")
    return e


def mute_switch_leftovers(circuit: dict) -> list[str]:
    """The microphone switch no longer exists: no pins, no nets, no part."""
    e = [f"boards/{f.parent.name}/{f.name} still names a MUTE pin" for f in HERE.glob("boards/*/*.h") if re.search(r"\bMUTE\b", f.read_text())]
    e += [f"components.json, circuit/{part}: {n}" for part in ("gpio", "nets") for n in circuit["circuit"].get(part, {}) if "MUTE" in n.upper()]
    return e + [f"components.json: {n}" for n in circuit if "switch" in n.lower()]


def led_beyond_the_limit() -> list[str]:
    """The closed case cannot take the heat of the 12 LED ring beyond 50% (case/design.md, doubt 1)."""
    s = (HERE / "boards/s31_smd/board.h").read_text()
    m = re.search(r"BOARD_LED_MAX = (\d+);", s)
    return [] if m and int(m[1]) <= 50 else ["boards/s31_smd: BOARD_LED_MAX must stay within 50"]


def main() -> int:
    circuit = json.loads((HERE.parent / "prototype/components.json").read_text())
    source = (HERE / "components/voice/src/esp_audio_pdm.cpp").read_text()
    match = re.search(r"kSlot\[\w+\] = \{([\d, ]+)\}", source)
    slots = [int(x) for x in match[1].split(",")] if match else []
    found = [f"{s}: {e}" for s in ("s31", "s31_smd") for e in errors(circuit, firmware(s), slots)]
    found += mute_switch_leftovers(circuit) + led_beyond_the_limit()
    for use, where in (("axes::espsr(", "esp_afe.cpp"), ("axes::direction(", "esp_input_afe.cpp")):
        if use not in (HERE / "components/voice/src" / where).read_text():
            found.append(f"{where} does not use {use}…): the conversion of the axes would not be the one checked")
    for t in found:
        print("NOT CONSISTENT:", t, file=sys.stderr)
    if not found:
        print("S31 firmware and components.json consistent: 8 pins, 4 microphones, ESP-SR axes, no switch")
    return bool(found)


if __name__ == "__main__":
    sys.exit(main())
