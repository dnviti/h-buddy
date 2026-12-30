// Four microphones in step with the speakers, echo removed by ESP-SR.
#pragma once

#include <atomic>

#include "aligner.h"
#include "esp_afe.h"
#include "esp_audio.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "input.h"
#include "echo_test.h"
#include "resample.h"

namespace voice {

class AfeInput final : public Input {
public:
    AfeInput(Audio& audio, const Aligner& speakers) : audio_(audio), speakers_(speakers) {}
    // True if something changes: takes effect from the next open().
    bool choose(Processing e, uint8_t mics);
    bool open() override;
    void close() override;
    bool read(InputBlock& b) override;
    InputMetrics metrics() override;
    void gain_db(float db) override;
    Recorder& recorder() { return recorder_; }
    bool removes_echo() const override { return afe_.is_open(); }

private:
    static constexpr size_t kMaxChunk = 1024;

    void feed();
    void prepare_block(const int32_t* samples, int16_t* interleaved);

    Audio& audio_;
    const Aligner& speakers_;
    Processing which_ = Processing::Automatic;
    uint8_t count_ = kMics;
    Afe afe_;
    Recorder recorder_;
    TaskHandle_t task_ = nullptr;
    std::atomic<bool> stop_{false};

    // Only for the task that feeds the front-end.
    std::array<Downsample, kMics> down_;   // with the microphones at 48 kHz
    std::array<Lag, kMics> lag_; // with the microphones at 16 kHz
    MicHealth health_;
    std::array<int32_t, kMics * kMicBlock> samples_{};
    std::array<int16_t, Afe::kInputs * (kMaxChunk + kBlock)> chunk_{};
    std::array<float, kMics> energy_{};
    std::array<std::atomic<float>, kMics> level_{};
    std::array<std::atomic<bool>, kMics> alive_{};

    // Only for whoever calls read().
    Slicer<kMaxChunk> slices_;
    size_t channels_ = 1;
    float degrees_ = -1, spare_ = 1;
    std::array<Gain, kPaths> gains_;
    std::array<std::array<int16_t, kBlock>, kChannels> word_{};
    std::array<std::array<int16_t, kBlock>, kPaths> send_{};
};

} // namespace voice
