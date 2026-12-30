#include "wake_words.h"

namespace voice {

bool WakeWords::open(const ModelData& word, const ModelData& voice, uint8_t* memory, size_t per_channel, size_t channels) {
    close();
    for (size_t c = 0; c < channels; ++c) {
        if (!words_[c].open(word, &voice, memory + c * per_channel, per_channel)) {
            close();
            return false;
        }
        channels_ = c + 1;
    }
    return channels_ > 0;
}

void WakeWords::close() {
    for (WakeWord& p : words_) p.close();
    channels_ = 0;
}

void WakeWords::release() {
    close();
    for (WakeWord& p : words_) p.release();
}

void WakeWords::threshold(uint8_t value) {
    for (size_t c = 0; c < channels_; ++c) words_[c].threshold(value);
}

void WakeWords::reset() {
    for (size_t c = 0; c < channels_; ++c) words_[c].reset();
}

WakeWords::Result WakeWords::process(const std::array<const int16_t*, kChannels>& pcm) {
    Result e;
    for (size_t c = 0; c < channels_; ++c) {
        const Score p = words_[c].process(pcm[c]);
        if (!words_[c].is_open()) { // the model has stopped: better to say so than to half-listen
            close();
            return {};
        }
        e.computed |= p.computed;
        const bool better = p.triggered != e.triggered ? p.triggered : p.word > e.score.word;
        if (c > 0 && !better) continue;
        e.triggered = p.triggered;
        e.channel = c;
        e.score = p;
    }
    return e;
}

} // namespace voice
