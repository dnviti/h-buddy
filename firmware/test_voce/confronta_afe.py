"""Confronta le due elaborazioni di ESP-SR sulla scheda S31, senza microfoni: scene simulate dal PC.

Serve il firmware con CONFIG_VOCE_PROVA. Uso: ven/bin/python confronta_afe.py <cartella di lavoro> <indirizzo della scheda>
Con «simula» al posto dell'indirizzo prepara le scene e misura i microfoni grezzi: è il punto di partenza.

Quando un modo non sta nel tempo reale lo dice la riga finale: «dai» o «prendi» oltre l'85% di un core.

Stanza 4,2 x 3,6 x 2,7 m con pareti che riflettono, quattro microfoni e due casse alle posizioni del progetto, casse un po' distorte.
Per ogni scena si guarda se la parola scatta (stesso modello della scheda) e quanta eco resta quando nessuno parla.
"""

import socket
import struct
import sys
import threading
from pathlib import Path

import numpy as np
from confronta import LAVORO, leggi, scheda

F = 16000
STANZA = np.array([4.2, 3.6, 2.7])
RIFLESSO = 0.86  # ampiezza dopo ogni rimbalzo
CENTRO = np.array([2.0, 0.7, 0.9])
MICROFONI = CENTRO + np.array([[-35, 0, 0], [35, 0, 0], [0, -35, 0], [0, 35, 0]]) / 1000
CASSE = CENTRO + np.array([[-70, 0, -90], [70, 0, -90]]) / 1000  # stima: da rifare con le quote della scatola
SOGLIA = {"okay_nabu": 217}


def risposta(sorgente: np.ndarray, microfono: np.ndarray, n: int = 6000) -> np.ndarray:
    """Risposta della stanza con le sorgenti immagine."""
    h = np.zeros(n)
    i = np.arange(-8, 9)
    for p in np.ndindex(2, 2, 2):
        assi, rimbalzi = [], []
        for a in range(3):
            assi.append((1 - 2 * p[a]) * sorgente[a] + 2 * i * STANZA[a] - microfono[a])
            rimbalzi.append(np.abs(i - p[a]) + np.abs(i))
        d = np.sqrt(assi[0][:, None, None] ** 2 + assi[1][None, :, None] ** 2 + assi[2][None, None, :] ** 2)
        g = RIFLESSO ** (rimbalzi[0][:, None, None] + rimbalzi[1][None, :, None] + rimbalzi[2][None, None, :]) / d
        t = d / 343 * F
        dentro = t < n - 20
        t, g = t[dentro], g[dentro]
        intero = t.astype(int)
        for k in range(-7, 9):
            peso = np.sinc(k - (t - intero)) * np.cos(np.pi * (k - (t - intero)) / 18) ** 2
            buoni = intero + k >= 0
            np.add.at(h, (intero + k)[buoni], (g * peso)[buoni])
    return h


def filtra(x: np.ndarray, h: np.ndarray) -> np.ndarray:
    n = len(x) + len(h)
    return np.fft.irfft(np.fft.rfft(x, n) * np.fft.rfft(h, n), n)[: len(x)]


def forza(x: np.ndarray) -> float:
    return float(np.sqrt(np.sort(x**2)[-8000:].mean()))


def musica(n: int, caso: np.random.Generator) -> np.ndarray:
    """Accordi, melodia e batteria, mono: sull'S31 le due casse suonano la stessa cosa."""
    x = np.zeros(n + F)
    battito = F // 2
    t = np.arange(battito * 4) / F
    for b in range(0, n, battito):
        k = b // battito
        if k % 4 == 0:
            f = 110 * 2 ** (caso.choice([0, 5, 7, 9]) / 12)
            for d in (0, 4, 7, 12):
                for h in range(1, 9):
                    nota = np.sin(2 * np.pi * f * 2 ** (d / 12) * h * t) / h**1.2 * np.exp(-0.6 * t) * 0.25
                    x[b : b + len(nota)] += nota[: len(x) - b]
        f = 440 * 2 ** (caso.choice([0, 2, 4, 7, 9]) / 12)
        x[b : b + battito] += sum(np.sin(2 * np.pi * f * h * t[:battito]) / h for h in range(1, 7)) * np.exp(-4 * t[:battito]) * 0.35
        colpo = np.sin(2 * np.pi * 60 * t[:4000]) * np.exp(-12 * t[:4000]) if k % 2 == 0 else caso.normal(size=4000) * np.exp(-25 * t[:4000]) * 0.8
        x[b : b + 4000] += colpo
    return x[:n] / np.abs(x[:n]).max() * 0.7


