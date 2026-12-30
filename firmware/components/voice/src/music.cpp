#include "music.h"

#include <algorithm>
#include <array>
#include <cmath>

namespace voice {
namespace {

constexpr float kDown = 10.0f / 150.0f; // per 10 ms block: goes down in 150 ms
constexpr float kUp = 10.0f / 800.0f;  // and comes back up in 800 ms
constexpr float kVolumeStep = 0.08f;

} // namespace

void Music::open(int16_t* memory, size_t samples) {
    queue_.attach(memory, samples & ~size_t(1));
    capacity_ = samples & ~size_t(1);
    stock_ = capacity_ / 2;
    frames_ = 0;
    underruns_ = 0;
    ending_ = stop_ = pause_ = false;
    running_ = true;
}

void Music::close() {
    running_ = false;
    queue_.detach();
}

// The ramp is even to the ear: the decibels change uniformly.
float Music::ducking_gain() {
    ducking_ = std::clamp(ducking_ + (duck_ ? kDown : -kUp), 0.0f, 1.0f);
    presence_ = std::clamp(presence_ + (silenced_ ? -kDown : kDown), 0.0f, 1.0f);
    const float d = std::clamp(during_.load(), 0.0f, 1.0f);
    if (ducking_ >= 1.0f) return d * presence_;
    return ducking_ <= 0.0f ? presence_ : std::pow(std::max(d, 0.001f), ducking_) * presence_;
}

bool Music::add(float* left, float* right) {
    // The ramps advance even in silence: whoever restarts already finds the right level.
    volume_now_ += std::clamp(volume_ - volume_now_, -kVolumeStep, kVolumeStep);
    const float target = ducking_gain() * volume_now_;
    const float origin_level = last_;
    last_ = target;
    if (!running_) {
        flowing_ = false;
        return false;
    }
    const bool stopping = stop_, ending = ending_, pause = pause_;
    constexpr size_t kBlock = 2 * kOutputBlock;
    const size_t filled = queue_.filled();
    if (!flowing_ && (stopping || pause || filled < (ending ? 2 : stock_))) {
        if (stopping || (ending && !pause)) running_ = false;
        return false;
    }
    const bool last = stopping || pause || filled <= kBlock || (!ending && filled < 2 * kBlock);
    std::array<int16_t, kBlock> pcm;
    const size_t n = queue_.read(pcm.data(), kBlock) / 2;
    const float step = (target - origin_level) / float(kOutputBlock);
    for (size_t i = 0; i < n; ++i) {
        float edge = flowing_ ? 1.0f : float(i) / float(kOutputBlock);
        if (last) edge = std::min(edge, float(n - 1 - i) / float(n));
        const float g = (origin_level + step * float(i + 1)) * edge / 32768.0f;
        left[i] += float(pcm[2 * i]) * g;
        right[i] += float(pcm[2 * i + 1]) * g;
    }
    frames_ += uint32_t(n);
    flowing_ = !last;
    if (stopping || (last && ending && !pause && filled <= kBlock)) {
        running_ = false;
    } else if (last && !pause) {
        ++underruns_;
        stock_ = capacity_ * 3 / 4; // slow network: more margin
    }
    return true;
}

} // namespace voice
