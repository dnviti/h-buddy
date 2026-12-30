// Assembly tests over serial, one reply line that starts with "TEST ": see README, "Bench commands".
#include <cmath>
#include <cstdlib>
#include <cstring>
#include <iterator>

#include "assistant.h"
#include "bench.h"
#include "driver/gpio.h"
#include "esp_flash.h"
#include "esp_heap_caps.h"
#include "esp_timer.h"
#include "system.h"

namespace {
void board(const char*) {
    uint32_t flash = 0;
    esp_flash_get_physical_size(nullptr, &flash);
    const auto mb = [](size_t n) { return static_cast<unsigned>((n + (1 << 19)) >> 20); };
    printf("TEST board: %s, firmware %s, chip %s, flash %u MB, PSRAM %u MB, models %s\n", BOARD_NAME, system_version(), CONFIG_IDF_TARGET,
           mb(flash), mb(heap_caps_get_total_size(MALLOC_CAP_SPIRAM)), models_updatable() ? "yes" : "no");
}

void button(const char*) {
    const auto pressed = [] { return gpio_get_level(static_cast<gpio_num_t>(pins::BUTTON)) == 0; };
    const int64_t deadline = esp_timer_get_time() + 15000000;
    int presses = 0;
    bool before = pressed();
    printf("TEST button: %s\n", before ? "pressed" : "released");
    while (esp_timer_get_time() < deadline) {
        vTaskDelay(pdMS_TO_TICKS(30)); // longer than the bounces
        const bool now = pressed();
        if (now == before) continue;
        before = now;
        presses += now;
        printf("TEST button: %s\n", now ? "pressed" : "released");
    }
    printf("TEST button: end, %d presses\n", presses);
}

void light(const char* which) {
    constexpr struct { const char* name; uint8_t r, g, b; } COLORS[] = {{"red", 255, 0, 0}, {"green", 0, 255, 0}, {"blue", 0, 0, 255}, {"off", 0, 0, 0}};
    for (const auto& c : COLORS)
        if (!strcmp(c.name, which)) {
            light_test(c.r, c.g, c.b, 5000);
            printf("TEST light: %s\n", which);
            return;
        }
    printf("TEST error: red, green, blue or off\n");
}

void levels(const char* seconds) {
    const int requested = atoi(seconds);
    for (int s = 0; s < (requested > 0 && requested <= 600 ? requested : 10); s++) {
        vTaskDelay(pdMS_TO_TICKS(1000));
        const VoiceMetrics m = voice_metrics();
        if (!m.mic_count) {
            printf("TEST levels: this board has no microphones\n");
            return;
        }
        printf("TEST levels:");
        for (int i = 0; i < m.mic_count; i++) printf(" M%d %.1f", i + 1, m.level_db[i]);
        printf(" dBFS\n");
    }
}

void mute(const char* command) {
    if (!strcmp(command, "on") || !strcmp(command, "off")) {
        if (!mute_set(!strcmp(command, "on"), "bench")) printf("TEST error: mute not confirmed\n");
    } else if (*command) {
        printf("TEST error: mute, mute on or mute off\n");
        return;
    }
    const VoiceMetrics m = voice_metrics();
    bool any_signal = false;
    for (int i = 0; i < m.mic_count; i++) any_signal |= m.mics[i];
    printf("TEST mute: %s\n", m.muted ? "muted" : any_signal ? "live" : "disconnected");
}

void tone(const char* where) {
    char name[24];
    if (strcmp(where, "left") && strcmp(where, "right") && strcmp(where, "both")) {
        printf("TEST error: left, right or both\n");
        return;
    }
    snprintf(name, sizeof name, "tone_%s", where);
    voice_test_sound(name);
    printf("TEST tone: %s, 1000 Hz, 3 s\n", where);
}

void echo(const char*) {
    music_stop(); // it would falsify the measurement
    EchoMeasurement m{};
    if (!voice_test_echo(m)) {
        printf("TEST echo: not run (muted, conversation in progress or board without echo cancellation)\n");
        return;
    }
    printf("TEST echo:");
    for (int i = 0; i < voice_metrics().mic_count; i++) {
        if (std::isnan(m.delay_ms[i])) printf(" M%d not heard", i + 1);
        else printf(" M%d %.1f ms %.1f dB", i + 1, m.delay_ms[i], m.attenuation_db[i]);
    }
    printf("%s\n", m.valid ? "" : " (incomplete)");
}

void mic_clock(const char* which) {
    const bool reduced = !strcmp(which, "reduced");
    if (!reduced && strcmp(which, "normal")) {
        printf("TEST error: normal or reduced\n");
        return;
    }
    Config c = with_config([](const Config& x) { return x; });
    c.mic_clock_reduced = reduced;
    printf("TEST clock: %s\n", !BOARD_ECHO ? "not available on this board" : config_save(c) == ESP_OK ? which : "not saved");
}

constexpr struct { const char* name; void (*run)(const char* argument); } COMMANDS[] = {
    {"board", board}, {"button", button}, {"light", light}, {"levels", levels}, {"mute", mute}, {"tone", tone}, {"echo", echo}, {"clock", mic_clock}};
} // namespace

bool assembly_check_run(const char* line) {
    const size_t n = strcspn(line, " ");
    for (const auto& c : COMMANDS)
        if (strlen(c.name) == n && !strncmp(line, c.name, n)) {
            printf("\n");
            c.run(line[n] ? line + n + 1 : "");
            return true;
        }
    return false;
}