def scena(parola: np.ndarray, gradi: float, eco_db: float | None, tv_db: float | None, caso: np.random.Generator) -> np.ndarray:
    """Cinque canali: quattro microfoni e il riferimento. Otto secondi per far imparare il filtro, poi la parola."""
    n = 8 * F + len(parola) + F
    voce = np.zeros(n)
    voce[8 * F : 8 * F + len(parola)] = parola / forza(parola)

    def da(g: float, metri: float) -> np.ndarray:
        a = np.radians(g)
        return CENTRO + np.array([np.sin(a) * metri, np.cos(a) * metri, 0.5])

    m = np.stack([filtra(voce, risposta(da(gradi, 1.8), q)) for q in MICROFONI])
    livello = forza(m[0])
    rif = np.zeros(n)
    if eco_db is not None:
        rif = musica(n, caso)
        cassa = rif + 0.05 * rif**2 + 0.05 * rif**3
        eco = np.stack([sum(filtra(cassa, risposta(c, q)) for c in CASSE) for q in MICROFONI])
        m += eco * livello / eco[0].std() * 10 ** (eco_db / 20)
    if tv_db is not None:
        parlato = np.concatenate([leggi(LAVORO / f"frase{i}.wav") for i in range(4)]).astype(float)
        tv = np.resize(np.roll(parlato, caso.integers(len(parlato))), n)
        t = np.stack([filtra(tv, risposta(da(gradi + 110, 1.5), q)) for q in MICROFONI])
        m += t * livello / forza(t[0]) * 10 ** (tv_db / 20)
    m *= 10 ** (-48 / 20) / livello  # voce a -48 dB, come dai microfoni del progetto
    m += caso.normal(0, 10 ** (-85 / 20), m.shape)
    tutto = np.concatenate([m, rif[None]])
    return np.clip(np.round(tutto * 32768), -32768, 32767).astype("<i2")


def passa(indirizzo: str, quale: int, x: np.ndarray) -> tuple[list[np.ndarray], str]:
    """Manda la scena alla scheda e riceve le voci separate più quella unica."""
    vie: list[list[np.ndarray]] = []
    with socket.create_connection((indirizzo, 5006), timeout=30) as s:
        f = s.makefile("rwb")
        f.write(b"AFE" + bytes([quale]) + struct.pack("<I", x.shape[1]))
        invio = threading.Thread(target=lambda: (f.write(x.T.tobytes()), f.flush()), daemon=True)
        invio.start()
        while (quante := struct.unpack("<I", f.read(4))[0]) != 0:
            n = struct.unpack("<I", f.read(4))[0]
            while len(vie) < quante:
                vie.append([])
            for v in range(quante):
                vie[v].append(np.frombuffer(f.read(2 * n), "<i2"))
        riga = f.readline().decode().strip()
        invio.join(5)
    return [np.concatenate(v) for v in vie], riga


def punteggio(y: np.ndarray, guadagno: float) -> tuple[bool, float]:
    _, p = scheda("okay_nabu", SOGLIA["okay_nabu"], np.clip(y * guadagno, -32768, 32767).astype(np.int16))
    dopo = p[p[:, 0] >= 750]
    return bool(dopo[:, 3].any()), float(dopo[:, 1].max() / 255)


def main() -> int:
    indirizzo = sys.argv[2]
    modi = {"microfono 1": 0} if indirizzo == "simula" else {"microfono 1": 0, "separate, 4": 2 + 64, "separate, 3": 2 + 48, "separate, 2": 2 + 32, "lontana, 4": 1 + 64, "lontana, 3": 1 + 48}
    scene = {
        "silenzio": (None, None), "musica uguale": (0.0, None), "musica +10 dB": (10.0, None), "musica +20 dB": (20.0, None),
        "televisione -6 dB": (None, -6.0), "televisione uguale": (None, 0.0), "musica +10 e tv -6": (10.0, -6.0),
    }
    # Nel primo campione la parola è in fondo, negli altri all'inizio.
    parole = [leggi(LAVORO / f"riferimento/tests/okay_nabu/{i}.wav").astype(float)[t] for i, t in ((1, slice(-40000, None)), (2, slice(40000)), (3, slice(40000)))]
    tempi: dict[str, str] = {}
    print(f"{'scena':<22}" + "".join(f"{m:>30}" for m in modi))
    for nome, (eco, tv) in scene.items():
        colonne = {m: [] for m in modi}
        for i, parola in enumerate(parole):
            for gradi in (-50, 0, 40):
                x = scena(parola, gradi, eco, tv, np.random.default_rng(10 * i + 1))
                for modo, quale in modi.items():
                    if quale == 0:
                        vie = [x[0]]
                    else:
                        vie, tempi[modo] = passa(indirizzo, quale, x)
                        vie = vie[:-1]
                    p = [punteggio(v, 8.0) for v in vie]
                    fermo = slice(5 * F, int(7.5 * F))
                    prima, dopo = x[0][fermo].astype(float).std(), min(v[fermo].astype(float).std() for v in vie)
                    colonne[modo].append((any(a for a, _ in p), max(b for _, b in p), 20 * np.log10(prima / max(dopo, 0.5))))
        riga = f"{nome:<22}"
        for v in colonne.values():
            c = np.array(v, float)
            riga += f"{int(c[:, 0].sum()):>5}/{len(c)} punti {c[:, 1].mean():.2f} eco {-c[:, 2].mean():>5.1f} dB"
        print(riga, flush=True)
    for modo, riga in tempi.items():
        print(f"{modo}: {riga}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
