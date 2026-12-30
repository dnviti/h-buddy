// Music: Home Assistant sends 48 kHz stereo PCM on a separate connection. The task is created with the first track and dies
// when there is nothing left to play: with music off it takes no memory.
#include <algorithm>
#include <cstring>

#include "common.h"
#include "esp_crt_bundle.h"
#include "esp_http_client.h"
#include "esp_log.h"
#include "esp_task_wdt.h"
#include "esp_timer.h"
#include "internal.h"
#include "system.h"

static const char* TAG = "music";

namespace {
constexpr size_t CHUNK = 2048;
constexpr int64_t REPORT_INTERVAL = 5 * 1000000LL;
struct Track {
    char id[48], token[72], title[124], artist[124];
    uint32_t rate;
    uint8_t channels;
};
enum class Phase : uint8_t { Stopped, Loading, Playing, Paused, Finished, Error };
constexpr const char* NAMES[] = {"stopped", "loading", "playing", "paused", "finished", "error"};

SemaphoreHandle_t s_lock;
Track s_track;         // the last one requested, protected by s_lock
uint32_t s_number = 0; // changes at every "play", protected by s_lock
bool s_task = false;   // protected by s_lock
std::atomic<uint32_t> s_current{0}; // number of the track to play; 0 = none
std::atomic<Phase> s_phase{Phase::Stopped};
std::atomic<bool> s_to_report{false}, s_paused{false};

void set_phase(Phase f) {
    if (s_phase.exchange(f) != f) s_to_report = true;
}

// Delivers to the speakers while there is room. False if meanwhile the track was changed or stopped.
bool deliver(const int16_t* pcm, size_t frames, uint32_t number) {
    while (frames) {
        if (s_current != number) return false;
        esp_task_wdt_reset();
        const size_t n = voice_music_audio(pcm, frames);
        pcm += 2 * n;
        frames -= n;
        if (frames) vTaskDelay(pdMS_TO_TICKS(10));
    }
    return true;
}

// Returns true if the body ended normally.
bool download(esp_http_client_handle_t h, uint8_t* chunk, uint32_t number) {
    size_t leftover = 0; // bytes of a frame that arrived halfway
    while (s_current == number) {
        esp_task_wdt_reset();
        if (s_paused) { // not reading is enough to stop the sender: TCP takes care of it
            vTaskDelay(pdMS_TO_TICKS(50));
            continue;
        }
        const int n = esp_http_client_read(h, reinterpret_cast<char*>(chunk + leftover), CHUNK - leftover);
        if (n == -ESP_ERR_HTTP_EAGAIN) continue;
        if (n < 0) return false;
        if (n == 0) return esp_http_client_is_complete_data_received(h);
        const size_t bytes = leftover + n;
        if (!deliver(reinterpret_cast<const int16_t*>(chunk), bytes / 4, number)) return false;
        leftover = bytes % 4;
        memmove(chunk, chunk + bytes - leftover, leftover);
        if (s_phase == Phase::Loading) set_phase(Phase::Playing);
    }
    return false;
}

bool play(const Track& b, uint32_t number, uint8_t* chunk) {
    char address[232];
    with_config([&](const Config& c) {
        return snprintf(address, sizeof address, "%s/api/h_buddy/music/%.47s", c.assistant_address, b.id);
    });
    esp_http_client_config_t c{};
    c.url = address;
    c.crt_bundle_attach = esp_crt_bundle_attach;
    c.timeout_ms = 8000;
    c.buffer_size = 1024;
    c.disable_auto_redirect = true; // the token must not end up elsewhere
    esp_http_client_handle_t h = esp_http_client_init(&c);
    if (!h) return false;
    esp_http_client_set_header(h, "X-Token", b.token);
    esp_task_wdt_delete(nullptr);
    const bool opened = esp_http_client_open(h, 0) == ESP_OK && esp_http_client_fetch_headers(h) >= 0;
    esp_task_wdt_add(nullptr);
    const int status = opened ? esp_http_client_get_status_code(h) : 0;
    bool ok = status == 200 && voice_music_begin(b.rate, b.channels);
    if (ok) {
        if (s_paused) voice_music_pause(true);
        ok = download(h, chunk, number);
    } else ESP_LOGW(TAG, "does not start: http %d", status);
    esp_http_client_close(h);
    esp_http_client_cleanup(h);
    if (s_current != number) return true; // replaced or stopped: not an error
    if (!ok) {
        voice_music_stop();
        return false;
    }
    voice_music_end();
    while (s_current == number && voice_music_metrics().active) {
        esp_task_wdt_reset();
        vTaskDelay(pdMS_TO_TICKS(20));
    }
    return true;
}

void task(void*) {
    esp_task_wdt_add(nullptr);
    auto* chunk = static_cast<uint8_t*>(malloc(CHUNK));
    static Track b; // one task at a time
    uint32_t last_done = 0;
    for (;;) {
        uint32_t number;
        {
            Lock x(s_lock);
            number = s_current;
            if (!chunk || !number || number == last_done) {
                s_task = false;
                break;
            }
            b = s_track;
        }
        set_phase(Phase::Loading);
        const bool ok = play(b, number, chunk);
        last_done = number;
        if (s_current == number) set_phase(ok ? Phase::Finished : Phase::Error);
    }
    free(chunk);
    esp_task_wdt_delete(nullptr);
    vTaskDelete(nullptr);
}

void copy_text(char* where, size_t n, JsonVariantConst v) { strlcpy(where, v | "", n); }

void new_track(JsonDocument& d) {
    voice_music_stop();
    Lock x(s_lock);
    copy_text(s_track.id, sizeof s_track.id, d["id"]);
    copy_text(s_track.token, sizeof s_track.token, d["token"]);
    copy_text(s_track.title, sizeof s_track.title, d["title"]);
    copy_text(s_track.artist, sizeof s_track.artist, d["artist"]);
    s_track.rate = d["rate"] | 48000u;
    s_track.channels = d["channels"] | 2;
    s_paused = false;
    if (!++s_number) s_number = 1;
    s_current = s_number;
    if (s_task) return;
    s_task = xTaskCreatePinnedToCore(task, "music", 6144, nullptr, 5, nullptr, CORE_NETWORK) == pdPASS;
    if (!s_task) set_phase(Phase::Error);
}

bool in_progress() { return s_phase == Phase::Loading || s_phase == Phase::Playing || s_phase == Phase::Paused; }
} // namespace

