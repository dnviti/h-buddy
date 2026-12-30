// SMD board (pcb/): same chip and same pins as the CoreBoard, ring of 12 LEDs, IM73D122 microphones.
// GPIO45 is joined to GPIO48 (spare for BCLK): it must ALWAYS stay an input. No module uses it: do not assign it.
#pragma once

#include "../s31/circuit.h"

constexpr const char* BOARD_NAME = "H-Buddy S31 SMD";
constexpr bool BOARD_ECHO = true;
constexpr int BOARD_LEDS = 12;    // SK6812MINI-E: the first at the back, then clockwise seen from above
constexpr int BOARD_LED_MAX = 30; // % of full white, sum of the three colours: beyond this the ring draws too much

namespace geometry {
constexpr float MICROPHONE_DBFS = -26.0f; // sensitivity at 94 dB: IM73D122
}
