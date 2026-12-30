#include "esp_voice.h"

#include <algorithm>
#include <cstring>

#include "driver/gpio.h"
#include "esp_heap_caps.h"
#include "esp_log.h"
#include "models.h"

namespace voice {
namespace {

constexpr const char* TAG = "voice";
// Speakers before everything else: they do little work and cannot be late. With the ESP-SR front-end a single core is not enough: it stays on the
// audio core (priority 13) and listening moves to the other one, below Wi-Fi and Bluetooth but above page and services.
constexpr UBaseType_t kSpeakerPriority = 14, kListenPriority = 11;
constexpr int kListenCore = BOARD_ECHO ? CORE_NETWORK : CORE_AUDIO;
constexpr uint32_t kListenStack = 6144, kSpeakerStack = 4608;
constexpr size_t kBeforeWakeWord = 16 * 250; // the wake word is already over when it triggers: it is recovered from here
constexpr size_t kBeforeButton = 16 * 200;

// The music takes what it finds: one second with the PSRAM, otherwise from 146 to 62 ms.
#if CONFIG_VOICE_AFE
constexpr size_t kMusicMemories[] = {192 * 1024};
constexpr uint32_t kMusicCaps = MALLOC_CAP_SPIRAM | MALLOC_CAP_8BIT;
#else
constexpr size_t kMusicMemories[] = {28 * 1024, 20 * 1024, 12 * 1024};
constexpr uint32_t kMusicCaps = MALLOC_CAP_INTERNAL | MALLOC_CAP_8BIT;
#endif

} // namespace

// ------------------------------------------------------------------ start and commands from outside

esp_err_t Voice::start(const VoiceConfig& c) {
    if (listen_task_ != nullptr) return ESP_ERR_INVALID_STATE;
    mute_wanted_ = c.muted;
    dialogue_.muted_at_start(c.muted);
    for (RingBuffer& u : last_) {
        auto* m = static_cast<int16_t*>(heap_caps_malloc_prefer(kLast * sizeof(int16_t), 2, MALLOC_CAP_SPIRAM, MALLOC_CAP_INTERNAL));
        if (m == nullptr) return ESP_ERR_NO_MEM;
        u.attach(m, kLast);
    }
    // With a single echo reference the two speakers must play the same thing.
    mixer_.mono(BOARD_ECHO);
    apply(c);
    message_queue_ = xQueueCreate(12, sizeof(Message));
    button_queue_ = xQueueCreate(1, sizeof(ButtonReply));
    button_mutex_ = xSemaphoreCreateMutex();
    music_mutex_ = xSemaphoreCreateMutex();
    if (message_queue_ == nullptr || button_queue_ == nullptr || button_mutex_ == nullptr || music_mutex_ == nullptr) return ESP_ERR_NO_MEM;
    const auto create = [this](TaskFunction_t f, const char* name, uint32_t stack, UBaseType_t p, TaskHandle_t* t, int core) {
        return xTaskCreatePinnedToCore(f, name, stack, this, p, t, core) == pdPASS;
    };
    if (!create([](void* v) { static_cast<Voice*>(v)->speaker_loop(); }, "voice_speakers", kSpeakerStack, kSpeakerPriority, &speaker_task_, CORE_AUDIO) ||
        !create([](void* v) { static_cast<Voice*>(v)->listen_loop(); }, "voice_listen", kListenStack, kListenPriority, &listen_task_, kListenCore)) {
        return ESP_ERR_NO_MEM;
    }
#if CONFIG_VOICE_AFE && CONFIG_VOICE_TEST
    test_comparison_start();
#endif
    return ESP_OK;
}

void Voice::post(Event e) {
    if (message_queue_ == nullptr) return;
    const Message m{Kind::Event, e, false, 0, {}};
    // If it is full the task is stuck: the dialogue's maximum times put everything right.
    if (xQueueSend(message_queue_, &m, 0) != pdTRUE) ESP_LOGW(TAG, "message queue full");
}

Press Voice::button(bool remote) {
    if (message_queue_ == nullptr || xSemaphoreTake(button_mutex_, pdMS_TO_TICKS(300)) != pdTRUE) return Press::Busy;
    const Message m{Kind::Button, Event::Stop, remote, ++presses_, {}};
    Press result = Press::Busy;
    waiting_ = m.number;
    if (xQueueSend(message_queue_, &m, 0) == pdTRUE) {
        const TickType_t start = xTaskGetTickCount();
        ButtonReply r;
        for (TickType_t elapsed = 0; elapsed < pdMS_TO_TICKS(300); elapsed = xTaskGetTickCount() - start) {
            if (xQueueReceive(button_queue_, &r, pdMS_TO_TICKS(300) - elapsed) != pdTRUE) break;
            if (r.number != m.number) continue;
            result = r.result;
            break;
        }
    }
    waiting_ = 0; // a press left in the queue must not start listening after "busy" has been answered
    xSemaphoreGive(button_mutex_);
    return result;
}

void Voice::configure(const VoiceConfig& c) {
    if (message_queue_ == nullptr) return;
    const Message m{Kind::Config, Event::Stop, false, 0, c};
    if (xQueueSend(message_queue_, &m, pdMS_TO_TICKS(100)) != pdTRUE) ESP_LOGW(TAG, "configuration not applied");
}

void Voice::volume(uint8_t percent) {
    volume_ = std::min<uint8_t>(percent, 100);
    mixer_.volume(static_cast<uint8_t>((volume_ * max_volume_ + 50) / 100), music_volume_);
}

void Voice::test_sound(const char* name) {
    const auto e = [name](const char* other) { return std::strcmp(name, other) == 0; };
    const Sound tone = e("tone_left") ? Sound::ToneLeft : e("tone_right") ? Sound::ToneRight : e("tone_both") ? Sound::ToneBoth : Sound::None;
    if (tone != Sound::None) {
        mixer_.play_fixed(tone);
        wake_speakers();
        return;
    }
    const Sound s = e("listening") ? Sound::Listening : e("done") ? Sound::Done : e("error") ? Sound::Error : Sound::Test;
    play(s, false);
}

void Voice::updating(bool in_progress) {
    if (listen_task_ == nullptr) return;
    halted_ = in_progress;
    if (!in_progress) return;
    wake_speakers();
    for (int i = 0; i < 200 && !all_released_; ++i) vTaskDelay(pdMS_TO_TICKS(10));
    if (!all_released_) ESP_LOGW(TAG, "audio not released in time");
}

VoiceMetrics Voice::metrics() const {
    portENTER_CRITICAL(&metrics_lock_);
    const VoiceMetrics m = metrics_;
    portEXIT_CRITICAL(&metrics_lock_);
    return m;
}

void Voice::apply(const VoiceConfig& c) {
    if (std::strcmp(c.model, config_.model) != 0 || c.wake_word_enabled != config_.wake_word_enabled) {
        words_.close(); // it reopens by itself with the right model
        model_fault_ = false;
    }
    config_ = c;
    config_.model[sizeof config_.model - 1] = '\0';
    max_volume_ = std::min<uint8_t>(c.max_volume, 100);
    music_volume_ = std::min<uint8_t>(c.music_volume, 100);
    volume(c.volume);
    mixer_.music().level_during(float(std::min<uint8_t>(c.music_during_dialogue, 100)) / 100.0f);
    input_.gain_db(c.gain_db);
#if CONFIG_VOICE_AFE
    reopen_pending_ |= input_.choose(static_cast<Processing>(std::min<uint8_t>(c.processing, 2)), c.mics_used);
    audio_.reduced_clock(c.mic_clock_reduced);
#endif
    dialogue_.sounds(c.sounds);
    if (words_.is_open()) words_.threshold(threshold_from_sensitivity(model(config_.model).threshold, config_.sensitivity));
}

// ------------------------------------------------------------------ dialogue commands

bool Voice::begin(const char* origin) {
    if (!assistant_begin(origin)) return false;
    const bool from_wake_word = std::strcmp(origin, "wake_word") == 0, from_button = std::strcmp(origin, "button") == 0;
    // With the button it is not yet known who is speaking: the single path is sent. In a follow-up whoever spoke before stays.
    if (from_button) chosen_ = channels_;
    // Of the memory only the last stretch is kept: the rest is the wake word.
    const size_t wanted = from_wake_word ? kBeforeWakeWord : from_button ? kBeforeButton : 0;
    for (RingBuffer& u : last_) {
        const size_t filled = u.filled();
        if (filled > wanted) u.read(nullptr, filled - wanted);
    }
    chunk_full_ = false;
    return true;
}

void Voice::end_audio() { assistant_end_audio(); }
void Voice::cancel() { assistant_cancel(); }

void Voice::prepare_answer() {
    answer_wanted_ = true;
    end_pending_ = false;
    answer_stale_ = answer_open_; // remainder of an earlier turn: it fades out, then reopens
    if (answer_stale_) mixer_.voice().stop();
}

void Voice::end_answer() { end_pending_ = true; }

void Voice::stop_answer() {
    answer_wanted_ = false;
    if (answer_open_) mixer_.voice().stop();
}

void Voice::play(Sound s, bool always) {
    if (halted()) return; // it would stay pending, and come out at the wrong moment when work resumes
    mixer_.play(s, always);
    wake_speakers();
}

void Voice::wake_speakers() {
    if (speaker_task_ != nullptr) xTaskNotifyGive(speaker_task_);
}

// ------------------------------------------------------------------ music, from the network task

bool Voice::music_begin() {
    if (speaker_task_ == nullptr || halted()) return false;
    Music& m = mixer_.music();
    xSemaphoreTake(music_mutex_, portMAX_DELAY);
    if (music_open_) { // new track on top of the old one: the old one fades out first
        m.stop();
        for (int i = 0; i < 20 && !m.finished(); ++i) vTaskDelay(pdMS_TO_TICKS(10));
        if (!m.finished()) m.close(); // nobody is pulling it: external output disconnected
        music_open_ = false;
    }
    m.close();
    if (music_memory_ == nullptr) {
        for (const size_t byte : kMusicMemories) {
            music_memory_ = static_cast<int16_t*>(heap_caps_malloc(byte, kMusicCaps));
            if (music_memory_ == nullptr) continue;
            music_samples_ = byte / sizeof(int16_t);
            break;
        }
    }
    stop_since_ = 0;
    if (music_memory_ != nullptr) {
        m.open(music_memory_, music_samples_);
        music_open_ = true;
    }
    xSemaphoreGive(music_mutex_);
    if (!music_open_) ESP_LOGE(TAG, "not enough memory for the music");
    wake_speakers();
    return music_open_;
}

// Track finished: the memory is freed. If someone is opening another one, try again on the next round.
void Voice::release_music() {
    if (music_memory_ == nullptr) return;
    // Whoever plays fades out by itself; if the external output has disconnected nobody does, and after half a second it is closed anyway.
    const auto must_close = [this] {
        const uint32_t from = stop_since_;
        return halted() || mixer_.music().finished() || (from != 0 && xTaskGetTickCount() - from > pdMS_TO_TICKS(500));
    };
    if (!must_close() || xSemaphoreTake(music_mutex_, 0) != pdTRUE) return;
    if (must_close()) {
        music_open_ = false;
        mixer_.music().close();
        heap_caps_free(music_memory_);
        music_memory_ = nullptr;
    }
    xSemaphoreGive(music_mutex_);
}

size_t Voice::music_audio(const int16_t* pcm, size_t frames) {
    return music_alive() ? mixer_.music().write(pcm, frames) : 0;
}

void Voice::music_pause(bool yes) {
    mixer_.music().pause(yes);
    wake_speakers();
}

// The speakers may be asleep (music paused): they are woken to fade out and close.
void Voice::music_end() {
    mixer_.music().end();
    wake_speakers();
}

void Voice::music_stop() {
    mixer_.music().stop();
    stop_since_ = std::max<uint32_t>(xTaskGetTickCount(), 1);
    wake_speakers();
}

void Voice::music_output(bool external) {
    mixer_.music_external(external);
    wake_speakers();
}

size_t Voice::music_pull(int16_t* stereo, size_t frames) {
    // Whoever transmits asks for its own amounts; here the work is in whole blocks and the rest is kept for later.
    size_t done_count = 0;
    while (done_count < frames) {
        if (rest_ == 0) {
            if (!mixer_.pull_music(outside_.data())) break;
            rest_ = kOutputBlock;
        }
        const size_t k = std::min(frames - done_count, rest_);
        std::memcpy(stereo + 2 * done_count, &outside_[2 * (kOutputBlock - rest_)], 2 * k * sizeof(int16_t));
        rest_ -= k;
        done_count += k;
    }
    std::memset(stereo + 2 * done_count, 0, 2 * (frames - done_count) * sizeof(int16_t));
    return done_count;
}

MusicMetrics Voice::music_metrics() const {
    const Music& m = mixer_.music();
    const bool active = music_alive() && !m.finished();
    return {active, active && m.paused(), active && m.ducked(), m.position_ms(), m.underruns()};
}

} // namespace voice
