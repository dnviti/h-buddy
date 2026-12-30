"""Compares the board code with the Python reference (pymicro-wakeword + TensorFlow Lite).

Features: before the reduction to 8 bit they must be identical, after it at most one rounding step
apart (the board uses ESPHome's integer formula). Scores: mean difference below 0.01 and same decisions.
"""

import subprocess
import sys
import wave
from pathlib import Path

import numpy as np

WORK = Path(sys.argv[1])
sys.path.insert(0, str(WORK / "reference"))
from pymicro_wakeword import MicroWakeWord, MicroWakeWordFeatures  # noqa: E402

MODELS = Path(__file__).parent / "../components/voice/models"
LIBRARY = WORK / "reference/lib/linux_amd64/libtensorflowlite_c.so"
WAKE_WORDS = {"okay_nabu": 217, "hey_jarvis": 247}
# Italian on purpose: speech that must not trigger, spoken by espeak-ng with the Italian voice.
SENTENCES = [
    "Okay, adesso andiamo a mangiare la pasta con i nonni.",
    "Che ore sono? Accendi la luce della cucina, per favore.",
    "Oggi il tempo è nuvoloso, domani tornerà il sole su tutta la Lombardia.",
    "Ho comprato il pane, il latte e due chili di arance al mercato.",
]


def read(path: Path) -> np.ndarray:
    with wave.open(str(path)) as w:
        data = np.frombuffer(w.readframes(w.getnframes()), np.int16)
        assert w.getframerate() in (16000, 22050) and w.getnchannels() == 1
        if w.getframerate() == 16000:
            return data
        t = np.arange(int(len(data) * 16000 / 22050)) * 22050 / 16000
        return np.interp(t, np.arange(len(data)), data).astype(np.int16)


def clips() -> list[tuple[str, np.ndarray]]:
    rng = np.random.default_rng(1)
    quiet = rng.normal(0, 8, 24000)  # the model is silent in the first second
    output = []
    for f in sorted((WORK / "reference/tests").glob("*/*.wav")):
        output.append((f"{f.parent.name}/{f.stem}", np.concatenate([quiet, read(f), quiet])))
    for i, sentence in enumerate(SENTENCES):
        f = WORK / f"sentence{i}.wav"
        subprocess.run(["espeak-ng", "-v", "it", "-s", "150", "-w", f, sentence], check=True)
        output.append((f"italian/{i}", np.concatenate([quiet, read(f), quiet])))
    output.append(("noise", rng.normal(0, 2000, 80000)))
    return [(n, np.clip(a, -32768, 32767).astype(np.int16)) for n, a in output]


def reference(model: Path, audio: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    m = MicroWakeWord(
        "x", wake_word="x", tflite_model=model, probability_cutoff=0.5, sliding_window_size=5,
        trained_languages=[], libtensorflowlite_c_path=LIBRARY,
    )
    raw, rows, points = [], [], []
    for r in MicroWakeWordFeatures().process_streaming(audio.tobytes()):
        raw.append(np.round(r.reshape(-1) / 0.0390625).astype(int))
        rows.append(np.round(r.reshape(-1) / m.input_scale + m.input_zero_point))
        m.process_streaming_prob(r)
        if len(m._features) == 0:
            latest = list(m._probabilities)
            points.append(sum(latest) / 5)
    return np.array(raw), np.array(rows), np.array(points)


def board(name: str, threshold: int, audio: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    pcm, feat = WORK / "test.pcm", WORK / "test.bin"
    audio.tofile(pcm)
    r = subprocess.run(
        [WORK / "obj/scores", MODELS / f"{name}.tflite", str(threshold), MODELS / "human_voice.tflite", pcm, feat],
        check=True, capture_output=True, text=True,
    )
    return np.fromfile(feat, np.int8).reshape(-1, 40), np.array([x.split() for x in r.stdout.splitlines()], int)


def main() -> int:
    errors = 0
    correct = wrong = 0
    for name, threshold in WAKE_WORDS.items():
        print(f"{name:<28}{'rows differ':>14}{'max diff.':>11}{'mean':>8}{'max':>9}  triggers")
        for label, audio in clips():
            rows, points = board(name, threshold, audio)
            raw, rows_ref, points_ref = reference(MODELS / f"{name}.tflite", audio)
            _, _, voice_ref = reference(MODELS / "human_voice.tflite", audio)
            integer = np.clip((raw * 256 + 333) // 666 - 128, -128, 127)
            differing = int((rows != integer).any(axis=1).sum())
            step = int(np.abs(rows - rows_ref).max())
            gap = np.abs(points[:, 1] / 255 - points_ref)
            gap_voice = np.abs(points[:, 2] / 255 - voice_ref)
            triggered = bool(points[:, 3].any())
            expected = label.startswith(name + "/")
            good = (
                differing == 0 and step <= 1 and gap.mean() < 0.01 and gap_voice.mean() < 0.01
                and triggered == bool((points_ref[34:] > threshold / 255).any()) and triggered == expected
            )
            correct += good and expected
            wrong += triggered and not expected
            errors += not good
            print(f"  {label:<26}{differing:>14}{max(gap.max(), gap_voice.max()):>11.3f}{gap.mean():>8.4f}"
                  f"{points[:, 1].max() / 255:>9.2f}  {'yes' if triggered else 'no'}{'' if good else '   <-- ERROR'}")
    print(f"wake words recognised {correct}, false {wrong}, errors {errors}")
    return errors > 0


if __name__ == "__main__":
    raise SystemExit(main())
