#include "chain.h"

#include <algorithm>
#include <cmath>

namespace voice {
namespace {

constexpr float kFrom32Bit = 1.0f / 2147483648.0f;
constexpr float kWordGain = 8.0f; // 18 dB: the model copes with voices from -20 to -66 dB (test_voice)
constexpr float kCeiling = 0.89f;         // -1 dB
constexpr float kWanted = 0.10f;        // -20 dB RMS for the voice sent
constexpr uint32_t kHealthWindow = 1600; // 100 ms
constexpr uint8_t kHealthTries = 3;
constexpr int32_t kMinSwing = 8 << 8; // 8 steps at 24 bit: below that there is no microphone

int16_t to_16_bit(float x) {
    return static_cast<int16_t>(std::lrintf(std::clamp(x, -1.0f, 1.0f) * 32767.0f));
}

// Gain that glides from the old to the new value within the block; if the peak goes over the ceiling, it drops at once.
void apply(const float* x, int16_t* y, size_t n, float& from, float a) {
    float peak = 0;
    for (size_t i = 0; i < n; ++i) peak = std::max(peak, std::fabs(x[i]));
    if (peak * a > kCeiling) a = kCeiling / peak;
    if (peak * from > kCeiling) from = a;
    const float step = (a - from) / float(n);
    float g = from;
    for (size_t i = 0; i < n; ++i) {
        g += step;
        y[i] = to_16_bit(x[i] * g);
    }
    from = a;
}

} // namespace

HighPass::HighPass(float hz, float rate) { // Butterworth
    const float w = std::tan(3.14159265f * hz / rate);
    const float n = 1.0f / (1.0f + 1.41421356f * w + w * w);
    b0_ = n;
    a1_ = 2.0f * (w * w - 1.0f) * n;
    a2_ = (1.0f - 1.41421356f * w + w * w) * n;
}

void MicHealth::reset() { *this = MicHealth{}; }

void MicHealth::block(const int32_t* samples, size_t channels, size_t n) {
    for (size_t i = 0; i < n; ++i) {
        for (size_t c = 0; c < channels; ++c) {
            const int32_t v = samples[channels * i + c];
            Channel& k = channels_[c];
            k.minimum = std::min(k.minimum, v);
            k.maximum = std::max(k.maximum, v);
            k.at_limit += v > 0x7f000000 || v < -0x7f000000;
            k.differs |= c == 0 || v != samples[channels * i + c - 1];
        }
    }
    samples_ += n;
    if (samples_ < kHealthWindow) return;
    for (size_t c = 0; c < channels; ++c) {
        const Channel& k = channels_[c];
        const int64_t swing = int64_t(k.maximum) - k.minimum;
        // Two identical channels: there is only one microphone, the first one is kept.
        const bool healthy = swing >= kMinSwing && k.at_limit < samples_ / 4 && k.differs;
        if (healthy == alive_[c]) tries_[c] = 0;
        else if (++tries_[c] >= kHealthTries) {
            alive_[c] = healthy;
            tries_[c] = 0;
        }
        channels_[c] = kEmpty;
    }
    samples_ = 0;
}

void Gain::set_max_db(float db) {
    max_ = std::pow(10.0f, std::clamp(db, 0.0f, 36.0f) / 20.0f);
    gain_ = std::min(gain_, max_);
}

void Gain::process(const float* x, int16_t* y, size_t n, bool voice) {
    float e = 0;
    for (size_t i = 0; i < n; ++i) e += x[i] * x[i];
    e /= float(n);
    if (voice) {
        // Rises quickly with the voice, falls slowly: it follows sentences, not syllables.
        level_ += (e > level_ ? 0.2f : 0.01f) * (e - level_);
        const float wanted = std::clamp(kWanted / std::sqrt(level_ + 1e-12f), 1.0f, max_);
        gain_ += (wanted < gain_ ? 0.3f : 0.03f) * (wanted - gain_);
    }
    apply(x, y, n, applied_, gain_);
}

void Chain::reset() {
    for (HighPass& f : filters_) f.reset();
    delay_.reset();
    energy_.fill(0);
    fixed_ = kWordGain;
}

void Chain::process(const int32_t* stereo, int16_t* word, int16_t* send) {
    health_.block(stereo, 2, kBlock);
    std::array<std::array<float, kBlock>, 2> channels;
    std::array<float, 2> now;
    for (size_t c = 0; c < 2; ++c) {
        metrics_.alive[c] = health_.is_alive(c);
        float e = 0;
        for (size_t i = 0; i < kBlock; ++i) {
            const float v = filters_[c](float(stereo[2 * i + c]) * kFrom32Bit);
            channels[c][i] = v;
            e += v * v;
        }
        now[c] = e / kBlock;
        energy_[c] += 0.2f * (now[c] - energy_[c]);
        metrics_.level_db[c] =
            metrics_.alive[c] ? std::clamp(10.0f * std::log10(energy_[c] + 1e-12f), -90.0f, 0.0f) : -90.0f;
    }

    std::array<float, kBlock> mono;
    const bool s = metrics_.alive[0], d = metrics_.alive[1];
    const auto combine = [&](const std::array<float, 2>& v) {
        return s && d ? 0.5f * (v[0] + v[1]) : s ? v[0] : d ? v[1] : 0.0f;
    };
    // The background drops with the average level and climbs back slowly (about 3 dB per second); the voice is
    // recognised on the single block, so as not to lose the onset needed for the direction.
    floor_ = std::max(std::min(floor_ * 1.007f, combine(energy_)), 1e-10f);
    const bool voice = combine(now) > 4.0f * floor_;
    if (s && d) {
        delay_.process(channels[0].data(), channels[1].data(), mono.data(), kBlock, voice);
        metrics_.direction = delay_.valid();
        metrics_.degrees = delay_.degrees();
    } else {
        metrics_.direction = false;
        if (s) mono = channels[0];
        else if (d) mono = channels[1];
        else mono.fill(0);
    }
    apply(mono.data(), word, kBlock, fixed_, kWordGain);
    gain_.process(mono.data(), send, kBlock, voice);
}

} // namespace voice
