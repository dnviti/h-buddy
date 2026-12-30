#include "delay.h"

#include <algorithm>
#include <cmath>
#include <cstring>

namespace voice {
namespace {

constexpr float kWhitening = 0.95f; // raises the treble: the correlation peak becomes narrow
constexpr float kMemory = 0.8f;       // for each onset
constexpr float kOnset = 1.7f;       // only looks where the energy jumps up: the direct sound arrives there, the walls after it
constexpr float kMinCoherence = 0.15f;
constexpr uint8_t kHold = 50;        // blocks: the direction stays valid for half a second
constexpr size_t kChunk = 16;
constexpr float kMaxStep = 0.02f; // samples per chunk: 0.2 per block

// 4-point Lagrange fractional delay: reads `delay` samples before x[i], with 1 <= delay < 2.
struct Fraction {
    float a, b, c, d;
    explicit Fraction(float f) { // f = part beyond 1, between 0 and 1
        const float m1 = f + 1, z = f, p1 = f - 1, p2 = f - 2;
        a = -z * p1 * p2 / 6;
        b = m1 * p1 * p2 / 2;
        c = -m1 * z * p2 / 2;
        d = m1 * z * p1 / 6;
    }
    float operator()(const float* x) const { return a * x[0] + b * x[-1] + c * x[-2] + d * x[-3]; }
};

} // namespace

void Delay::reset() { *this = Delay{}; }

float Delay::degrees() const {
    return -std::asin(std::clamp(delay_ / kMaxDelay, -1.0f, 1.0f)) * 57.29578f;
}

void Delay::estimate(const float* left, const float* right, size_t n) {
    constexpr size_t kEdge = 2 * kShifts;
    float s[kEdge + kMax], d[kEdge + kMax];
    std::memcpy(s, white_l_.data(), sizeof white_l_);
    std::memcpy(d, white_r_.data(), sizeof white_r_);
    float el = 0, er = 0;
    for (size_t i = 0; i < n; ++i) {
        s[kEdge + i] = left[i] - kWhitening * last_l_;
        d[kEdge + i] = right[i] - kWhitening * last_r_;
        last_l_ = left[i];
        last_r_ = right[i];
        el += s[kEdge + i] * s[kEdge + i];
        er += d[kEdge + i] * d[kEdge + i];
    }
    const bool onset = el + er > kOnset * recent_;
    recent_ = 0.8f * recent_ + 0.2f * (el + er);
    if (valid_ > 0) --valid_;
    if (onset) update(s, d, n, el, er);
    std::memcpy(white_l_.data(), s + n, sizeof white_l_);
    std::memcpy(white_r_.data(), d + n, sizeof white_r_);
}

void Delay::update(const float* s, const float* d, size_t n, float el, float er) {
    energy_l_ = kMemory * energy_l_ + el;
    energy_r_ = kMemory * energy_r_ + er;
    size_t best = 0;
    for (size_t k = 0; k < correlation_.size(); ++k) {
        const float* a = s + kShifts;
        const float* b = d + k;
        float c = 0;
        for (size_t i = 0; i < n; ++i) c += a[i] * b[i];
        correlation_[k] = kMemory * correlation_[k] + c;
        if (correlation_[k] > correlation_[best]) best = k;
    }
    coherence_ = correlation_[best] / std::sqrt(energy_l_ * energy_r_ + 1e-12f);
    if (coherence_ < kMinCoherence || best == 0 || best + 1 == correlation_.size()) return;
    valid_ = kHold;
    // The maximum falls between two samples: parabola through the three nearby points.
    const float p = correlation_[best - 1], q = correlation_[best], r = correlation_[best + 1];
    const float curve = p - 2 * q + r;
    const float part = curve < 0 ? 0.5f * (p - r) / curve : 0.0f;
    delay_ = std::clamp(float(best) - kShifts + part, -kMaxDelay, kMaxDelay);
}

void Delay::process(const float* left, const float* right, float* sum, size_t n, bool listening) {
    n = std::min(n, kMax);
    if (listening) {
        estimate(left, right, n);
    } else {
        recent_ *= 0.8f; // after a pause the first sound is an onset again
        if (valid_ > 0) --valid_;
    }

    std::memcpy(row_l_.data() + kHistory, left, n * sizeof(float));
    std::memcpy(row_r_.data() + kHistory, right, n * sizeof(float));
    // The delay changes in small steps within the block, so no clicks are heard.
    for (size_t start = 0; start < n; start += kChunk) {
        applied_ += std::clamp(delay_ - applied_, -kMaxStep, kMaxStep);
        // The channel that arrives first is delayed; the other one only has the fixed one-sample delay.
        const bool left_first = applied_ >= 0;
        const float r = std::fabs(applied_);
        const auto whole = static_cast<size_t>(r);
        const Fraction fraction(r - float(whole));
        const float* moved = (left_first ? row_l_ : row_r_).data() + kHistory - whole;
        const float* steady = (left_first ? row_r_ : row_l_).data() + kHistory - 1;
        const size_t stop_at = std::min(start + kChunk, n);
        for (size_t i = start; i < stop_at; ++i) sum[i] = 0.5f * (steady[i] + fraction(moved + i));
    }
    std::memmove(row_l_.data(), row_l_.data() + n, kHistory * sizeof(float));
    std::memmove(row_r_.data(), row_r_.data() + n, kHistory * sizeof(float));
}

} // namespace voice
