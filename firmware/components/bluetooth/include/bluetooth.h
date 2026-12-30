// Music to a Bluetooth speaker (A2DP source, SBC 44.1 kHz). Only with CONFIG_HB_BLUETOOTH.
#pragma once

#include <ArduinoJson.h>

#include "esp_err.h"

struct BluetoothData {
    bool connected;
    char name[33];  // paired speaker, empty if there is none
    char error[64]; // empty if all is well; cleared at every attempt
    int latency_ms; // declared by the speaker, -1 if it does not say
};
esp_err_t bluetooth_start();
BluetoothData bluetooth_data();
void bluetooth_scan(JsonObject output); // {in_progress, devices}; starts a scan if the last one is old
bool bluetooth_pair(const char* id);    // id from bluetooth_scan; the result arrives in bluetooth_data()
void bluetooth_forget();                // also puts the output back on the speakers
