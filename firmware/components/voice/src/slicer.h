// From chunks of any size, with several channels, to fixed 10 ms blocks.
#pragma once

#include <algorithm>
#include <array>
#include <cstddef>
#include <cstdint>
#include <cstring>

#include "chain.h"

namespace voice {

constexpr size_t kChannels = 4;          // voices separated by the front-end, at most one per microphone
constexpr size_t kPaths = kChannels + 1;   // plus the single one, good when it is not known who is speaking

template <size_t MaxSize> // samples per chunk, per channel
class Slicer {
public:
    void reset() { filled_ = read_count_ = 0; }
    // False if the chunk does not fit: empty with next() first.
    bool add(const int16_t* const* channels, size_t count, size_t n) {
        const size_t rest = filled_ - read_count_;
        if (n > MaxSize || rest >= kBlock) return false;
        for (size_t c = 0; c < count; ++c) {
            std::copy_n(data_[c].begin() + long(read_count_), rest, data_[c].begin());
            std::copy_n(channels[c], n, data_[c].begin() + long(rest));
        }
        read_count_ = 0;
        filled_ = rest + n;
        return true;
    }
    // The next block of each channel, valid until the next add().
    bool next(std::array<const int16_t*, kPaths>& block) {
        if (filled_ - read_count_ < kBlock) return false;
        for (size_t c = 0; c < kPaths; ++c) block[c] = data_[c].data() + read_count_;
        read_count_ += kBlock;
        return true;
    }

private:
    std::array<std::array<int16_t, MaxSize + kBlock>, kPaths> data_{};
    size_t filled_ = 0, read_count_ = 0;
};

} // namespace voice
