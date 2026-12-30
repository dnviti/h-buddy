#include "resample.h"

#include <algorithm>
#include <cmath>

namespace voice {

// Sinc with a Blackman window, cut-off at 7 kHz: flat for the voice, and above 9 kHz at least 55 dB down.
const std::array<float, kFilter>& resample_filter() {
    static const auto h = [] {
        std::array<float, kFilter> v{};
        constexpr float pi = 3.14159265f;
        float sum = 0;
        for (size_t i = 0; i < kFilter; ++i) {
            const float t = float(i) - float(kFilter - 1) / 2;
            const float a = 2 * pi * float(i) / float(kFilter - 1);
            const float x = 2 * pi * 7600.0f / 48000.0f * t;
            v[i] = std::sin(x) / x * (0.42f - 0.5f * std::cos(a) + 0.08f * std::cos(2 * a));
            sum += v[i];
        }
        for (float& c : v) c /= sum;
        return v;
    }();
    return h;
}

void Upsample::operator()(const float* x, float* y, size_t n) {
    const auto& h = resample_filter();
    std::copy_n(x, n, row_.begin() + kTaps - 1);
    for (size_t i = 0; i < n; ++i) {
        const float* p = &row_[i + kTaps - 1];
        for (size_t f = 0; f < kRatio; ++f) {
            float s = 0;
            for (size_t k = 0; k < kTaps; ++k) s += h[f + kRatio * k] * *(p - k);
            *y++ = s * float(kRatio);
        }
    }
    std::copy_n(row_.begin() + long(n), kTaps - 1, row_.begin());
}

void Downsample::operator()(const float* x, float* y, size_t n) {
    const auto& h = resample_filter();
    std::copy_n(x, n * kRatio, row_.begin() + kFilter - 1);
    for (size_t i = 0; i < n; ++i) {
        const float* p = &row_[i * kRatio];
        float s = 0;
        for (size_t k = 0; k < kFilter; ++k) s += h[k] * p[k]; // the filter is symmetric
        y[i] = s;
    }
    std::copy_n(row_.begin() + long(n * kRatio), kFilter - 1, row_.begin());
}

void Lag::operator()(const float* x, float* y, size_t n) {
    std::copy_n(queue_.begin(), kDelay, y);
    std::copy_n(x, n - kDelay, y + kDelay);
    std::copy_n(x + n - kDelay, kDelay, queue_.begin());
}

} // namespace voice
