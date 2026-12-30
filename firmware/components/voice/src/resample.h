// From 16 to 48 kHz and back, with the same filter: voice towards the speakers and reference for removing the echo.
#pragma once

#include <array>
#include <cstddef>

namespace voice {

constexpr size_t kRatio = 3;
constexpr size_t kTaps = 16;                    // per phase
constexpr size_t kMaxResample = 160;       // samples at 16 kHz at a time
constexpr size_t kFilter = kTaps * kRatio;   // delay: 24 samples at 48 kHz, 0.5 ms

const std::array<float, kFilter>& resample_filter();

class Upsample {
public:
    // n samples at 16 kHz, 3n at 48 kHz.
    void operator()(const float* x, float* y, size_t n);
    void reset() { row_.fill(0); }

private:
    std::array<float, kTaps - 1 + kMaxResample> row_{};
};

class Downsample {
public:
    // 3n samples at 48 kHz, n at 16 kHz.
    void operator()(const float* x, float* y, size_t n);

private:
    std::array<float, kFilter - 1 + kMaxResample * kRatio> row_{};
};

// For samples that already arrive at 16 kHz: the same delay as Downsample, so microphones and reference stay in step.
class Lag {
public:
    void operator()(const float* x, float* y, size_t n); // n at least kDelay

private:
    static constexpr size_t kDelay = kTaps / 2;
    std::array<float, kDelay> queue_{};
};

} // namespace voice
