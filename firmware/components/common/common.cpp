#include "common.h"

#include <atomic>
#include <cstdlib>
#include <cstring>

ESP_EVENT_DEFINE_BASE(HB_EVENTS);

static std::atomic<State> s_state{State::Boot};

State state_current() { return s_state.load(std::memory_order_relaxed); }

void state_set(State next) {
    if (s_state.exchange(next) != next) event_post(HbEvent::State, &next, sizeof next);
}

const char* state_name(State s) {
    static constexpr const char* NAMES[] = {"boot",     "setup",    "offline", "idle",  "listening",
                                            "thinking", "speaking", "muted",   "error", "updating"};
    return NAMES[static_cast<uint8_t>(s)];
}

bool event_post(HbEvent event, const void* data, size_t length) {
    return esp_event_post(HB_EVENTS, static_cast<int32_t>(event), data, length, 0) == ESP_OK;
}

bool event_text(HbEvent event, const char* text) {
    constexpr size_t MAX_BYTES = 1500;
    size_t n = strlen(text);
    if (n <= MAX_BYTES) return event_post(event, text, n + 1);
    n = MAX_BYTES;
    while (n > 0 && (static_cast<uint8_t>(text[n]) & 0xC0) == 0x80) n--; // does not split a UTF-8 character
    char* cut = static_cast<char*>(malloc(n + 1));
    if (!cut) return false;
    memcpy(cut, text, n);
    cut[n] = 0;
    const bool ok = event_post(event, cut, n + 1);
    free(cut);
    return ok;
}

bool event_error(const char* code, const char* message) {
    ErrorData d{};
    strlcpy(d.code, code, sizeof d.code);
    strlcpy(d.message, message, sizeof d.message);
    return event_post(HbEvent::Error, &d, sizeof d);
}
