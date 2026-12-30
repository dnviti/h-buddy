"""Il firmware S31 e componenti.json devono dire la stessa cosa: piedini, posti dei microfoni, linee, assi verso ESP-SR.

Gira prima di ogni build dell'S31 e con «./alto prove». I valori del firmware si leggono compilando scheda.h, non cercandoli nel testo.
"""
import json
import math
from pathlib import Path
import re
import subprocess
import sys
import tempfile

QUI = Path(__file__).resolve().parent.parent
STAMPA = r"""
#include <cstdio>
#include <iterator>
#include "assi.h"
int main() {
    printf("{\"gpio\":{\"PDM_CLK\":%d,\"MIC_A\":%d,\"MIC_B\":%d,\"BCLK\":%d,\"WS\":%d,\"AMP_DIN\":%d,\"TASTO\":%d,\"LUCE\":%d},\"microfoni\":[",
           piedini::PDM_CLK, piedini::MIC_SD_A, piedini::MIC_SD_B, piedini::AUDIO_BCLK, piedini::AUDIO_WS, piedini::AMP_DIN, piedini::TASTO, piedini::LUCE);
    for (size_t i = 0; i < std::size(geometria::MICROFONI_MM); i++)
        printf("%s{\"mm\":[%f,%f],\"espsr\":[%f,%f,%f]}", i ? "," : "", geometria::MICROFONI_MM[i][0], geometria::MICROFONI_MM[i][1],
               assi::espsr(i).x, assi::espsr(i).y, assi::espsr(i).z);
    printf("],\"direzione\":[");
    for (int g = 0; g < 360; g++) printf("%s%f", g ? "," : "", assi::direzione(g));
    puts("]}");
}
"""
ATTESA = {"davanti": 0, "destra": 90, "dietro": 180, "sinistra": -90}  # gradi nella pagina


def firmware(scheda: str) -> dict:
    with tempfile.TemporaryDirectory() as t:
        subprocess.run(["g++", "-std=c++20", "-x", "c++", "-", f"-I{QUI}/components/comune/include", f"-I{QUI}/schede/{scheda}", "-o", f"{t}/s"],
                       input=STAMPA, text=True, check=True)
        return json.loads(subprocess.run([f"{t}/s"], capture_output=True, text=True, check=True).stdout)


def errori(circuito: dict, fw: dict, posti: list[int]) -> list[str]:
    e = [f"GPIO {n}: componenti.json {circuito['circuito']['gpio'].get(n)}, firmware {v}"
         for n, v in fw["gpio"].items() if circuito["circuito"]["gpio"].get(n) != v]
    posizioni = circuito["microfono"]["posizioni"]
    nomi = sorted(n for n in posizioni if re.fullmatch(r"M\d", n))
    if len(nomi) != len(fw["microfoni"]):
        return [*e, f"microfoni: componenti.json {len(nomi)}, firmware {len(fw['microfoni'])}"]
    attesi = []
    for i, n in enumerate(nomi):
        p, f = posizioni[n], fw["microfoni"][i]
        if math.dist((p["x"], p["y"]), f["mm"]) > 0.01:
            e.append(f"{n}: componenti.json ({p['x']}, {p['y']}), firmware {f['mm']}")
        # L'angolo che ESP-SR darebbe a una voce dalla parte di quel microfono deve tornare «davanti», «destra»… nella pagina.
        x, y, z = f["espsr"]
        angolo = round(math.degrees(math.atan2(y, x))) % 360
        if z or fw["direzione"][angolo] != ATTESA[p["dove"]]:
            e.append(f"{n} ({p['dove']}): ESP-SR {angolo} gradi, pagina {fw['direzione'][angolo]}")
        # Sulla stessa linea PDM arriva prima chi ha SELECT a 3,3 V, poi chi l'ha a massa.
        attesi.append({"A": 0, "B": 2}[p["linea"]] + {"VDD": 0, "GND": 1}[p["SELECT"]])
    if posti != attesi:
        e.append(f"kPosto: dal circuito {attesi}, firmware {posti}")
    return e


def resti_del_muto(circuito: dict) -> list[str]:
    """L'interruttore dei microfoni non esiste più: né piedini, né reti, né pezzo."""
    e = [f"schede/{f.parent.name}/{f.name} nomina ancora un piedino MUTO" for f in QUI.glob("schede/*/*.h") if re.search(r"\bMUTO\b", f.read_text())]
    e += [f"componenti.json, circuito/{parte}: {n}" for parte in ("gpio", "reti") for n in circuito["circuito"].get(parte, {}) if "MUTO" in n.upper()]
    return e + [f"componenti.json: {n}" for n in circuito if "interruttore" in n.lower()]


def luce_oltre_il_limite() -> list[str]:
    """La scatola chiusa non regge il calore dell'anello di 12 luci oltre il 50% (scatola/progetto.md, dubbio 1)."""
    s = (QUI / "schede/s31_smd/scheda.h").read_text()
    m = re.search(r"SCHEDA_LUCE_MASSIMA = (\d+);", s)
    return [] if m and int(m[1]) <= 50 else ["schede/s31_smd: SCHEDA_LUCE_MASSIMA deve stare entro 50"]


def main() -> int:
    circuito = json.loads((QUI.parent / "prototipo/componenti.json").read_text())
    sorgente = (QUI / "components/voce/src/esp_audio_pdm.cpp").read_text()
    trovato = re.search(r"kPosto\[\w+\] = \{([\d, ]+)\}", sorgente)
    posti = [int(x) for x in trovato[1].split(",")] if trovato else []
    trovati = [f"{s}: {e}" for s in ("s31", "s31_smd") for e in errori(circuito, firmware(s), posti)]
    trovati += resti_del_muto(circuito) + luce_oltre_il_limite()
    for usa, dove in (("assi::espsr(", "esp_afe.cpp"), ("assi::direzione(", "esp_ingresso_afe.cpp")):
        if usa not in (QUI / "components/voce/src" / dove).read_text():
            trovati.append(f"{dove} non usa {usa}…): la conversione degli assi non sarebbe quella controllata")
    for t in trovati:
        print("NON COERENTE:", t, file=sys.stderr)
    if not trovati:
        print("firmware S31 e componenti.json coerenti: 8 piedini, 4 microfoni, assi ESP-SR, nessun interruttore")
    return bool(trovati)


if __name__ == "__main__":
    sys.exit(main())
