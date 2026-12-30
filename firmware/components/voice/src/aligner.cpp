#include "aligner.h"

#include <cmath>
#include <cstring>

namespace voice {

void Aligner::play(uint32_t when, const int16_t* pcm) {
    Slot& p = slots_[when % kSlots];
    const Locked c(lock_);
    p.when = when;
    p.full = true;
    std::memcpy(p.pcm.data(), pcm, sizeof p.pcm);
}

void Aligner::take(uint32_t when, int16_t* pcm) const {
    const Slot& p = slots_[when % kSlots];
    const Locked c(lock_);
    if (p.full && p.when == when) std::memcpy(pcm, p.pcm.data(), sizeof p.pcm);
    else std::memset(pcm, 0, sizeof p.pcm);
}

void Aligner::reset() {
    const Locked c(lock_);
    for (Slot& p : slots_) p.full = false;
}

MeasuredDelay measure_delay(const int16_t* reference, const int16_t* mic, size_t n, int maximum) {
    MeasuredDelay r;
    if (maximum < 0 || n <= size_t(maximum)) return r;
    const size_t usable = n - size_t(maximum);
    double er = 0;
    for (size_t i = 0; i < usable; ++i) er += double(reference[i]) * reference[i];
    double em = 0;
    for (size_t i = 0; i < usable; ++i) em += double(mic[i]) * mic[i];
    for (int k = 0; k <= maximum; ++k) {
        int64_t c = 0;
        for (size_t i = 0; i < usable; ++i) c += int32_t(reference[i]) * mic[i + size_t(k)];
        const float f = er > 0 && em > 0 ? float(std::fabs(double(c)) / std::sqrt(er * em)) : 0.0f;
        if (f > r.confidence) r = {k, f};
        // The microphone window slides by one sample.
        const double leaving = mic[size_t(k)], enters = k < maximum ? mic[usable + size_t(k)] : 0;
        em += enters * enters - leaving * leaving;
    }
    return r;
}

} // namespace voice
