#include "resample.h"

#include <cmath>
#include <cstring>

Resampler::Resampler() {
    constexpr double PI = 3.14159265358979323846;
    constexpr double CUTOFF = 0.5 * PHASES / STEP * 0.94; // cycles per sample at 48 kHz: about 20.7 kHz
    for (int f = 0; f < PHASES; f++) {
        double p[WEIGHTS], sum = 0;
        for (int k = 0; k < WEIGHTS; k++) {
            // Weight of the sample k places old, for an instant that falls f/147 after the last "centre".
            const double x = k - (WEIGHTS / 2 - 1) - 1 + static_cast<double>(f) / PHASES;
            const double sinc = fabs(x) < 1e-9 ? 2 * CUTOFF : sin(2 * PI * CUTOFF * x) / (PI * x);
            const double u = x / (WEIGHTS / 2.0);
            const double window = fabs(u) >= 1 ? 0 : 0.42 + 0.5 * cos(PI * u) + 0.08 * cos(2 * PI * u);
            sum += p[k] = sinc * window;
        }
        int rest = 32767, max = 0;
        for (int k = 0; k < WEIGHTS; k++) {
            weights_[f][k] = static_cast<int16_t>(lround(p[k] / sum * 32767));
            rest -= weights_[f][k];
            if (weights_[f][k] > weights_[f][max]) max = k;
        }
        weights_[f][max] += rest; // equal gain in every phase: without it a whistle can be heard
    }
    reset();
}

void Resampler::reset() {
    memset(history_, 0, sizeof history_);
    position_ = 0;
    phase_ = 0;
}

void Resampler::push(const int16_t* frame) {
    position_ = position_ == 0 ? WEIGHTS - 1 : position_ - 1;
    for (int c = 0; c < 2; c++) history_[c][position_] = history_[c][position_ + WEIGHTS] = frame[c];
}

void Resampler::produce(const int16_t* input, int16_t* output, size_t n) {
    for (; n; n--) {
        for (phase_ += STEP; phase_ >= PHASES; phase_ -= PHASES) {
            push(input);
            input += 2;
        }
        for (int c = 0; c < 2; c++) {
            const int16_t *s = history_[c] + position_, *p = weights_[phase_];
            int64_t sum = 1 << 14;
            for (int k = 0; k < WEIGHTS; k++) sum += static_cast<int32_t>(s[k]) * p[k];
            sum >>= 15;
            *output++ = static_cast<int16_t>(sum > 32767 ? 32767 : sum < -32768 ? -32768 : sum);
        }
    }
}
