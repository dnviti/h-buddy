// Models contained in the firmware. To add one: .tflite file in models/, a line here and in CMakeLists.txt.
#pragma once

#include <span>

#include "wake_word.h"

namespace voice {

std::span<const ModelData> models();
const ModelData& model(const char* id); // unknown: the first
const ModelData& voice_model();          // tells whether there is a human voice

} // namespace voice
