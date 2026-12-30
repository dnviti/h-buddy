#include "echo_test.h"

#include <cmath>

#include "aligner.h"

namespace voice {

void Recorder::begin(int16_t* memory, size_t channels) {
    memory_ = memory;
    channels_ = channels;
    taken_ = 0;
    state_ = RecState::Recording;
}

void Recorder::block(const int16_t* interleaved) {
    if (state_ != RecState::Recording) return;
    for (size_t c = 0; c < channels_; ++c) {
        int16_t* p = memory_ + c * kSamples + taken_;
        for (size_t i = 0; i < kBlock; ++i) p[i] = interleaved[channels_ * i + c];
    }
    taken_ += kBlock;
    if (taken_ < kSamples) return;
    RecState expected = RecState::Recording; // if meanwhile they asked to stop, it stays stopped
    state_.compare_exchange_strong(expected, RecState::Ready);
}

MicEcho measure_echo(const int16_t* reference, const int16_t* mic, size_t n) {
    constexpr int kLead = 64, kSearch = 800; // from -4 to +46 ms
    constexpr float kMinConfidence = 0.1f;      // with this duration chance alone reaches about 0.05
    MicEcho e;
    if (n <= size_t(kLead + kSearch)) return e;
    const MeasuredDelay r = measure_delay(reference + kLead, mic, n - kLead, kSearch);
    if (r.confidence < kMinConfidence) return e;
    double er = 0, em = 0;
    for (size_t i = 0; i < n; ++i) {
        er += double(reference[i]) * reference[i];
        em += double(mic[i]) * mic[i];
    }
    e.heard = true;
    e.delay_ms = float(r.samples - kLead) / 16.0f;
    e.attenuation_db = float(10 * std::log10(er / em));
    return e;
}

} // namespace voice
