#pragma once

#include "common.h"

enum class ButtonOrigin : uint8_t { Button, Web, Ha, Mqtt };
// Short press, the same for the real button and the virtual ones: voice_button() decides what to do.
// Virtual origins count once every 500 ms; for them the light and the start sound of listening cannot be turned off.
ButtonResult button_press(ButtonOrigin origin);
const char* result_name(ButtonResult e); // "listening", "no_microphones"…
