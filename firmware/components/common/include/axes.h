// Microphone axes. Same convention in components.json, board.h and ESP-SR (esp_mic_layout.h): seen from above, x to the right
// of a listener in front, y towards the back. ESP-SR gives angles from +x counterclockwise, so "front" is 270;
// the page wants them from the front, positive to the right, between -180 and 180. The check against components.json is in test/consistency.py.
#pragma once

#include <cstddef>

#include "board.h"

namespace axes {
struct Point {
    float x, y, z;
};
constexpr Point espsr(size_t microphone) { // metres
    return {geometry::MICROPHONES_MM[microphone][0] / 1000.0f, geometry::MICROPHONES_MM[microphone][1] / 1000.0f, 0.0f};
}
constexpr float direction(float espsr_deg) {
    const float a = espsr_deg + 90.0f;
    return a > 180.0f ? a - 360.0f : a; // input from 0 to 360
}
static_assert(direction(270) == 0 && direction(0) == 90 && direction(90) == 180 && direction(180) == -90);
} // namespace axes
