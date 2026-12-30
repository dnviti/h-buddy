// ESP32 HW-394: ESP32-D0WD-V3 rev 3, 4 MB, no PSRAM. Today it is the test bench.
#pragma once

constexpr const char* BOARD_NAME = "H-Buddy HW-394";
constexpr bool BOARD_ECHO = false; // does not remove its own voice from the microphones
constexpr int BOARD_LEDS = 1;
constexpr int BOARD_LED_MAX = 100; // % of full white, sum of the three colours

// Source: README.md, "ESP32 pins".
namespace pins {
constexpr int MIC_SCK = 18;
constexpr int MIC_WS = 19;
constexpr int MIC_SD = 21;
constexpr int AMP_BCLK = 16;
constexpr int AMP_LRC = 17;
constexpr int AMP_DIN = 4;
constexpr int BUTTON = 25; // low = pressed
constexpr int LED = 27;
} // namespace pins

namespace geometry { // mm, seen from above, origin at the centre; x to the right of a listener in front, y towards the back
constexpr float MICROPHONES_MM[2][2] = {{-30.0f, 0.0f}, {30.0f, 0.0f}};
}
