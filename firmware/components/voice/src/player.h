// From the answer queue to the voice for the mixer: initial wait, network gaps, fades, sounds.
#pragma once

#include <atomic>
#include <cstddef>
#include <cstdint>

#include "chain.h"
#include "ring_buffer.h"
#include "sounds.h"

namespace voice {

// One task commands, one fills with write(), only one calls generate().
class Player {
public:
    // Commands.
    void open(int16_t* memory, size_t samples);
    void end() { ending_ = true; }  // nothing more is coming: play what is left
    void stop() { stop_ = true; } // fades out and discards the rest
    bool finished() const { return !running_; }
    void close(); // only if finished(): then the memory is free
    void play(Sound s) { requested_ = s; }
    bool sound_split() const { return chime_.split(); }
    bool sound_active() const { return chime_.active() || requested_ != Sound::None; } // only from the speaker task

    // Network.
    size_t write(const int16_t* pcm, size_t n) { return accepts() ? queue_.write(pcm, n) : 0; }
    size_t space() const { return accepts() ? queue_.room() : 0; }
    size_t queued() const { return queue_.filled(); }

    // kBlock samples at 16 kHz per side. False if it is all silence and there is nothing to do.
    bool generate(float* left, float* right);
    uint32_t underruns() const { return underruns_; }

private:
    bool accepts() const { return running_ && !ending_ && !stop_; }
    void fetch(float* x);

    static constexpr size_t kInitialStock = 16 * 250; // 250 ms
    static constexpr size_t kStockAfterGap = 16 * 400;

    RingBuffer queue_;
    std::atomic<bool> running_{false}, ending_{false}, stop_{false};
    std::atomic<Sound> requested_{Sound::None};
    std::atomic<uint32_t> underruns_{0};
    size_t stock_ = 0, max_stock_ = 0; // open() writes them before running_
    // Only for generate().
    Chime chime_;
    bool flowing_ = false;
};

} // namespace voice
