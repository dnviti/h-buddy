#pragma once
#include <ArduinoJson.h>
// Announcement for Home Assistant: one message for the whole device.
void mqtt_discovery(JsonObject d, const char* id, const char* base);
