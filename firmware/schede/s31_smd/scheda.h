// Scheda SMD (pcb/): stesso chip e stessi piedini della CoreBoard, anello di 12 luci, microfoni IM73D122.
// GPIO45 è unito a GPIO48 (riserva di BCLK): deve restare SEMPRE un ingresso. Nessun modulo lo usa: non assegnarlo.
#pragma once

#include "../s31/circuito.h"

constexpr const char* SCHEDA_NOME = "H-Buddy S31 SMD";
constexpr bool SCHEDA_ECO = true;
constexpr int SCHEDA_LUCI = 12;          // SK6812MINI-E: la prima dietro, poi in senso orario viste da sopra
constexpr int SCHEDA_LUCE_MASSIMA = 30; // % del bianco pieno, somma dei tre colori: oltre, l'anello assorbe troppo

namespace geometria {
constexpr float MICROFONO_DBFS = -26.0f; // sensibilità a 94 dB: IM73D122
}
