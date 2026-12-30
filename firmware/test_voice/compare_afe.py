"""Compares the two ESP-SR processing modes on the S31 board, without microphones: scenes simulated by the PC.

It needs firmware with CONFIG_VOICE_TEST. Usage: venv/bin/python compare_afe.py <work folder> <board address>
With "simulate" in place of the address it prepares the scenes and measures the raw microphones: it is the starting point.

When a mode does not keep up in real time the final line says so: "feed" or "fetch" above 85% of a core.

A 4.2 x 3.6 x 2.7 m room with reflecting walls, four microphones and two speakers at the design positions, speakers a little distorted.
For each scene it checks whether the wake word triggers (same model as the board) and how much echo remains when nobody speaks.
"""

import socket
import struct
import sys
import threading
from pathlib import Path

import numpy as np
from compare import WORK, board, read

F = 16000
ROOM = np.array([4.2, 3.6, 2.7])
REFLECTION = 0.86  # amplitude after each bounce
CENTRE = np.array([2.0, 0.7, 0.9])
MICS = CENTRE + np.array([[-35, 0, 0], [35, 0, 0], [0, -35, 0], [0, 35, 0]]) / 1000
SPEAKERS = CENTRE + np.array([[-70, 0, -90], [70, 0, -90]]) / 1000  # estimate: to be redone with the case dimensions
THRESHOLD = {"okay_nabu": 217}


def response(source: np.ndarray, mic: np.ndarray, n: int = 6000) -> np.ndarray:
    """Room response with image sources."""
    h = np.zeros(n)
    i = np.arange(-8, 9)
    for p in np.ndindex(2, 2, 2):
        axes, bounces = [], []
        for a in range(3):
            axes.append((1 - 2 * p[a]) * source[a] + 2 * i * ROOM[a] - mic[a])
            bounces.append(np.abs(i - p[a]) + np.abs(i))
        d = np.sqrt(axes[0][:, None, None] ** 2 + axes[1][None, :, None] ** 2 + axes[2][None, None, :] ** 2)
        g = REFLECTION ** (bounces[0][:, None, None] + bounces[1][None, :, None] + bounces[2][None, None, :]) / d
        t = d / 343 * F
        inside = t < n - 20
        t, g = t[inside], g[inside]
        whole = t.astype(int)
        for k in range(-7, 9):
            weight = np.sinc(k - (t - whole)) * np.cos(np.pi * (k - (t - whole)) / 18) ** 2
            good = whole + k >= 0
            np.add.at(h, (whole + k)[good], (g * weight)[good])
    return h


def convolve(x: np.ndarray, h: np.ndarray) -> np.ndarray:
    n = len(x) + len(h)
    return np.fft.irfft(np.fft.rfft(x, n) * np.fft.rfft(h, n), n)[: len(x)]


def strength(x: np.ndarray) -> float:
    return float(np.sqrt(np.sort(x**2)[-8000:].mean()))


def music(n: int, rng: np.random.Generator) -> np.ndarray:
    """Chords, melody and drums, mono: on the S31 the two speakers play the same thing."""
    x = np.zeros(n + F)
    beat = F // 2
    t = np.arange(beat * 4) / F
    for b in range(0, n, beat):
        k = b // beat
        if k % 4 == 0:
            f = 110 * 2 ** (rng.choice([0, 5, 7, 9]) / 12)
            for d in (0, 4, 7, 12):
                for h in range(1, 9):
                    note = np.sin(2 * np.pi * f * 2 ** (d / 12) * h * t) / h**1.2 * np.exp(-0.6 * t) * 0.25
                    x[b : b + len(note)] += note[: len(x) - b]
        f = 440 * 2 ** (rng.choice([0, 2, 4, 7, 9]) / 12)
        x[b : b + beat] += sum(np.sin(2 * np.pi * f * h * t[:beat]) / h for h in range(1, 7)) * np.exp(-4 * t[:beat]) * 0.35
        hit = np.sin(2 * np.pi * 60 * t[:4000]) * np.exp(-12 * t[:4000]) if k % 2 == 0 else rng.normal(size=4000) * np.exp(-25 * t[:4000]) * 0.8
        x[b : b + 4000] += hit
    return x[:n] / np.abs(x[:n]).max() * 0.7


