// The ESP-SR 3.0 front-end: removes the echo using the digital reference and uses up to four microphones. A single wrapper for the
// two processing modes, so they can be compared on the same board and with the same sounds.
#pragma once

#include <array>
#include <cstddef>
#include <cstdint>

#include "slicer.h"
#include "esp_afe_sr_iface.h"
#include "esp_err.h"

namespace voice {

enum class Processing : uint8_t {
    Automatic,
    FarVoice,  // FAR_FIELD + AECNET1: a single voice, residual echo removed by a neural network
    SeparateVoices, // MIMO: one voice per direction
};

class Afe {
public:
    static constexpr size_t kFitted = 4;
    static constexpr size_t kInputs = kFitted + 1; // all the fitted microphones and the reference, interleaved
    struct Output {
        size_t channels = 0;                    // separated voices
        size_t n = 0;                         // samples per path
        std::array<const int16_t*, kPaths> paths{}; // path `channels` is the single one
        float degrees = -1;                     // where the chosen voice comes from; -1 = unknown
        float spare = 1;                    // free space in the internal queue, 0-1
    };

    // `mics`: 4, 3 or 2. The others stay fitted but do not enter the computations.
    esp_err_t open(Processing which, uint8_t mics);
    static bool in_use(size_t mic, uint8_t count);
    void close();
    bool is_open() const { return data_ != nullptr; }
    Processing processing() const { return which_; }
    size_t samples_per_step() const { return per_step_; }
    void feed(const int16_t* interleaved) { iface_->feed(data_, interleaved); }
    bool fetch(Output& r, uint32_t wait_ms);

private:
    const esp_afe_sr_iface_t* iface_ = nullptr;
    esp_afe_sr_data_t* data_ = nullptr;
    Processing which_ = Processing::Automatic;
    size_t per_step_ = 0;
};

} // namespace voice
