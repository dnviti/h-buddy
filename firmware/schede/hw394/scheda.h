// ESP32 HW-394: ESP32-D0WD-V3 rev 3, 4 MB, niente PSRAM. Oggi è il banco di prova.
#pragma once

constexpr const char* SCHEDA_NOME = "H-Buddy HW-394";
constexpr bool SCHEDA_ECO = false; // non toglie la propria voce dai microfoni
constexpr int SCHEDA_LUCI = 1;
constexpr int SCHEDA_LUCE_MASSIMA = 100; // % del bianco pieno, somma dei tre colori

// Fonte: README.md, «Piedini dell'ESP32».
namespace piedini {
constexpr int MIC_SCK = 18;
constexpr int MIC_WS = 19;
constexpr int MIC_SD = 21;
constexpr int AMP_BCLK = 16;
constexpr int AMP_LRC = 17;
constexpr int AMP_DIN = 4;
constexpr int TASTO = 25; // basso = premuto
constexpr int LUCE = 27;
} // namespace piedini

namespace geometria { // mm, visti da sopra, origine al centro; x a destra di chi ascolta davanti, y verso il dietro
constexpr float MICROFONI_MM[2][2] = {{-30.0f, 0.0f}, {30.0f, 0.0f}};
}
