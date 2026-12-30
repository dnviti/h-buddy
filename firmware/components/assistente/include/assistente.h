// Collegamento a Home Assistant: ciò che serve a «web», «sistema» e «main». Il dialogo sta in comune.h.
#pragma once

#include "esp_err.h"

struct DatiAssistente {
    bool collegato, abbinato;
    int ritardo_ms;  // andata e ritorno dell'ultimo ping, -1 se non misurato
    char errore[80]; // vuoto se tutto va bene
};
void assistente_avvia();
DatiAssistente assistente_dati();
esp_err_t assistente_abbina(char codice[7], int* scade_s);
void assistente_dimentica();

// ---- musica (musica.cpp)
struct DatiMusica {
    const char* stato; // ferma carica suona pausa finita errore
    char titolo[124], artista[124];
    bool abbassata;
};
DatiMusica musica_dati();
void musica_pausa(bool in_pausa);
void musica_ferma();
