#include "button_press.h"

#include <atomic>

#include "esp_log.h"
#include "esp_timer.h"
#include "light.h"

namespace {
constexpr int64_t VIRTUAL_PAUSE = 500000;
std::atomic<int64_t> s_last_virtual{-VIRTUAL_PAUSE};
constexpr const char* ORIGINS[] = {"button", "web", "ha", "mqtt"};
constexpr const char* RESULTS[] = {"listening", "cancelled", "stopped", "muted", "no_microphones", "busy", "offline"};

bool too_soon() {
    const int64_t now = esp_timer_get_time();
    int64_t previous = s_last_virtual;
    return now - previous < VIRTUAL_PAUSE || !s_last_virtual.compare_exchange_strong(previous, now);
}

bool board_busy() { // in these states voice is not started or has been stopped
    const State s = state_current();
    return s == State::Boot || s == State::Setup || s == State::Updating;
}
} // namespace

const char* result_name(ButtonResult e) { return RESULTS[static_cast<int>(e)]; }

ButtonResult button_press(ButtonOrigin origin) {
    const bool virtual_press = origin != ButtonOrigin::Button;
    const ButtonResult e = (virtual_press && too_soon()) || board_busy() ? ButtonResult::Busy : voice_button(virtual_press);
    ESP_LOGI("button", "from %s: %s", ORIGINS[static_cast<int>(origin)], result_name(e));
    if (e == ButtonResult::Listening && virtual_press) light_remote_listening();
    if (e == ButtonResult::Muted) light_mute_refusal();
    // Whoever presses from the page, Home Assistant or MQTT gets the result; for the real button it is written on the page.
    if (e == ButtonResult::NoMicrophones && !virtual_press) event_error("no_microphones", "No microphone connected: write the question on the page.");
    return e;
}
