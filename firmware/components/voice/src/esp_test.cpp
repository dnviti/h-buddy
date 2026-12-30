#include "esp_test.h"

#include <algorithm>
#include <array>
#include <atomic>
#include <cstring>

#include "chain.h"
#include "aligner.h"
#include "common.h"
#include "esp_heap_caps.h"
#include "esp_log.h"
#include "esp_random.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "models.h"

extern const uint8_t kClip[] asm("_binary_okay_nabu_pcm_start");
extern const uint8_t kClipEnd[] asm("_binary_okay_nabu_pcm_end");

namespace voice {
namespace {

constexpr const char* TAG = "voice_test";
constexpr size_t kLoop = 16000 * 10; // the clip repeats every 10 s

uint32_t s_triggers = 0;

const int16_t* clip() { return reinterpret_cast<const int16_t*>(kClip); }
size_t length() { return size_t(kClipEnd - kClip) / sizeof(int16_t); }

} // namespace

void test_measure_model() {
    ESP_LOGW(TAG, "TEST MODE: this is not the home firmware");
    constexpr size_t kMemory = 64 * 1024;
    auto* memory = static_cast<uint8_t*>(heap_caps_aligned_alloc(16, kMemory, MALLOC_CAP_INTERNAL | MALLOC_CAP_8BIT));
    static WakeWord word;
    for (const ModelData& m : models()) {
        const int64_t opening = esp_timer_get_time();
        if (memory == nullptr || !word.open(m, &voice_model(), memory, kMemory)) {
            ESP_LOGE(TAG, "model %s not opened", m.id);
            continue;
        }
        ESP_LOGI(TAG, "model %s: memory %u, opening %lld us", m.id, unsigned(word.memory_used()), esp_timer_get_time() - opening);
        // One second of silence and then the clip: the same data as compare.py.
        std::array<int16_t, kStep> pcm;
        uint32_t rows = 0, row_sum = 0, rounds = 0, round_sum = 0, maximum = 0;
        const size_t blocks = 100 + length() / kStep;
        for (size_t b = 0; b < blocks; ++b) {
            if (b < 100) pcm.fill(0);
            else std::memcpy(pcm.data(), clip() + (b - 100) * kStep, sizeof pcm);
            const int64_t t = esp_timer_get_time();
            const Score p = word.process(pcm.data());
            const auto us = static_cast<uint32_t>(esp_timer_get_time() - t);
            maximum = std::max(maximum, us);
            if (!p.computed) {
                ++rows;
                row_sum += us;
                continue;
            }
            ++rounds;
            round_sum += us;
            printf("P %s %u %u %u %d\n", m.id, unsigned(b), p.word, p.voice, p.triggered);
            if (rounds % 20 == 0) vTaskDelay(1);
        }
        ESP_LOGI(TAG, "model %s: row without model %lu us, with the two models %lu us, max %lu us, mean per 10 ms %lu us", m.id,
                 row_sum / std::max(rows, 1ul), round_sum / std::max(rounds, 1ul), maximum, (row_sum + round_sum) / uint32_t(blocks));
        word.close();
    }
    word.release();
    heap_caps_free(memory);
}

#if !CONFIG_VOICE_AFE
bool TestInput::samples(int32_t* stereo) {
    static TickType_t current = xTaskGetTickCount();
    static size_t offset = 0;
    static uint32_t rounds = 0;
    static int16_t before = 0;
    vTaskDelayUntil(&current, pdMS_TO_TICKS(10));
    // As from the microphones: 24 bits at the top, voice at about -40 dB and a little noise, different on the two channels.
    for (size_t i = 0; i < kBlock; ++i) {
        const int16_t v = offset + i < length() ? clip()[offset + i] : int16_t(0);
        const uint32_t r = esp_random();
        stereo[2 * i] = (int32_t(v) << 13) + (int32_t(r & 0x1ff) - 256) * 256;
        stereo[2 * i + 1] = (int32_t(before) << 13) + (int32_t((r >> 16) & 0x1ff) - 256) * 256;
        before = v; // the right one hears one sample later: voice from the left, about -21 degrees
    }
    offset += kBlock;
    if (offset >= kLoop) {
        offset = 0;
        ESP_LOGI(TAG, "clip repeated %lu times, wake word recognised %lu", ++rounds, s_triggers);
    }
    return true;
}
#endif

void test_triggered() { ++s_triggers; }

namespace {
std::atomic<uint32_t> s_speaker_sum{0}, s_speaker_rounds{0}, s_speaker_max{0};
}

void test_speakers(uint32_t us) {
    s_speaker_sum += us;
    ++s_speaker_rounds;
    if (us > s_speaker_max) s_speaker_max = us;
}

void test_timings(uint32_t word_us, uint32_t lost) {
    static uint32_t n = 0, sum = 0, maximum = 0;
    sum += word_us;
    maximum = std::max(maximum, word_us);
    if (++n < 1000) return;
    constexpr uint32_t kInternal = MALLOC_CAP_INTERNAL | MALLOC_CAP_8BIT;
    const uint32_t rounds = s_speaker_rounds.exchange(0), speakers = s_speaker_sum.exchange(0), speakers_max = s_speaker_max.exchange(0);
    ESP_LOGI(TAG, "per 10 ms: wake word %lu us (max %lu), speakers %lu us (max %lu); lost %lu; internal free %u, minimum %u, block %u; stack %u",
             sum / n, maximum, speakers / std::max(rounds, uint32_t(1)), speakers_max, lost, unsigned(heap_caps_get_free_size(kInternal)),
             unsigned(heap_caps_get_minimum_free_size(kInternal)), unsigned(heap_caps_get_largest_free_block(kInternal)),
             unsigned(uxTaskGetStackHighWaterMark(nullptr)));
    n = sum = maximum = 0;
}

#if CONFIG_VOICE_AFE
// Every 5 s, if the speakers are playing. Expected: from 0 to a few samples, always the same. If it changes, the echo is not removed well.
void test_alignment(const int16_t* interleaved) {
    constexpr size_t kLong = 16 * kBlock;
    constexpr int kLead = 64, kSearch = 256; // a microphone ahead of time would also show, which would be an error
    static std::array<int16_t, kLong> ref, mic;
    static size_t filled = 0;
    static uint32_t pause = 0;
    if (pause > 0) {
        --pause;
        return;
    }
    for (size_t i = 0; i < kBlock; ++i) {
        mic[filled + i] = interleaved[5 * i];
        ref[filled + i] = interleaved[5 * i + 4];
    }
    filled += kBlock;
    if (filled < kLong) return;
    filled = 0;
    pause = 500;
    const MeasuredDelay r = measure_delay(ref.data() + kLead, mic.data(), kLong - kLead, kSearch);
    if (r.confidence > 0) ESP_LOGI(TAG, "echo: delay %d samples, confidence %.2f", r.samples - kLead, double(r.confidence));
}
#endif

} // namespace voice
