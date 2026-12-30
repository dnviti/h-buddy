// Microphones and speakers on the board. Two builds, same interface:
//  - esp_audio_two_buses.cpp: two microphones at 16 kHz and speakers at 48 kHz on two separate buses (HW-394 test bench);
//  - esp_audio_pdm.cpp: four PDM microphones and speakers at 48 kHz, clocks from the same APLL (ESP32-S31).
#pragma once

#include <array>
#include <atomic>
#include <cstddef>
#include <cstdint>

#include "driver/i2s_std.h"
#include "esp_err.h"
#include "chain.h"
#include "block_counter.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "music.h"
#include "resample.h"
#include "sdkconfig.h"

namespace voice {

#if CONFIG_VOICE_AFE
constexpr size_t kMics = 4;
constexpr size_t kMicBlock = kOutputBlock; // 10 ms at 48 kHz
#else
constexpr size_t kMics = 2;
constexpr size_t kMicBlock = kBlock; // 10 ms at 16 kHz
#endif

class Audio {
public:
    esp_err_t open(); // the microphones stay off: mics(true) turns them on
    void close();
    bool is_open() const { return mics_ != nullptr; }

    // Stops or restarts their clock; the speakers do not notice.
    void mics(bool on);
    bool mics_on() const { return mics_on_; }
    // 10 ms interleaved, 24 bits at the top: at most kMics * kMicBlock samples. False if nothing arrives in time.
    bool read(int32_t* samples);
    uint32_t heard() const { return heard_; } // number of the block just read
    uint32_t lost() const { return lost_; }
#if CONFIG_VOICE_AFE
    // Microphone clock at 2.048 MHz instead of 3.072, for long wires: takes effect from the next open().
    void reduced_clock(bool yes) { reduced_wanted_ = yes; }
    bool needs_reopen() const { return is_open() && reduced_ != reduced_wanted_; }
    size_t ratio() const { return reduced_ ? 1 : kRatio; } // the samples arrive at 16 kHz times this number
#endif

    // Speakers, from another task. Without a clock the MAX98357A goes to sleep by itself.
    void power_on();
    void power_off();
    bool powered() const { return powered_; }
    bool write(const int16_t* stereo); // kOutputBlock pairs; waits until there is room
    uint32_t play_block() const { return play_block_; } // in which block what has just been written will come out

private:
    i2s_chan_handle_t mics_ = nullptr, speakers_ = nullptr;
    std::atomic<uint32_t> lost_{0}, skipped_{0};
    uint32_t read_count_ = 0, heard_ = 0;
    uint32_t written_ = 0, play_block_ = 0;
    bool powered_ = false;
    static constexpr uint8_t kWarmup = 10; // blocks: as soon as the clock starts the microphones give random values
    std::atomic<bool> mics_on_{false};
    uint8_t warmup_ = 0;
#if CONFIG_VOICE_AFE
    BlockCounter mic_counter_, speaker_counter_; // only of the controller's notifications
    std::atomic<uint32_t> out_count_{0}, late_{0}; // blocks already played; delay of the last notification
    std::atomic<TaskHandle_t> waiter_{nullptr}; // who is waiting for the start of the next speaker block
    bool reduced_ = false, reduced_wanted_ = false;
#endif
};

} // namespace voice
