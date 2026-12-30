// From 48 to 44.1 kHz stereo: windowed sinc filter, exact ratio 147/160. No dependency on the board.
#pragma once

#include <cstddef>
#include <cstdint>

class Resampler {
public:
    static constexpr int PHASES = 147, STEP = 160, WEIGHTS = 24;
    Resampler();
    void reset();
    // Frames at 48 kHz needed to produce `output` frames at 44.1 kHz.
    size_t needed(size_t output) const { return (phase_ + output * STEP) / PHASES; }
    // `input` contains exactly needed(n) frames.
    void produce(const int16_t* input, int16_t* output, size_t n);

private:
    void push(const int16_t* frame);
    int16_t weights_[PHASES][WEIGHTS];
    int16_t history_[2][2 * WEIGHTS]; // doubled, so the last WEIGHTS samples are always contiguous
    int position_ = 0;
    size_t phase_ = 0;
};
