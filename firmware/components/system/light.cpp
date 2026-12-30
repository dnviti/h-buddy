// One or more WS2812, all the same colour, driven by the RMT peripheral: the hardware does the timing, not the CPU.
#include <algorithm>
#include <atomic>
#include <cmath>
#include <ctime>

#include "esp_log.h"
#include "esp_timer.h"
#include "led_strip.h"
#include "light.h"
#include "soc/soc_caps.h"
#include "system.h"

namespace {
struct Color {
    uint8_t r, g, b;
    bool operator==(const Color&) const = default;
};
led_strip_handle_t s_strip;
Color s_shown{1, 1, 1};
std::atomic<int64_t> s_identify_until{0};
std::atomic<int> s_reset_warning{0};
std::atomic<bool> s_mute_ready{false};
std::atomic<int64_t> s_refusal_until{0};
std::atomic<uint32_t> s_test{0}; // 0x01rrggbb, 0 = none
std::atomic<int64_t> s_test_until{0};
std::atomic<int64_t> s_remote_since{0}; // when remote listening was requested; 0 = no

float breath(int64_t now, int period_ms) {
    const float phase = static_cast<float>(now / 1000 % period_ms) / period_ms;
    return 0.55f - 0.45f * cosf(2 * static_cast<float>(M_PI) * phase);
}
bool flash_on(int64_t now, int period_ms) { return now / 1000 % period_ms < period_ms / 2; }

constexpr Color MUTED_RED{255, 0, 0};
constexpr float MUTED_STRENGTH = 0.2f; // dim, but always visible: also with the light off or at night

Color color(State s, int64_t t, float& strength) {
    strength = 1;
    switch (s) {
    case State::Boot: strength = 0.3f; return {255, 255, 255};
    case State::Setup: strength = breath(t, 2000); return {0, 80, 255};
    case State::Offline: strength = 0.4f * breath(t, 4000); return {255, 90, 0};
    case State::Idle: return {0, 0, 0};
    case State::Listening: return {0, 100, 255};
    case State::Thinking: strength = breath(t, 1200); return {150, 0, 255};
    case State::Speaking: return {0, 255, 80};
    case State::Muted: return MUTED_RED;
    case State::Error: return {255, 0, 0};
    case State::Updating: strength = breath(t, 700); return {255, 255, 255};
    }
    return {0, 0, 0};
}

float brightness() {
    int minutes = -1;
    if (clock_ready()) {
        const time_t now_s = time(nullptr);
        tm local;
        localtime_r(&now_s, &local);
        minutes = local.tm_hour * 60 + local.tm_min;
    }
    return with_config([&](const Config& c) {
        if (!c.light_enabled) return 0.0f;
        const bool night = c.night && minutes >= 0 && in_time_range(minutes, c.night_from, c.night_to);
        return (night ? c.night_brightness : c.brightness) / 100.0f;
    });
}
} // namespace

void light_start() {
    led_strip_config_t strip{};
    strip.strip_gpio_num = pins::LED;
    strip.max_leds = BOARD_LEDS;
    strip.led_model = LED_MODEL_WS2812;
    strip.color_component_format = LED_STRIP_COLOR_COMPONENT_FMT_GRB;
    led_strip_rmt_config_t rmt{};
    rmt.resolution_hz = 10 * 1000 * 1000;
#if SOC_RMT_SUPPORT_DMA
    rmt.flags.with_dma = BOARD_LEDS > 1; // a ring does not fit in the memory of the peripheral: this way the Wi-Fi does not disturb it
#endif
    const esp_err_t e = led_strip_new_rmt_device(&strip, &rmt, &s_strip);
    if (e != ESP_OK) ESP_LOGE("light", "not started: %s", esp_err_to_name(e));
}

void light_identify() { s_identify_until = esp_timer_get_time() + 5000000; }
void light_test(uint8_t r, uint8_t g, uint8_t b, uint32_t ms) {
    s_test = 1u << 24 | r << 16 | g << 8 | b;
    s_test_until = esp_timer_get_time() + ms * 1000LL;
}
void light_remote_listening() { s_remote_since = esp_timer_get_time(); }
void light_button_held(bool mute_ready, int reset_seconds) {
    s_mute_ready = mute_ready;
    s_reset_warning = reset_seconds;
}
void light_mute_refusal() { s_refusal_until = esp_timer_get_time() + 1500000; }

void light_loop() {
    if (!s_strip) return;
    const int64_t now = esp_timer_get_time();
    float strength;
    Color c = color(state_current(), now, strength);
    float amount = brightness();
    if (s_remote_since) {
        const State s = state_current();
        const bool dialogue = s == State::Listening || s == State::Thinking || s == State::Speaking;
        if (dialogue) amount = std::max(amount, 0.5f);
        else if (now - s_remote_since > 2000000) s_remote_since = 0;
    }
    strength *= amount;
    const bool muted = voice_metrics().muted;
    const State state = state_current();
    if (muted && state != State::Boot && state != State::Setup && state != State::Updating) {
        c = MUTED_RED;
        strength = MUTED_STRENGTH;
    }
    if (s_reset_warning > 0) { // visible also with the light off: it is about to erase everything
        c = flash_on(now, 100 * s_reset_warning + 100) ? Color{255, 0, 0} : Color{0, 0, 0};
        strength = 0.6f;
    } else if (s_mute_ready) { // "release now": red if the microphones go off, green if they come back on
        c = muted ? Color{0, 255, 0} : Color{255, 0, 0};
        strength = 0.6f;
    } else if (now < s_refusal_until) {
        c = flash_on(now, 300) ? Color{255, 0, 0} : Color{0, 0, 0};
        strength = 0.6f;
    } else if (now < s_test_until) {
        const uint32_t p = s_test;
        c = {static_cast<uint8_t>(p >> 16), static_cast<uint8_t>(p >> 8), static_cast<uint8_t>(p)};
        strength = 0.6f;
    } else if (now < s_identify_until) {
        c = flash_on(now, 400) ? Color{255, 255, 255} : Color{0, 0, 0};
        strength = 0.6f;
    }
    strength *= strength; // the eye does not see linearly
    const float sum = (c.r + c.g + c.b) * strength, limit = 7.65f * BOARD_LED_MAX; // 765 = full white
    if (sum > limit) strength *= limit / sum;
    const Color shown{static_cast<uint8_t>(c.r * strength), static_cast<uint8_t>(c.g * strength), static_cast<uint8_t>(c.b * strength)};
    if (shown == s_shown) return;
    s_shown = shown;
    for (int i = 0; i < BOARD_LEDS; i++) led_strip_set_pixel(s_strip, i, shown.r, shown.g, shown.b);
    led_strip_refresh(s_strip);
}