def make_scene(word: np.ndarray, degrees: float, echo_db: float | None, tv_db: float | None, rng: np.random.Generator) -> np.ndarray:
    """Five channels: four microphones and the reference. Eight seconds to let the filter learn, then the wake word."""
    n = 8 * F + len(word) + F
    voice = np.zeros(n)
    voice[8 * F : 8 * F + len(word)] = word / strength(word)

    def at(g: float, metres: float) -> np.ndarray:
        a = np.radians(g)
        return CENTRE + np.array([np.sin(a) * metres, np.cos(a) * metres, 0.5])

    m = np.stack([convolve(voice, response(at(degrees, 1.8), q)) for q in MICS])
    level = strength(m[0])
    ref = np.zeros(n)
    if echo_db is not None:
        ref = music(n, rng)
        speaker = ref + 0.05 * ref**2 + 0.05 * ref**3
        echo = np.stack([sum(convolve(speaker, response(c, q)) for c in SPEAKERS) for q in MICS])
        m += echo * level / echo[0].std() * 10 ** (echo_db / 20)
    if tv_db is not None:
        speech = np.concatenate([read(WORK / f"sentence{i}.wav") for i in range(4)]).astype(float)
        tv = np.resize(np.roll(speech, rng.integers(len(speech))), n)
        t = np.stack([convolve(tv, response(at(degrees + 110, 1.5), q)) for q in MICS])
        m += t * level / strength(t[0]) * 10 ** (tv_db / 20)
    m *= 10 ** (-48 / 20) / level  # voice at -48 dB, as from the design microphones
    m += rng.normal(0, 10 ** (-85 / 20), m.shape)
    everything = np.concatenate([m, ref[None]])
    return np.clip(np.round(everything * 32768), -32768, 32767).astype("<i2")


def process(address: str, which: int, x: np.ndarray) -> tuple[list[np.ndarray], str]:
    """Sends the scene to the board and receives the separated voices plus the single one."""
    paths: list[list[np.ndarray]] = []
    with socket.create_connection((address, 5006), timeout=30) as s:
        f = s.makefile("rwb")
        f.write(b"AFE" + bytes([which]) + struct.pack("<I", x.shape[1]))
        sender = threading.Thread(target=lambda: (f.write(x.T.tobytes()), f.flush()), daemon=True)
        sender.start()
        while (count := struct.unpack("<I", f.read(4))[0]) != 0:
            n = struct.unpack("<I", f.read(4))[0]
            while len(paths) < count:
                paths.append([])
            for v in range(count):
                paths[v].append(np.frombuffer(f.read(2 * n), "<i2"))
        line = f.readline().decode().strip()
        sender.join(5)
    return [np.concatenate(v) for v in paths], line


def score(y: np.ndarray, gain: float) -> tuple[bool, float]:
    _, p = board("okay_nabu", THRESHOLD["okay_nabu"], np.clip(y * gain, -32768, 32767).astype(np.int16))
    later = p[p[:, 0] >= 750]
    return bool(later[:, 3].any()), float(later[:, 1].max() / 255)


def main() -> int:
    address = sys.argv[2]
    modes = {"mic 1": 0} if address == "simulate" else {"mic 1": 0, "separate, 4": 2 + 64, "separate, 3": 2 + 48, "separate, 2": 2 + 32, "far, 4": 1 + 64, "far, 3": 1 + 48}
    scenes = {
        "silence": (None, None), "music equal": (0.0, None), "music +10 dB": (10.0, None), "music +20 dB": (20.0, None),
        "television -6 dB": (None, -6.0), "television equal": (None, 0.0), "music +10 and tv -6": (10.0, -6.0),
    }
    # In the first clip the wake word is at the end, in the others at the start.
    words = [read(WORK / f"reference/tests/okay_nabu/{i}.wav").astype(float)[t] for i, t in ((1, slice(-40000, None)), (2, slice(40000)), (3, slice(40000)))]
    timings: dict[str, str] = {}
    print(f"{'scene':<22}" + "".join(f"{m:>30}" for m in modes))
    for name, (echo, tv) in scenes.items():
        columns = {m: [] for m in modes}
        for i, word in enumerate(words):
            for degrees in (-50, 0, 40):
                x = make_scene(word, degrees, echo, tv, np.random.default_rng(10 * i + 1))
                for mode, which in modes.items():
                    if which == 0:
                        paths = [x[0]]
                    else:
                        paths, timings[mode] = process(address, which, x)
                        paths = paths[:-1]
                    p = [score(v, 8.0) for v in paths]
                    still = slice(5 * F, int(7.5 * F))
                    before, after = x[0][still].astype(float).std(), min(v[still].astype(float).std() for v in paths)
                    columns[mode].append((any(a for a, _ in p), max(b for _, b in p), 20 * np.log10(before / max(after, 0.5))))
        line = f"{name:<22}"
        for v in columns.values():
            c = np.array(v, float)
            line += f"{int(c[:, 0].sum()):>5}/{len(c)} score {c[:, 1].mean():.2f} echo {-c[:, 2].mean():>5.1f} dB"
        print(line, flush=True)
    for mode, line in timings.items():
        print(f"{mode}: {line}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
