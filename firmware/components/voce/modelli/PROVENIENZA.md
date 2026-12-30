# Modelli contenuti nel firmware

Tutti di Kevin Ahrendt, **licenza Apache 2.0** (`LICENSE`, `NOTICE`), non modificati. Scaricati il 29/12/2026.

| File | Che cosa riconosce | Da dove | MD5 | Soglia · finestra |
|---|---|---|---|---|
| `okay_nabu.tflite` | «Okay Nabu», addestrato anche con voci italiane | `github.com/kahrendt/microWakeWord`, versione `okay_nabu_20241226.3` | `72b84d19d25e2d3b4bdcd297cd0f2851` | 0,85 · 5 |
| `hey_jarvis.tflite` | «Hey Jarvis», solo voci inglesi | `github.com/esphome/micro-wake-word-models`, `models/v2` | `51038fffe5d120c7aa7892427f4f1b08` | 0,97 · 5 |
| `voce_umana.tflite` | se c'è una voce (`vad.tflite`) | come sopra | `dcefed8d71eb1107cc6dc2e8d042ba83` | 0,50 · 5 |

**Campione di prova.** `../prova/okay_nabu.pcm` (2 s, PCM 16 bit mono a 16 kHz, senza intestazione) è l'audio di `tests/okay_nabu/2.wav` di
`github.com/OHF-Voice/pymicro-wakeword`, commit `84d474726fff2cf3fc9a1b36a61fbeaaf9d0b4d9`, identico campione per campione. Licenza Apache 2.0.

Librerie usate dal componente, prese dal registro Espressif: `esp-tflite-micro` 1.4.4, `esp-nn` 1.6.0, `esp-micro-speech-features` 1.2.3,
tutte Apache 2.0. Solo per l'ESP32-S31: `esp-sr` 3.0.0 con i modelli `aecnet1` e `vadnet1_medium`, nella partizione `model`.

**Licenza di ESP-SR: «Espressif MIT».** Gratis, ma si può usare **solo su prodotti Espressif**. Le parti che contano sono librerie già
compilate, senza sorgente. Il resto di questo componente non ne dipende: l'ingresso audio sta dietro `src/ingresso.h`.

**Cambiare modello.** Va bene qualunque modello microWakeWord v2 (ingresso int8 di 40 bande ogni 10 ms, uscita uint8): si copia il file
qui, si aggiunge una riga in `src/esp_modelli.cpp` e una in `CMakeLists.txt`. Le parole di attivazione restano marchi dei rispettivi proprietari.
