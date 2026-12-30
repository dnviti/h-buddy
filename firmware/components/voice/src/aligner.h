// Echo reference aligned to the microphones. Speakers and microphones work on the same clock: every block has a
// sequence number, and that is enough. If a block is skipped, the numbers skip with it and the alignment stays right.
#pragma once

#include <array>
#include <cstddef>
#include <cstdint>

#include "chain.h"
#include "ring_buffer.h"

namespace voice {

class Aligner {
public:
    // Who plays: `when` is the number of the block in which these samples will leave the speakers.
    void play(uint32_t when, const int16_t* pcm);
    // Who listens: what the speakers were playing in block `when`; zeros if nothing.
    void take(uint32_t when, int16_t* pcm) const;
    void reset();

private:
    static constexpr size_t kSlots = 16; // 160 ms: more than the speaker queue
    struct Slot {
        uint32_t when = 0;
        bool full = false;
        std::array<int16_t, kBlock> pcm{};
    };
    mutable SpinLock lock_;
    std::array<Slot, kSlots> slots_{};
};

// Delay of the microphone relative to the reference, in samples, searched between 0 and `max_value`. Used to check
// the alignment on the real board. `confidence` is the correlation peak, between 0 and 1.
struct MeasuredDelay {
    int samples = 0;
    float confidence = 0;
};
MeasuredDelay measure_delay(const int16_t* reference, const int16_t* mic, size_t n, int maximum);

} // namespace voice
