// Comparison between the two ESP-SR processing modes on the real board, with sounds prepared by the PC: no microphones needed.
// TCP 5006. From the PC: 'A','F','E', processing (1 or 2) + 16 x microphones used, samples per channel (u32), then the inputs at 16 bit interleaved
// (four microphones and reference). To the PC: channels per step (u32), samples per channel and step (u32), chunks with the separated
// voices one after the other and the single path last; at the end a zero u32 and the timing line.
#include <algorithm>
#include <array>
#include <cstdio>

#include "common.h"
#include "esp_afe.h"
#include "esp_heap_caps.h"
#include "esp_log.h"
#include "esp_test.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "lwip/sockets.h"

namespace voice {
namespace {

constexpr const char* TAG = "voice_compare";
constexpr uint16_t kPort = 5006;

bool recv_all(int s, void* data, size_t n) {
    auto* p = static_cast<uint8_t*>(data);
    while (n > 0) {
        const int k = recv(s, p, n, 0);
        if (k <= 0) return false;
        p += k;
        n -= size_t(k);
    }
    return true;
}

bool send_all(int s, const void* data, size_t n) {
    const auto* p = static_cast<const uint8_t*>(data);
    while (n > 0) {
        const int k = send(s, p, n, 0);
        if (k <= 0) return false;
        p += k;
        n -= size_t(k);
    }
    return true;
}

bool reply(int s, const Afe::Output& r) {
    const uint32_t header[2] = {uint32_t(r.channels + 1), uint32_t(r.n)};
    if (!send_all(s, header, sizeof header)) return false;
    for (size_t v = 0; v <= r.channels; ++v)
        if (!send_all(s, r.paths[v], r.n * sizeof(int16_t))) return false;
    return true;
}

void serve(int s) {
    std::array<uint8_t, 4> magic;
    uint32_t samples = 0;
    if (!recv_all(s, magic.data(), magic.size()) || !recv_all(s, &samples, sizeof samples)) return;
    if (magic[0] != 'A' || magic[1] != 'F' || magic[2] != 'E' || (magic[3] & 15) < 1 || (magic[3] & 15) > 2) return;
    const auto mics = uint8_t(magic[3] >> 4);
    if (mics < 2 || mics > Afe::kFitted) return;
    constexpr uint32_t kInternal = MALLOC_CAP_INTERNAL | MALLOC_CAP_8BIT;
    const size_t internal = heap_caps_get_free_size(kInternal), external = heap_caps_get_free_size(MALLOC_CAP_SPIRAM);
    static Afe afe;
    if (afe.open(static_cast<Processing>(magic[3] & 15), mics) != ESP_OK) return;
    const size_t used_internal = internal - heap_caps_get_free_size(kInternal), used_external = external - heap_caps_get_free_size(MALLOC_CAP_SPIRAM);
    const size_t n = afe.samples_per_step();
    auto* chunk = static_cast<int16_t*>(heap_caps_malloc(n * Afe::kInputs * sizeof(int16_t), MALLOC_CAP_8BIT));
    int64_t feed = 0, fetch = 0;
    uint32_t maximum = 0, done = 0;
    for (; chunk != nullptr && done + n <= samples; done += n) {
        if (!recv_all(s, chunk, n * Afe::kInputs * sizeof(int16_t))) break;
        const int64_t a = esp_timer_get_time();
        afe.feed(chunk);
        const int64_t b = esp_timer_get_time();
        Afe::Output r;
        const bool ready = afe.fetch(r, 5);
        const int64_t c = esp_timer_get_time();
        feed += b - a;
        maximum = std::max(maximum, uint32_t(c - a));
        if (!ready) continue;
        fetch += c - b;
        if (!reply(s, r)) break;
    }
    for (Afe::Output r; afe.fetch(r, 100);)
        if (!reply(s, r)) break;
    heap_caps_free(chunk);
    afe.close();
    const uint32_t end_marker = 0;
    char line[200];
    const double duration = std::max(double(done) / 16000.0 * 1e6, 1.0);
    const int k = std::snprintf(line, sizeof line, "feed %.1f%% fetch %.1f%% max_us %lu chunk %u internal %u psram %u\n", double(feed) * 100 / duration,
                                double(fetch) * 100 / duration, static_cast<unsigned long>(maximum), unsigned(n), unsigned(used_internal), unsigned(used_external));
    if (send_all(s, &end_marker, sizeof end_marker)) send_all(s, line, size_t(k));
    ESP_LOGI(TAG, "processing %u, %u microphones: %s", magic[3] & 15, mics, line);
}

void task(void*) {
    const int port = socket(AF_INET, SOCK_STREAM, 0);
    sockaddr_in a{};
    a.sin_family = AF_INET;
    a.sin_port = htons(kPort);
    a.sin_addr.s_addr = htonl(INADDR_ANY);
    if (port < 0 || bind(port, reinterpret_cast<sockaddr*>(&a), sizeof a) != 0 || listen(port, 1) != 0) {
        ESP_LOGE(TAG, "port %u not opened", kPort);
        vTaskDelete(nullptr);
        return;
    }
    for (;;) {
        const int s = accept(port, nullptr, nullptr);
        if (s < 0) {
            vTaskDelay(pdMS_TO_TICKS(500));
            continue;
        }
        serve(s);
        close(s);
    }
}

} // namespace

void test_comparison_start() {
    ESP_LOGW(TAG, "comparison open to the whole network on port %u", kPort);
    // Same core as the real front-end: the measured times are the ones that matter.
    xTaskCreatePinnedToCore(task, "voice_compare", 8192, nullptr, 5, nullptr, CORE_AUDIO);
}

} // namespace voice
