// Memory and peripherals of the voice: opening, closing, change of processing, real-time check.
#include <algorithm>
#include <utility>

#include "esp_heap_caps.h"
#include "esp_log.h"
#include "esp_timer.h"
#include "esp_voice.h"

namespace voice {
namespace {

constexpr const char* TAG = "voice";
constexpr uint32_t kInternal = MALLOC_CAP_INTERNAL | MALLOC_CAP_8BIT;
constexpr uint32_t kExternal = MALLOC_CAP_SPIRAM | MALLOC_CAP_8BIT;
constexpr size_t kInternalForOthers = 160 * 1024;

} // namespace

// Work of the two cores, lost blocks and full queues, every 5 seconds.
void Voice::watch_time(uint32_t now) {
    static std::array<uint32_t, 2> idle_before{};
    static uint32_t lost_before = 0, gaps_before = 0;
    static float spare = 1;
    spare = std::min(spare, input_metrics_.spare);
    const uint32_t elapsed = now - window_since_;
    if (elapsed < 5000) return;
    const bool valid = window_since_ != 0 && elapsed < 10000; // after a long pause the figures do not count
    window_since_ = now;
    Window f;
    for (size_t c = 0; c < 2; ++c) {
        TaskStatus_t idle_status;
        vTaskGetInfo(xTaskGetIdleTaskHandleForCore(BaseType_t(c)), &idle_status, pdFALSE, eRunning);
        const auto idle_time = static_cast<uint32_t>(idle_status.ulRunTimeCounter);
        f.core[c] = static_cast<uint8_t>(100 - std::min<uint32_t>((idle_time - idle_before[c]) / (elapsed * 10), 100));
        idle_before[c] = idle_time;
    }
    f.lost = audio_.lost() - lost_before;
    f.gaps = gaps_ - gaps_before;
    f.spare = std::exchange(spare, 1.0f);
    lost_before += f.lost;
    gaps_before += f.gaps;
    if (!valid) return;
    window_ = f;
    const Pace before = realtime_.pace(), current = realtime_.update(f);
    if (current == before) return;
    constexpr const char* kNames[] = {"keeps up", "is at the limit", "does NOT keep up: use fewer microphones"};
    ESP_LOGW(TAG, "real time: %s. Core %u%% and %u%%, lost blocks %u, speaker gaps %u, free queue %.0f%%", kNames[size_t(current)], f.core[0], f.core[1],
             unsigned(f.lost), unsigned(f.gaps), double(f.spare * 100));
}

// From the dialogue. Off: clock stopped, processing closed, no voice left in memory. On: on the next round, because opening
// the processing takes about a second and whoever gave the command is waiting for an answer.
void Voice::mics(bool on) {
    power_on_pending_ = on;
    ESP_LOGI(TAG, "microphones %s", on ? "on" : "off");
    if (on) {
        mics_alive_ = true; // not yet judged
        judged_ = false;
        return;
    }
    audio_.mics(false);
    if (input_open_) input_.close();
    input_open_ = false;
    words_.close();
    chunk_.fill(0);
    chunk_full_ = false;
    for (RingBuffer& u : last_) {
        u.clear();
        while (u.write(chunk_.data(), kChunk) == kChunk) {}
        u.clear();
    }
    confidence_ = 0;
    input_metrics_.level_db.fill(-90.0f);
    input_metrics_.direction = false;
    input_metrics_.spare = 1;
}

// Microphones switched on, other processing or other number of microphones: about a second without listening.
void Voice::reopen_input() {
    reopen_pending_ = power_on_pending_ = false;
    if (!audio_.is_open() || dialogue_.muted()) return;
    audio_.mics(false);
    if (input_open_) input_.close();
    words_.close();
    open_input();
}

void Voice::open_input() {
    input_open_ = input_.open();
    if (input_open_) audio_.mics(true); // last: from here on someone is reading
    mics_on_since_ = static_cast<uint32_t>(esp_timer_get_time() / 1000);
    judged_ = false;
    mics_alive_ = input_open_;
    realtime_.reset();
    window_since_ = 0;
}

bool Voice::resume() {
    // The models run better in internal memory, but Wi-Fi, Bluetooth and the front-end need it more.
    const bool internal = kSharedMemory || heap_caps_get_free_size(kInternal) > kModels * kPerModel + kInternalForOthers;
    model_memory_ = internal ? static_cast<uint8_t*>(heap_caps_aligned_alloc(16, kModels * kPerModel, kInternal)) : nullptr;
    if (model_memory_ == nullptr && !kSharedMemory)
        model_memory_ = static_cast<uint8_t*>(heap_caps_aligned_alloc(16, kModels * kPerModel, kExternal));
    if constexpr (kSharedMemory) {
        answer_memory_ = reinterpret_cast<int16_t*>(model_memory_);
        answer_samples_ = kPerModel / sizeof(int16_t);
    } else {
#if CONFIG_VOICE_AFE
        answer_memory_ = static_cast<int16_t*>(heap_caps_malloc(kAnswerSamples * sizeof(int16_t), kExternal));
        answer_samples_ = kAnswerSamples;
#endif
    }
    if (model_memory_ == nullptr || answer_memory_ == nullptr) {
        ESP_LOGE(TAG, "not enough memory for the voice");
        if (!kSharedMemory) heap_caps_free(answer_memory_);
        heap_caps_free(model_memory_);
        model_memory_ = nullptr;
        answer_memory_ = nullptr;
        return false;
    }
    all_released_ = false;
    speakers_free_ = false;
    model_fault_ = false;
    aligner_.reset();
    const esp_err_t e = audio_.open();
    if (e != ESP_OK) ESP_LOGE(TAG, "microphones and speakers not started: %s", esp_err_to_name(e));
    // Without the front-end everything else remains: answers to typed questions and music.
    if (e == ESP_OK && !dialogue_.muted()) open_input();
    reopen_pending_ = power_on_pending_ = false;
    wake_speakers();
    return true;
}

void Voice::release_all() {
    if (answer_open_) mixer_.voice().stop();
    mixer_.music().stop();
    // The speaker task fades out and stops: until it says so, the memory is still in use.
    for (int i = 0; i < 50 && !speakers_free_; ++i) vTaskDelay(pdMS_TO_TICKS(10));
    if (!speakers_free_) return;
    audio_.mics(false);
    if (input_open_) input_.close();
    input_open_ = false;
    audio_.close();
    mixer_.voice().close();
    answer_open_ = answer_stale_ = answer_wanted_ = false;
    release_music();
    words_.release();
    if (!kSharedMemory) heap_caps_free(answer_memory_);
    heap_caps_free(model_memory_);
    model_memory_ = nullptr;
    answer_memory_ = nullptr;
    all_released_ = music_memory_ == nullptr;
}

#if CONFIG_VOICE_AFE
bool Voice::test_echo(std::array<MicEcho, kMics>& results) {
    if (listen_task_ == nullptr || halted() || !input_.removes_echo() || dialogue_.muted() || mixer_.music().ducked()) return false;
    constexpr size_t kEchoChannels = kMics + 1;
    auto* memory = static_cast<int16_t*>(heap_caps_malloc(kEchoChannels * Recorder::kSamples * sizeof(int16_t), kExternal));
    if (memory == nullptr) return false;
    mixer_.play_fixed(Sound::Noise);
    wake_speakers();
    vTaskDelay(pdMS_TO_TICKS(500)); // the speakers start, the room fills up
    Recorder& r = input_.recorder();
    r.begin(memory, kEchoChannels);
    for (int i = 0; i < 100 && !r.ready(); ++i) vTaskDelay(pdMS_TO_TICKS(10));
    const bool did = r.ready();
    r.quit();
    vTaskDelay(pdMS_TO_TICKS(20));
    if (did) {
        const int16_t* reference = memory + kMics * Recorder::kSamples;
        for (size_t c = 0; c < kMics; ++c) {
            results[c] = measure_echo(reference, memory + c * Recorder::kSamples, Recorder::kSamples);
            vTaskDelay(1); // long computations: whoever is waiting gets some breathing room
        }
    }
    heap_caps_free(memory);
    return did;
}
#endif

} // namespace voice
