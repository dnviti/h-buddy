// How many 10 ms blocks have really gone by. While the flash is being written the audio controller's notifications wait, and several blocks
// leave only one of them: by counting notifications, echo and reference would stay out of step for ever. The clock, instead, does not skip.
#pragma once

#include <cstdint>

namespace voice {

class BlockCounter {
public:
    static constexpr int64_t kPeriod = 10'000; // microseconds

    // The controller starts at the instant `us`.
    void start_at(int64_t us) {
        expected_ = us;
        late_ = 0;
    }
    // A notification at the instant `us`: returns the blocks finished since the previous notification. Zero corrects a block counted in advance.
    int32_t notification(int64_t us) {
        const int64_t elapsed = us - expected_ + kTolerance;
        const int64_t n = elapsed > 0 ? elapsed / kPeriod : 0;
        expected_ += n * kPeriod;
        const int64_t offset_us = us - expected_;
        // Notifications only arrive late: the most punctual one sets the pace, and the drift between the two clocks is followed slowly.
        expected_ += offset_us < kTolerance ? (offset_us < 0 ? offset_us : offset_us / 32) : 1;
        late_ = static_cast<uint32_t>(us - expected_);
        return static_cast<int32_t>(n);
    }
    uint32_t late() const { return late_; } // delay of the last notification, in microseconds

private:
    static constexpr int64_t kTolerance = 100;
    int64_t expected_ = 0;
    uint32_t late_ = 0;
};

} // namespace voice
