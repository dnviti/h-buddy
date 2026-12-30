#include "mixer.h"

#include <algorithm>
#include <cmath>

namespace voice {
namespace {

constexpr float kCeiling = 0.89f;       // -1 dB
constexpr uint8_t kNoticeVolume = 40; // for the sounds that must always be heard
constexpr uint8_t kFixedVolume = 60;  // bench tones and noise
constexpr float kVolumeStep = 0.08f; // per block: from 0 to 100 in about 130 ms
constexpr float kRecovery = 0.02f;    // the limit comes back up in about half a second

int16_t to_16_bit(float x) { return static_cast<int16_t>(std::lrintf(std::clamp(x, -1.0f, 1.0f) * 32767.0f)); }

} // namespace

float gain_from_volume(uint8_t percent) {
    if (percent == 0) return 0;
    return std::pow(10.0f, float(std::min<int>(percent, 100) - 100) * 0.45f / 20.0f);
}

float Mixer::wanted_volume() {
    static const float notification = gain_from_volume(kNoticeVolume) * kCeiling, fixed = gain_from_volume(kFixedVolume) * kCeiling;
    if (mode_ != Mode::Normal && !voice_.sound_active()) mode_ = Mode::Normal;
    const float v = volume_;
    return mode_ == Mode::Fixed ? fixed : mode_ == Mode::AtLeast ? std::max(v, notification) : v;
}

void Mixer::volume(uint8_t master, uint8_t music) {
    // A single source never reaches the limit: it works only when two add up.
    volume_ = gain_from_volume(master) * kCeiling;
    music_.volume(gain_from_volume(master) * gain_from_volume(music) * kCeiling);
}

bool Mixer::generate(int16_t* stereo, int16_t* reference) {
    Block s{}, d{};
    const float from = volume_now_;
    volume_now_ += std::clamp(wanted_volume() - volume_now_, -kVolumeStep, kVolumeStep);

    std::array<float, kBlock> vl, vr;
    const bool speaking = voice_.generate(vl.data(), vr.data());
    filter_tail_ = speaking ? 2 : filter_tail_ > 0 ? filter_tail_ - 1 : 0;
    if (speaking || filter_tail_ > 0) {
        const float step = (volume_now_ - from) / float(kBlock);
        for (size_t i = 0; i < kBlock; ++i) {
            const float g = from + step * float(i + 1);
            vl[i] *= g;
            vr[i] *= g;
        }
        up_[0](vl.data(), s.data(), kBlock);
        up_[1](vr.data(), d.data(), kBlock);
    }
    const bool play = !outside_ && music_.add(s.data(), d.data());

    if (mono_ && !voice_.sound_split()) {
        for (size_t i = 0; i < kOutputBlock; ++i) s[i] = d[i] = 0.5f * (s[i] + d[i]);
    }
    float peak = 0;
    for (size_t i = 0; i < kOutputBlock; ++i) {
        s[i] = filters_[0](s[i]); // the 4 cm speakers do not perform below 120 Hz: this saves excursion and current
        d[i] = filters_[1](d[i]);
        peak = std::max({peak, std::fabs(s[i]), std::fabs(d[i])});
    }
    // The whole block is already here: the limit drops before the peak, and climbs back slowly.
    const float limit = std::min(peak > kCeiling ? kCeiling / peak : 1.0f, limit_ + kRecovery);
    float g = std::min(limit_, peak * limit_ > kCeiling ? limit : 1.0f);
    const float step = (limit - g) / float(kOutputBlock);
    limit_ = limit;
    for (size_t i = 0; i < kOutputBlock; ++i) {
        g += step;
        s[i] *= g;
        d[i] *= g;
        stereo[2 * i] = to_16_bit(s[i]);
        stereo[2 * i + 1] = to_16_bit(d[i]);
    }
    if (reference != nullptr) {
        for (size_t i = 0; i < kOutputBlock; ++i) s[i] = 0.5f * (s[i] + d[i]);
        down_(s.data(), vl.data(), kBlock);
        for (size_t i = 0; i < kBlock; ++i) reference[i] = to_16_bit(vl[i]);
    }
    return speaking || play || (!outside_ && !music_.finished() && !music_.paused()) || peak > 1e-5f;
}

bool Mixer::pull_music(int16_t* stereo) {
    Block s{}, d{};
    const bool play = outside_ && music_.add(s.data(), d.data());
    for (size_t i = 0; i < kOutputBlock; ++i) {
        stereo[2 * i] = to_16_bit(s[i]);
        stereo[2 * i + 1] = to_16_bit(d[i]);
    }
    return play;
}

} // namespace voice
