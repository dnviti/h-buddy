// The wake word searched in each separated voice: whoever says it is then listened to alone.
#pragma once

#include <array>

#include "slicer.h"
#include "wake_word.h"

namespace voice {

class WakeWords {
public:
    struct Result {
        bool computed = false;
        bool triggered = false;
        size_t channel = 0;    // the voice with the highest score
        Score score{};
    };

    // `memory`: `per_channel` bytes for each channel, aligned to 16; it belongs to the caller.
    bool open(const ModelData& word, const ModelData& voice, uint8_t* memory, size_t per_channel, size_t channels);
    void close();
    void release();
    bool is_open() const { return channels_ > 0 && words_[0].is_open(); }
    size_t channels() const { return channels_; }
    void threshold(uint8_t value);
    void reset();
    Result process(const std::array<const int16_t*, kChannels>& pcm);

private:
    std::array<WakeWord, kChannels> words_;
    size_t channels_ = 0;
};

} // namespace voice
