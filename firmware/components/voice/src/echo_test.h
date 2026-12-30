// Echo measurement from the bench: what the speakers play and what each microphone hears are recorded, then compared.
#pragma once

#include <atomic>
#include <cstddef>
#include <cstdint>

#include "chain.h"

namespace voice {

// One task prepares and waits, another (the microphone one) fills.
class Recorder {
public:
    static constexpr size_t kSamples = 51 * kBlock; // half a second at 16 kHz
    // `memory`: channels * kSamples, one channel after the other. It belongs to the caller until ready() or quit().
    void begin(int16_t* memory, size_t channels);
    bool ready() const { return state_ == RecState::Ready; }
    // After the call the copy of a block may still be in progress: wait 20 ms before freeing the memory.
    void quit() { state_ = RecState::Stopped; }
    void block(const int16_t* interleaved); // kBlock samples per channel

private:
    enum class RecState : uint8_t { Stopped, Recording, Ready };
    std::atomic<RecState> state_{RecState::Stopped};
    int16_t* memory_ = nullptr;
    size_t channels_ = 0, taken_ = 0;
};

struct MicEcho {
    bool heard = false;
    float delay_ms = 0;      // relative to the reference; negative = the two are not aligned
    float attenuation_db = 0; // how much less the microphone hears than the digital signal
};
// n samples at 16 kHz for each.
MicEcho measure_echo(const int16_t* reference, const int16_t* mic, size_t n);

} // namespace voice
