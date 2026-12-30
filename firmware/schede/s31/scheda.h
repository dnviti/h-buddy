// ESP32-S31-Function-CoreBoard-1: 16 MB flash, 16 MB PSRAM, due core a 320 MHz.
#pragma once

#include "circuito.h"

constexpr const char* SCHEDA_NOME = "H-Buddy S31";
constexpr bool SCHEDA_ECO = true;
constexpr int SCHEDA_LUCI = 1;
constexpr int SCHEDA_LUCE_MASSIMA = 100; // % del bianco pieno, somma dei tre colori

namespace geometria {
constexpr float MICROFONO_DBFS = -36.0f; // sensibilità a 94 dB: IM72D128
}
