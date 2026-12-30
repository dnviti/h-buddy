"""Confronta il codice della scheda con il riferimento Python (pymicro-wakeword + TensorFlow Lite).

Caratteristiche: prima della riduzione a 8 bit devono essere identiche, dopo al massimo un gradino di
arrotondamento (la scheda usa la formula intera di ESPHome). Punteggi: differenza media sotto 0,01 e stesse decisioni.
"""

import subprocess
import sys
import wave
from pathlib import Path

import numpy as np

LAVORO = Path(sys.argv[1])
sys.path.insert(0, str(LAVORO / "riferimento"))
from pymicro_wakeword import MicroWakeWord, MicroWakeWordFeatures  # noqa: E402

MODELLI = Path(__file__).parent / "../components/voce/modelli"
LIBRERIA = LAVORO / "riferimento/lib/linux_amd64/libtensorflowlite_c.so"
PAROLE = {"okay_nabu": 217, "hey_jarvis": 247}
FRASI = [
    "Okay, adesso andiamo a mangiare la pasta con i nonni.",
    "Che ore sono? Accendi la luce della cucina, per favore.",
    "Oggi il tempo è nuvoloso, domani tornerà il sole su tutta la Lombardia.",
    "Ho comprato il pane, il latte e due chili di arance al mercato.",
]


def leggi(percorso: Path) -> np.ndarray:
    with wave.open(str(percorso)) as w:
        dati = np.frombuffer(w.readframes(w.getnframes()), np.int16)
        assert w.getframerate() in (16000, 22050) and w.getnchannels() == 1
        if w.getframerate() == 16000:
            return dati
        t = np.arange(int(len(dati) * 16000 / 22050)) * 22050 / 16000
        return np.interp(t, np.arange(len(dati)), dati).astype(np.int16)


def campioni() -> list[tuple[str, np.ndarray]]:
    casuale = np.random.default_rng(1)
    zitto = casuale.normal(0, 8, 24000)  # il modello tace nel primo secondo
    uscita = []
    for f in sorted((LAVORO / "riferimento/tests").glob("*/*.wav")):
        uscita.append((f"{f.parent.name}/{f.stem}", np.concatenate([zitto, leggi(f), zitto])))
    for i, frase in enumerate(FRASI):
        f = LAVORO / f"frase{i}.wav"
        subprocess.run(["espeak-ng", "-v", "it", "-s", "150", "-w", f, frase], check=True)
        uscita.append((f"italiano/{i}", np.concatenate([zitto, leggi(f), zitto])))
    uscita.append(("rumore", casuale.normal(0, 2000, 80000)))
    return [(n, np.clip(a, -32768, 32767).astype(np.int16)) for n, a in uscita]


def riferimento(modello: Path, audio: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    m = MicroWakeWord(
        "x", wake_word="x", tflite_model=modello, probability_cutoff=0.5, sliding_window_size=5,
        trained_languages=[], libtensorflowlite_c_path=LIBRERIA,
    )
    grezze, righe, punti = [], [], []
    for r in MicroWakeWordFeatures().process_streaming(audio.tobytes()):
        grezze.append(np.round(r.reshape(-1) / 0.0390625).astype(int))
        righe.append(np.round(r.reshape(-1) / m.input_scale + m.input_zero_point))
        m.process_streaming_prob(r)
        if len(m._features) == 0:
            ultime = list(m._probabilities)
            punti.append(sum(ultime) / 5)
    return np.array(grezze), np.array(righe), np.array(punti)


def scheda(nome: str, soglia: int, audio: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    pcm, car = LAVORO / "prova.pcm", LAVORO / "prova.bin"
    audio.tofile(pcm)
    r = subprocess.run(
        [LAVORO / "obj/punteggi", MODELLI / f"{nome}.tflite", str(soglia), MODELLI / "voce_umana.tflite", pcm, car],
        check=True, capture_output=True, text=True,
    )
    return np.fromfile(car, np.int8).reshape(-1, 40), np.array([x.split() for x in r.stdout.splitlines()], int)


def main() -> int:
    errori = 0
    giusti = sbagliati = 0
    for nome, soglia in PAROLE.items():
        print(f"{nome:<28}{'righe diverse':>14}{'diff. max':>11}{'media':>8}{'massimo':>9}  scatta")
        for etichetta, audio in campioni():
            righe, punti = scheda(nome, soglia, audio)
            grezze, righe_rif, punti_rif = riferimento(MODELLI / f"{nome}.tflite", audio)
            _, _, voce_rif = riferimento(MODELLI / "voce_umana.tflite", audio)
            intere = np.clip((grezze * 256 + 333) // 666 - 128, -128, 127)
            diverse = int((righe != intere).any(axis=1).sum())
            gradino = int(np.abs(righe - righe_rif).max())
            scarto = np.abs(punti[:, 1] / 255 - punti_rif)
            scarto_voce = np.abs(punti[:, 2] / 255 - voce_rif)
            scatta = bool(punti[:, 3].any())
            atteso = etichetta.startswith(nome + "/")
            bene = (
                diverse == 0 and gradino <= 1 and scarto.mean() < 0.01 and scarto_voce.mean() < 0.01
                and scatta == bool((punti_rif[34:] > soglia / 255).any()) and scatta == atteso
            )
            giusti += bene and atteso
            sbagliati += scatta and not atteso
            errori += not bene
            print(f"  {etichetta:<26}{diverse:>14}{max(scarto.max(), scarto_voce.max()):>11.3f}{scarto.mean():>8.4f}"
                  f"{punti[:, 1].max() / 255:>9.2f}  {'sì' if scatta else 'no'}{'' if bene else '   <-- ERRORE'}")
    print(f"parole riconosciute {giusti}, falsi {sbagliati}, errori {errori}")
    return errori > 0


if __name__ == "__main__":
    raise SystemExit(main())
