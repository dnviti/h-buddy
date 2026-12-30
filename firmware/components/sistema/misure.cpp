#include "esp_heap_caps.h"
#include "esp_timer.h"
#include "freertos/idf_additions.h"
#include "freertos/task.h"
#include "misure.h"
#include "sistema.h"
#include "temperatura.h"

namespace {
Misure s_ultime{};
portMUX_TYPE s_mux = portMUX_INITIALIZER_UNLOCKED;
} // namespace

void misure_ciclo() {
    static int64_t prima = 0;
    static uint32_t fermo_prima[2];
    const int64_t adesso = esp_timer_get_time();
    if (prima && adesso - prima < 2000000) return;
    Misure m{};
    for (int core = 0; core < 2; core++) {
        TaskStatus_t riposo;
        vTaskGetInfo(xTaskGetIdleTaskHandleForCore(core), &riposo, pdFALSE, eRunning);
        const uint32_t fermo = riposo.ulRunTimeCounter;
        const int64_t passati = adesso - prima;
        const int libero = prima ? static_cast<int>(static_cast<uint32_t>(fermo - fermo_prima[core]) * 100LL / passati) : 101;
        m.cpu[core] = libero > 100 ? (prima ? 0 : -1) : 100 - libero;
        fermo_prima[core] = fermo;
    }
    prima = adesso;
    constexpr uint32_t TIPO = MALLOC_CAP_INTERNAL | MALLOC_CAP_8BIT;
    m.libera = heap_caps_get_free_size(TIPO);
    m.minima = heap_caps_get_minimum_free_size(TIPO);
    m.blocco = heap_caps_get_largest_free_block(TIPO);
    m.temperatura_c = temperatura_chip();
    portENTER_CRITICAL(&s_mux);
    s_ultime = m;
    portEXIT_CRITICAL(&s_mux);
}

Misure misure() {
    portENTER_CRITICAL(&s_mux);
    const Misure m = s_ultime;
    portEXIT_CRITICAL(&s_mux);
    return m;
}
