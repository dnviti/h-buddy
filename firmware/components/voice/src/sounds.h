// Small sounds computed on the spot: no files.
#pragma once

#include <cstddef>
#include <cstdint>

namespace voice {

enum class Sound : uint8_t { None, Listening, Done, Error, MicsOff, MicsOn, Test, ToneLeft, ToneRight, ToneBoth, Noise };

constexpr uint16_t kNoise = 0xffff;

struct Note {
    uint16_t hz; // 0 = pause, kNoise = noise
    uint16_t ms;
    uint8_t where; // 1 left, 2 right, 3 both
};

class Chime {
public:
    void begin(Sound sound);
    bool active() const { return note_ != nullptr; }
    // The sound uses the two speakers one at a time: it must not be mixed down to mono.
    bool split() const { return active() && split_; }
    // Adds the sound to `left` and `right`.
    void add(float* left, float* right, size_t n);

private:
    void next_note();

    const Note* note_ = nullptr;
    uint8_t remaining_ = 0;
    bool split_ = false;
    uint32_t seed_ = 1;
    uint32_t sample_ = 0, duration_ = 0;
    float sine_ = 0, cosine_ = 1; // rotating oscillator: no sin() per sample
    float rs_ = 0, rc_ = 1;
};

} // namespace voice