void music_prepare() { s_lock = xSemaphoreCreateMutex(); }

void music_stop() {
    s_current = 0;
    voice_music_stop();
    if (in_progress()) set_phase(Phase::Stopped);
}

void music_pause(bool paused) {
    if (!in_progress()) return;
    s_paused = paused;
    voice_music_pause(paused);
    if (s_phase != Phase::Loading) set_phase(paused ? Phase::Paused : Phase::Playing);
}

void music_message(JsonDocument& d) {
    const char* action = d["action"] | "";
    if (!strcmp(action, "play")) new_track(d);
    else if (!strcmp(action, "pause")) music_pause(true);
    else if (!strcmp(action, "resume")) music_pause(false);
    else if (!strcmp(action, "stop")) music_stop();
}

void music_repeat_state() { s_to_report = s_phase != Phase::Stopped; }

bool music_state_json(JsonDocument& d) {
    static int64_t last = 0;
    const int64_t now = esp_timer_get_time();
    if (!s_to_report.exchange(false) && !(s_phase == Phase::Playing && now - last > REPORT_INTERVAL)) return false;
    last = now;
    d["type"] = "music_state";
    Lock x(s_lock);
    d["id"] = s_track.id;
    // For Home Assistant "stopped" does not exist: it or the person asked for it, and for it the track is finished.
    d["state"] = NAMES[static_cast<int>(s_phase == Phase::Stopped ? Phase::Finished : s_phase.load())];
    d["position_ms"] = voice_music_metrics().position_ms;
    return true;
}

MusicData music_data() {
    MusicData m{};
    m.state = NAMES[static_cast<int>(s_phase.load())];
    m.ducked = voice_music_metrics().ducked;
    if (!s_lock) return m;
    Lock x(s_lock);
    strcpy(m.title, s_track.title);
    strcpy(m.artist, s_track.artist);
    return m;
}
