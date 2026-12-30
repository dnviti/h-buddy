#include "player.h"

#include <algorithm>
#include <array>

namespace voice {
void Player::open(int16_t* memory, size_t samples) {
    queue_.attach(memory, samples);
    max_stock_ = std::min(kStockAfterGap, samples * 3 / 4);
    stock_ = std::min(kInitialStock, max_stock_);
    ending_ = false;
    stop_ = false;
    running_ = true;
}

void Player::close() {
    running_ = false;
    queue_.detach();
}

// A block of voice, or silence. The edges are always faded: never a step in the speakers.
void Player::fetch(float* x) {
    std::fill_n(x, kBlock, 0.0f);
    if (!running_) {
        flowing_ = false;
        return;
    }
    const bool stopping = stop_, ending = ending_; // before the queue: what is there now is already in
    const size_t filled = queue_.filled();
    if (!flowing_ && (stopping || filled < (ending ? 1 : stock_))) {
        if (stopping || ending) running_ = false;
        return;
    }
    // Last safe block: fade out here, without waiting for the queue to run empty halfway.
    const bool last = stopping || filled <= kBlock || (!ending && filled < 2 * kBlock);
    std::array<int16_t, kBlock> pcm;
    const size_t n = queue_.read(pcm.data(), kBlock);
    for (size_t i = 0; i < n; ++i) {
        float g = flowing_ ? 1.0f : float(i) / float(kBlock);
        if (last) g = std::min(g, float(n - 1 - i) / float(n));
        x[i] = float(pcm[i]) * g / 32768.0f;
    }
    flowing_ = !last;
    if (!last) return;
    if (stopping || (ending && filled <= kBlock)) {
        running_ = false;
    } else {
        ++underruns_;
        stock_ = max_stock_; // slow network: more margin from now on
    }
}

bool Player::generate(float* left, float* right) {
    const Sound s = requested_.exchange(Sound::None);
    if (s != Sound::None) chime_.begin(s);
    const bool busy = running_ || chime_.active();
    fetch(left);
    std::copy_n(left, kBlock, right);
    if (chime_.active()) chime_.add(left, right, kBlock);
    return busy;
}

} // namespace voice
