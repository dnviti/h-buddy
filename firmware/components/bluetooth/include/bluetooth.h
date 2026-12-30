// Musica verso una cassa Bluetooth (A2DP sorgente, SBC 44,1 kHz). Solo con CONFIG_ALTO_BLUETOOTH.
#pragma once

#include <ArduinoJson.h>

#include "esp_err.h"

struct DatiBluetooth {
    bool collegato;
    char nome[33];   // cassa abbinata, vuoto se non c'è
    char errore[64]; // vuoto se tutto va bene; azzerato a ogni tentativo
    int ritardo_ms;  // dichiarato dalla cassa, -1 se non lo dice
};
esp_err_t bluetooth_avvia();
DatiBluetooth bluetooth_dati();
void bluetooth_cerca(JsonObject uscita);   // {in_corso, dispositivi}; avvia la ricerca se quella che c'è è vecchia
bool bluetooth_abbina(const char* id);     // id da bluetooth_cerca; l'esito arriva in bluetooth_dati()
void bluetooth_dimentica();                // riporta anche l'uscita sulle casse
