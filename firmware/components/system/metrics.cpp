#include "esp_heap_caps.h"
#include "esp_timer.h"
#include "freertos/idf_additions.h"
#include "freertos/task.h"
#include "metrics.h"
#include "system.h"
#include "temperature.h"

namespace {
Metrics s_latest{};
portMUX_TYPE s_mux = portMUX_INITIALIZER_UNLOCKED;
} // namespace

void metrics_loop() {
    static int64_t before = 0;
    static uint32_t previous_idle_time[2];
    const int64_t now = esp_timer_get_time();
    if (before && now - before < 2000000) return;
    Metrics m{};
    for (int core = 0; core < 2; core++) {
        TaskStatus_t idle;
        vTaskGetInfo(xTaskGetIdleTaskHandleForCore(core), &idle, pdFALSE, eRunning);
        const uint32_t idle_time = idle.ulRunTimeCounter;
        const int64_t elapsed = now - before;
        const int free_percent = before ? static_cast<int>(static_cast<uint32_t>(idle_time - previous_idle_time[core]) * 100LL / elapsed) : 101;
        m.cpu[core] = free_percent > 100 ? (before ? 0 : -1) : 100 - free_percent;
        previous_idle_time[core] = idle_time;
    }
    before = now;
    constexpr uint32_t CAPS = MALLOC_CAP_INTERNAL | MALLOC_CAP_8BIT;
    m.free = heap_caps_get_free_size(CAPS);
    m.minimum = heap_caps_get_minimum_free_size(CAPS);
    m.block = heap_caps_get_largest_free_block(CAPS);
    m.temperature_c = chip_temperature();
    portENTER_CRITICAL(&s_mux);
    s_latest = m;
    portEXIT_CRITICAL(&s_mux);
}

Metrics metrics() {
    portENTER_CRITICAL(&s_mux);
    const Metrics m = s_latest;
    portEXIT_CRITICAL(&s_mux);
    return m;
}
