#include <cstring>

#include "common.h"
#include "models.h"

extern const uint8_t kOkayNabu[] asm("_binary_okay_nabu_tflite_start");
extern const uint8_t kHeyJarvis[] asm("_binary_hey_jarvis_tflite_start");
extern const uint8_t kHumanVoiceModel[] asm("_binary_human_voice_tflite_start");

namespace voice {
namespace {

// Thresholds and windows from the .json files published with the models (models/PROVENANCE.md).
constexpr uint8_t threshold(double probability) { return static_cast<uint8_t>(probability * 255 + 0.5); }
const ModelData kModels[] = {
    {"okay_nabu", "Okay Nabu", kOkayNabu, threshold(0.85), 5},
    {"hey_jarvis", "Hey Jarvis", kHeyJarvis, threshold(0.97), 5},
};
const ModelData kHumanVoice = {"voice", "Human voice", kHumanVoiceModel, threshold(0.5), 5};

} // namespace

std::span<const ModelData> models() { return kModels; }

const ModelData& model(const char* id) {
    for (const ModelData& m : kModels)
        if (std::strcmp(m.id, id) == 0) return m;
    return kModels[0];
}

const ModelData& voice_model() { return kHumanVoice; }

} // namespace voice

const WakeModel* voice_models(size_t* count) {
    static const WakeModel list[] = {
        {voice::kModels[0].id, voice::kModels[0].name},
        {voice::kModels[1].id, voice::kModels[1].name},
    };
    static_assert(std::size(list) == std::size(voice::kModels));
    *count = std::size(list);
    return list;
}
