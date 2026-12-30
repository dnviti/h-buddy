# Models contained in the firmware

All by Kevin Ahrendt, **Apache 2.0 licence** (`LICENSE`, `NOTICE`), not modified. Downloaded on 29 December 2026.

| File | What it recognises | From where | MD5 | Threshold · window |
|---|---|---|---|---|
| `okay_nabu.tflite` | "Okay Nabu", trained also with Italian voices | `github.com/kahrendt/microWakeWord`, version `okay_nabu_20241226.3` | `72b84d19d25e2d3b4bdcd297cd0f2851` | 0.85 · 5 |
| `hey_jarvis.tflite` | "Hey Jarvis", English voices only | `github.com/esphome/micro-wake-word-models`, `models/v2` | `51038fffe5d120c7aa7892427f4f1b08` | 0.97 · 5 |
| `human_voice.tflite` | whether there is a voice (`vad.tflite`) | as above | `dcefed8d71eb1107cc6dc2e8d042ba83` | 0.50 · 5 |

**Test clip.** `../sample/okay_nabu.pcm` (2 s, 16-bit mono PCM at 16 kHz, no header) is the audio of `tests/okay_nabu/2.wav` from
`github.com/OHF-Voice/pymicro-wakeword`, commit `84d474726fff2cf3fc9a1b36a61fbeaaf9d0b4d9`, identical sample by sample. Apache 2.0 licence.

Libraries used by the component, taken from the Espressif registry: `esp-tflite-micro` 1.4.4, `esp-nn` 1.6.0, `esp-micro-speech-features` 1.2.3,
all Apache 2.0. Only for the ESP32-S31: `esp-sr` 3.0.0 with the `aecnet1` and `vadnet1_medium` models, in the `model` partition.

**Licence of ESP-SR: "Espressif MIT".** Free of charge, but it can be used **only on Espressif products**. The parts that matter are
precompiled libraries, without source. The rest of this component does not depend on it: the audio input sits behind `src/input.h`.

**Changing model.** Any microWakeWord v2 model will do (int8 input of 40 bands every 10 ms, uint8 output): copy the file
here, add a line in `src/esp_models.cpp` and one in `CMakeLists.txt`. The wake words remain trademarks of their respective owners.
