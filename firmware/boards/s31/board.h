// ESP32-S31-Function-CoreBoard-1: 16 MB flash, 16 MB PSRAM, two cores at 320 MHz.
#pragma once

#include "circuit.h"

constexpr const char* BOARD_NAME = "H-Buddy S31";
constexpr bool BOARD_ECHO = true;
constexpr int BOARD_LEDS = 1;
constexpr int BOARD_LED_MAX = 100; // % of full white, sum of the three colours

namespace geometry {
constexpr float MICROPHONE_DBFS = -36.0f; // sensitivity at 94 dB: IM72D128
}
