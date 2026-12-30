#pragma once
#include <ArduinoJson.h>
// Annuncio per Home Assistant: un solo messaggio per tutto l'apparecchio.
void mqtt_annuncio(JsonObject d, const char* id, const char* base);
