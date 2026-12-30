// Only for the test on the board: a tone answers in place of Home Assistant, with music underneath on alternate turns.
#include <array>
#include <atomic>
#include <cmath>
#include <cstring>

#include "assistant.h"
#include "common.h"
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

namespace {
constexpr const char* TAG = "fake";
std::atomic<int> s_turn{0};
std::atomic<uint32_t> s_samples{0};
std::atomic<bool> s_follow_up{false};
uint32_t s_turns = 0, s_answers = 0;

void answer(int turn) {
    static std::array<int16_t, 480> pcm;
    voice_answer_begin(16000);
    uint32_t n = 0;
    const TickType_t start = xTaskGetTickCount();
    while (n < 16000 * 3 && turn == s_turn) {
        for (size_t i = 0; i < pcm.size(); ++i) pcm[i] = int16_t(6000 * std::sin(0.157f * float(n + i)));
        size_t done = 0;
        while (done < pcm.size() && turn == s_turn) {
            const size_t k = voice_answer_audio(&pcm[done], pcm.size() - done);
            done += k;
            if (k == 0) vTaskDelay(pdMS_TO_TICKS(20));
        }
        n += pcm.size();
    }
    if (turn != s_turn) return;
    voice_answer_end(!s_follow_up);
    ESP_LOGI(TAG, "turn %d: heard %lu samples, answer delivered in %lu ms (%lu)", turn, s_samples.load(), xTaskGetTickCount() - start, ++s_answers);
}

// Fake music at 48 kHz: one minute on and one off, to see timings and memory with and without.
void music(void*) {
    static std::array<int16_t, 2 * 480> pcm;
    for (;;) {
        vTaskDelay(pdMS_TO_TICKS(60000));
        if (!voice_music_begin(48000, 2)) {
            ESP_LOGE(TAG, "music refused");
            continue;
        }
        const TickType_t ending = xTaskGetTickCount() + pdMS_TO_TICKS(60000);
        uint32_t n = 0;
        while (xTaskGetTickCount() < ending) {
            for (size_t i = 0; i < 480; ++i) pcm[2 * i] = pcm[2 * i + 1] = int16_t(5000 * std::sin(0.0288f * float((n + i) % 48000)));
            for (size_t done = 0; done < 480;) {
                const size_t k = voice_music_audio(&pcm[2 * done], 480 - done);
                done += k;
                if (k == 0) vTaskDelay(pdMS_TO_TICKS(20));
            }
            n += 480;
        }
        const MusicMetrics m = voice_music_metrics();
        ESP_LOGI(TAG, "music: %lu ms played, %lu underruns", m.position_ms, m.underruns);
        voice_music_end();
    }
}

void task(void*) {
    int did = 0;
    for (;;) {
        vTaskDelay(pdMS_TO_TICKS(20));
        const int turn = s_turn;
        if (turn == 0 || turn == did || s_samples < 16000 * 3 / 2) continue;
        did = turn;
        if (s_follow_up) { // after the question nobody speaks
            voice_error("silence");
            continue;
        }
        voice_thinking();
        vTaskDelay(pdMS_TO_TICKS(500));
        answer(turn);
    }
}
} // namespace

void assistant_start() { xTaskCreatePinnedToCore(music, "music", 3072, nullptr, 4, nullptr, CORE_NETWORK); }
bool assistant_ready() { return true; }
bool assistant_begin(const char* origin) {
    static const bool started = xTaskCreatePinnedToCore(task, "fake", 3072, nullptr, 4, nullptr, CORE_NETWORK) == pdPASS;
    s_follow_up = std::strcmp(origin, "follow_up") == 0;
    s_samples = 0;
    s_turn = int(++s_turns);
    return started;
}
bool assistant_audio(const int16_t*, size_t n) {
    s_samples += n;
    return true;
}
void assistant_end_audio() {}
void assistant_cancel() { s_turn = 0; }
bool assistant_text(const char*) { return false; }
AssistantData assistant_data() { return {false, false, -1, {}}; }
esp_err_t assistant_pair(char*, int*) { return ESP_ERR_INVALID_STATE; }
void assistant_forget() {}
MusicData music_data() { return {"stopped", {}, {}, false}; }
void music_pause(bool) {}
void music_stop() {}
