// Where the already cleaned voice comes from. Behind it there can be this component's simple chain (no
// echo cancellation), the ESP-SR front-end that removes the echo and separates the voices, or the test audio.
#pragma once

#include <array>
#include <cstddef>
#include <cstdint>

#include "slicer.h"
#include "chain.h"

namespace voice {

// A 10 ms block; the pointers are valid until the next read().
struct InputBlock {
    size_t channels = 0;                            // separated voices: 1 if the front-end gives only one
    std::array<const int16_t*, kChannels> word{}; // one per voice, for the wake word model
    std::array<const int16_t*, kPaths> send{};     // the same ones for the assistant; path `channels` is the single one
};

struct InputMetrics {
    uint8_t mic_count = 0;    // how many there are on this board
    std::array<bool, kChannels> alive{};
    std::array<bool, kChannels> used{}; // enter the processing
    std::array<float, kChannels> level_db{-90.0f, -90.0f, -90.0f, -90.0f};
    float degrees = 0;
    bool direction = false;
    uint32_t lost = 0;       // samples that nobody read in time
    float spare = 1;        // minimum free space in the front-end queue since the last read, 0-1
};

class Input {
public:
    virtual bool open() = 0;
    virtual void close() = 0;
    // Waits for the next block, at most a few tens of milliseconds. False if nothing has arrived.
    virtual bool read(InputBlock& b) = 0;
    virtual InputMetrics metrics() = 0;
    virtual void gain_db(float) {}

    // With the echo removed the wake word is listened for even while the speakers play.
    virtual bool removes_echo() const { return false; }

protected:
    ~Input() = default;
};

} // namespace voice
