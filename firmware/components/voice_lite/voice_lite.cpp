// Lite voice, for the test bench without microphones or speakers: no listening and no sound.
// It keeps the dialogue states and consumes the audio at the right speed, so network and flow control work as for real.
#include <algorithm>
#include <atomic>

#include "common.h"
#include "esp_log.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/semphr.h"
#include "freertos/task.h"

static const char* TAG = "voice";

namespace {
// A tank that empties by itself as time passes.
class Sink {
public:
    Sink(uint32_t rate, size_t capacity) : rate_(rate), capacity_(capacity) {}
    void open() { *this = Sink(rate_, capacity_), active_ = true, previous_ = esp_timer_get_time(); }
    void close() { active_ = false; }
    void pause(bool p) { advance(), paused_ = p; }
    void finish() { finishing_ = true; }
    size_t put(size_t n) {
        advance();
        n = active_ ? std::min(n, capacity_ - filled_) : 0;
        filled_ += n;
        started_ = started_ || n;
        return n;
    }
    size_t space() { return advance(), active_ ? capacity_ - filled_ : 0; }
    bool active() { return advance(), active_; }
    bool paused() const { return paused_; }
    uint32_t played_ms() const { return static_cast<uint32_t>(played_ * 1000 / rate_); }
    uint32_t underruns() const { return underruns_; }

private:
    void advance() {
        const int64_t now = esp_timer_get_time();
        const uint64_t elapsed = (now - previous_) * rate_ / 1000000;
        previous_ += elapsed * 1000000 / rate_;
        if (!active_ || paused_ || !started_) return;
        if (elapsed > filled_ && !finishing_ && filled_) underruns_++;
        const size_t n = std::min<uint64_t>(elapsed, filled_);
        filled_ -= n;
        played_ += n;
        if (finishing_ && !filled_) active_ = false;
    }
    uint32_t rate_;
    size_t capacity_, filled_ = 0;
    uint64_t played_ = 0;
    int64_t previous_ = 0;
    uint32_t underruns_ = 0;
    bool active_ = false, paused_ = false, finishing_ = false, started_ = false;
};

Sink s_voice(16000, 8000), s_music(48000, 7200);
std::atomic<int64_t> s_error_until{0};
std::atomic<bool> s_thinking{false}, s_muted{false};

template <class F> auto locked(F f) {
    // Born at the first call: in recovery mode there is no voice_start(), but button and page call all the same.
    static SemaphoreHandle_t mutex = xSemaphoreCreateMutex();
    xSemaphoreTake(mutex, portMAX_DELAY);
    auto r = f();
    xSemaphoreGive(mutex);
    return r;
}

void task(void*) {
    for (;; vTaskDelay(pdMS_TO_TICKS(50))) {
        const State s = state_current();
        if (s == State::Boot || s == State::Setup || s == State::Updating) continue;
        const bool speaking = locked([] { return s_voice.active(); });
        if (s_error_until > esp_timer_get_time()) state_set(State::Error);
        else if (speaking) state_set(State::Speaking);
        else if (s_thinking) state_set(State::Thinking);
        else state_set(!assistant_ready() ? State::Offline : s_muted ? State::Muted : State::Idle);
    }
}
} // namespace

esp_err_t voice_start(const VoiceConfig& c) {
    s_muted = c.muted;
    ESP_LOGW(TAG, "lite voice: no microphones, speakers or wake word");
    return xTaskCreatePinnedToCore(task, "voice", 2560, nullptr, 3, nullptr, CORE_AUDIO) == pdPASS ? ESP_OK : ESP_ERR_NO_MEM;
}
void voice_configure(const VoiceConfig&) {}
void voice_updating(bool in_progress) {
    if (in_progress) voice_music_stop();
}
void voice_volume(uint8_t) {}
void voice_test_sound(const char*) {}
bool voice_test_echo(EchoMeasurement&) { return false; }
void voice_mute(bool enabled) { s_muted = enabled; } // there are no microphones: only the state counts
VoiceMetrics voice_metrics() {
    VoiceMetrics m{};
    m.muted = s_muted;
    return m;
}
const WakeModel* voice_models(size_t* count) {
    *count = 0;
    return nullptr;
}

ButtonResult voice_button(bool) { // listening is not possible here: all that is left is stopping an answer
    if (!s_thinking && !locked([] { return s_voice.active(); })) return s_muted ? ButtonResult::Muted : ButtonResult::NoMicrophones;
    voice_stop();
    return ButtonResult::Stopped;
}
void voice_stop() {
    if (s_thinking.exchange(false) || locked([] { return s_voice.active(); })) assistant_cancel();
    locked([] { return s_voice.close(), 0; });
}
void voice_thinking() { s_thinking = true; }
void voice_error(const char* code) {
    ESP_LOGW(TAG, "error: %s", code);
    s_thinking = false;
    locked([] { return s_voice.close(), 0; });
    s_error_until = esp_timer_get_time() + 2000000;
}
void voice_answer_begin(uint32_t) {
    s_thinking = false;
    locked([] { return s_voice.open(), 0; });
}
size_t voice_answer_audio(const int16_t*, size_t n) {
    return locked([&] { return s_voice.put(n); });
}
size_t voice_answer_space() {
    return locked([] { return s_voice.space(); });
}
void voice_answer_end(bool) {
    const uint32_t ms = locked([] { return s_voice.finish(), s_voice.played_ms(); });
    ESP_LOGI(TAG, "answer received in full, %lu ms already played, %lu underruns", static_cast<unsigned long>(ms), static_cast<unsigned long>(s_voice.underruns()));
}

bool voice_music_begin(uint32_t rate, uint8_t channels) {
    if (rate != 48000 || channels != 2) return false;
    return locked([] { return s_music.open(), true; });
}
size_t voice_music_audio(const int16_t*, size_t frames) {
    return locked([&] { return s_music.put(frames); });
}
size_t voice_music_space() {
    return locked([] { return s_music.space(); });
}
void voice_music_end() {
    locked([] { return s_music.finish(), 0; });
}
void voice_music_pause(bool paused) {
    locked([&] { return s_music.pause(paused), 0; });
}
void voice_music_stop() {
    locked([] { return s_music.close(), 0; });
}
MusicMetrics voice_music_metrics() {
    return locked([] { return MusicMetrics{s_music.active(), s_music.paused(), false, s_music.played_ms(), s_music.underruns()}; });
}
void voice_music_output(bool) {}
size_t voice_music_pull(int16_t*, size_t) { return 0; }
