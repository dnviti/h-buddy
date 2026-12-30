// Input chain: from the two 24-bit microphones to the two 16-bit mono outputs.
#pragma once

#include <array>
#include <cstddef>
#include <cstdint>

#include "delay.h"

namespace voice {

constexpr size_t kBlock = 160; // 10 ms

// Second-order high-pass: removes the microphone's DC and the booms.
class HighPass {
public:
    explicit HighPass(float hz, float rate = kRate);
    float operator()(float x) {
        const float y = b0_ * x + z1_;
        z1_ = -2.0f * b0_ * x - a1_ * y + z2_;
        z2_ = b0_ * x - a2_ * y;
        return y;
    }
    void reset() { z1_ = z2_ = 0; }

private:
    float b0_, a1_, a2_;
    float z1_ = 0, z2_ = 0;
};

// Tells whether a microphone is alive. A connected INMP441 always has a little noise of its own:
// frozen values, all zero or equal to the other channel mean a disconnected wire or a faulty part.
class MicHealth {
public:
    static constexpr size_t kMax = 4;
    // Interleaved `samples`, 24 bits at the top; `channels` always the same from one call to the next.
    void block(const int32_t* samples, size_t channels, size_t n);
    void reset();
    bool is_alive(size_t channel) const { return alive_[channel]; }

private:
    struct Channel {
        int32_t minimum, maximum;
        uint32_t at_limit;
        bool differs; // from the previous channel
    };
    static constexpr Channel kEmpty{INT32_MAX, INT32_MIN, 0, false};
    std::array<Channel, kMax> channels_{kEmpty, kEmpty, kEmpty, kEmpty};
    std::array<uint8_t, kMax> tries_{};
    std::array<bool, kMax> alive_{};
    uint32_t samples_ = 0;
};

// Automatic gain for the voice sent, with a limit: it never clips and does not raise the background when nobody is speaking.
class Gain {
public:
    void set_max_db(float db);
    void process(const float* input, int16_t* output, size_t n, bool voice);
    float current() const { return gain_; }

private:
    float max_ = 8.0f, gain_ = 8.0f, applied_ = 8.0f, level_ = 0;
};

struct ChainMetrics {
    std::array<bool, 2> alive{};
    std::array<float, 2> level_db{-90.0f, -90.0f};
    float degrees = 0;
    bool direction = false;
};

class Chain {
public:
    void reset();
    void gain_db(float db) { gain_.set_max_db(db); }
    // `stereo`: kBlock pairs as they arrive from I2S. `word`: fixed gain, for the model.
    // `send`: automatic gain, for the assistant.
    void process(const int32_t* stereo, int16_t* word, int16_t* send);
    const ChainMetrics& metrics() const { return metrics_; }

private:
    std::array<HighPass, 2> filters_{HighPass(90.0f), HighPass(90.0f)};
    MicHealth health_;
    Delay delay_;
    Gain gain_;
    ChainMetrics metrics_;
    std::array<float, 2> energy_{};
    float floor_ = 1e-6f;
    float fixed_ = 1.0f;
};

} // namespace voice
