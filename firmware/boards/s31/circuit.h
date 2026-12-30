// Pins and microphone positions: the same on the CoreBoard with the perfboard (s31) and on the SMD board (s31_smd).
// The circuit decides them, here they are copied; test/consistency.py compares them with components.json. Never tested on a real board.
#pragma once

namespace pins {
constexpr int AUDIO_BCLK = 48; // speakers only (I2S)
constexpr int AUDIO_WS = 46;
constexpr int PDM_CLK = 47;  // clock of the four PDM microphones (IM72D128V01)
constexpr int MIC_SD_A = 44; // microphone 1 (SELECT to ground) and 2 (to 3.3 V)
constexpr int MIC_SD_B = 42; // microphone 3 (SELECT to ground) and 4 (to 3.3 V)
constexpr int AMP_DIN = 38;
constexpr int BUTTON = 3; // low = pressed
constexpr int LED = 1;
} // namespace pins

namespace geometry { // mm, seen from above, origin at the centre; x to the right of a listener in front, y towards the back
// Square with its diagonals on the axes: 1 left, 2 right, 3 front, 4 back.
constexpr float MICROPHONES_MM[4][2] = {{-35.0f, 0.0f}, {35.0f, 0.0f}, {0.0f, -35.0f}, {0.0f, 35.0f}};
}
