// Music at 48 kHz stereo: buffer for network delays, pause, volume and ducking during the dialogue.
#pragma once

#include <atomic>
#include <cstddef>
#include <cstdint>

#include "ring_buffer.h"

namespace voice {

constexpr size_t kOutputBlock = 480; // 10 ms at 48 kHz

// One task commands, one fills with write(), only one calls add().
class Music {
public:
    // even `samples`: the memory belongs to the caller until close().
    void open(int16_t* memory, size_t samples);
    void end() { ending_ = true; }   // plays the buffer and then finishes
    void stop() { stop_ = true; } // fades out and discards the rest
    void pause(bool yes) { pause_ = yes; }
    bool finished() const { return !running_; }
    void close(); // only if finished()

    void volume(float gain) { volume_ = gain; }
    // Music level (0-1) while the conversation is open. It never touches the chosen volume.
    void level_during(float level) { during_ = level; }
    void duck(bool yes) { duck_ = yes; }
    bool ducked() const { return duck_; }
    // All the way to zero, without stopping it: we are listening to the answer to a question, and a song must not be able to confirm.
    void silenced(bool yes) { silenced_ = yes; }

    size_t write(const int16_t* stereo, size_t frames) { return accepts() ? queue_.write(stereo, 2 * frames) / 2 : 0; }
    size_t space() const { return accepts() ? queue_.room() / 2 : 0; }

    // Adds kOutputBlock pairs, already with volume and ducking. False if silent.
    bool add(float* left, float* right);

    bool paused() const { return pause_; }
    uint32_t position_ms() const { return frames_ / 48; }
    uint32_t underruns() const { return underruns_; }

private:
    bool accepts() const { return running_ && !ending_ && !stop_; }
    float ducking_gain();

    RingBuffer queue_;
    std::atomic<bool> running_{false}, ending_{false}, stop_{false}, pause_{false}, duck_{false}, silenced_{false};
    std::atomic<float> volume_{0.0f}, during_{0.1f};
    std::atomic<uint32_t> frames_{0}, underruns_{0};
    size_t stock_ = 0, capacity_ = 0; // open() writes them before running_
    // Only for add().
    float ducking_ = 0;  // 0 = full, 1 = ducked
    float presence_ = 1; // 0 = silenced
    float volume_now_ = 0, last_ = 0;
    bool flowing_ = false;
};

} // namespace voice
