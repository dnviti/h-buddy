// Piedini e posti dei microfoni: uguali sulla CoreBoard con la millefori (s31) e sulla scheda SMD (s31_smd).
// Li decide il circuito, qui si copiano; test/coerenza.py li confronta con componenti.json. Mai provati su una scheda vera.
#pragma once

namespace piedini {
constexpr int AUDIO_BCLK = 48; // solo casse (I2S)
constexpr int AUDIO_WS = 46;
constexpr int PDM_CLK = 47;  // clock dei quattro microfoni PDM (IM72D128V01)
constexpr int MIC_SD_A = 44; // microfono 1 (SELECT a massa) e 2 (a 3,3 V)
constexpr int MIC_SD_B = 42; // microfono 3 (SELECT a massa) e 4 (a 3,3 V)
constexpr int AMP_DIN = 38;
constexpr int TASTO = 3; // basso = premuto
constexpr int LUCE = 1;
} // namespace piedini

namespace geometria { // mm, visti da sopra, origine al centro; x a destra di chi ascolta davanti, y verso il dietro
// Quadrato con le diagonali sugli assi: 1 sinistra, 2 destra, 3 davanti, 4 dietro.
constexpr float MICROFONI_MM[4][2] = {{-35.0f, 0.0f}, {35.0f, 0.0f}, {0.0f, -35.0f}, {0.0f, 35.0f}};
}
