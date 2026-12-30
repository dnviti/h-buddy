// The real esp_audio_pdm.cpp on a fake board. It checks two things that do not show at once on the board:
//  - the microphone wires are always held to ground by the internal resistor, and when off the clock is stopped and low;
//  - switching the microphones off and on while the speakers play, the block numbers stay the right ones for the echo.
#include "../components/voice/src/esp_audio_pdm.cpp"
#include <utility>

#include "check.h"

namespace {

enum class Driver : uint8_t { None, Software, Controller };
struct Pin {
    gpio_pull_mode_t pull = GPIO_FLOATING;
    Driver driver = Driver::None;
    uint32_t level = 1;
};
constinit Pin g_pins[64]; // ready before the constructors, like the real registers

} // namespace

struct Channel {
    bool is_rx, running = false;
    i2s_event_callbacks_t notifications{};
    void* ctx = nullptr;
    int64_t started = 0, blocks = 0;
};

namespace {

int64_t g_time = 1'000'000, g_flash_until = 0; // microseconds; until g_flash_until the notifications wait
Channel* g_speakers = nullptr;
Channel* g_mics = nullptr;
int g_task;
uint32_t g_notifications = 0;
bool g_reconfig_fails = false, g_enable_fails = false;

void notify(Channel& c) {
    i2s_event_data_t d;
    const auto f = c.is_rx ? c.notifications.on_recv : c.notifications.on_sent;
    if (f != nullptr) f(&c, &d, c.ctx);
}

// Lets time pass until the next notification; those covered by the flash become a single one.
void next_notification() {
    int64_t when = INT64_MAX;
    for (Channel* c : {g_speakers, g_mics})
        if (c != nullptr && c->running) when = std::min(when, c->started + (c->blocks + 1) * 10'000);
    if (when == INT64_MAX) return;
    g_time = std::max({g_time, when, g_flash_until}) + 5;
    for (Channel* c : {g_speakers, g_mics}) {
        if (c == nullptr || !c->running) continue;
        const int64_t finished_count = (g_time - c->started) / 10'000;
        if (finished_count == c->blocks) continue;
        c->blocks = finished_count;
        notify(*c);
    }
}

void touch(gpio_num_t p, bool output) {
    if (p < 0) return;
    g_pins[p].pull = GPIO_FLOATING;
    if (output) g_pins[p].driver = Driver::Controller;
}

} // namespace

UBaseType_t uxTaskPriorityGet(TaskHandle_t) { return 11; }
void vTaskPrioritySet(TaskHandle_t, UBaseType_t) {}
TaskHandle_t xTaskGetCurrentTaskHandle() { return &g_task; }
void vTaskNotifyGiveFromISR(TaskHandle_t, BaseType_t*) { ++g_notifications; }
uint32_t ulTaskNotifyTake(BaseType_t, uint32_t wait) {
    if (wait > 0 && g_notifications == 0) next_notification();
    return std::exchange(g_notifications, 0);
}
void vTaskDelay(uint32_t ms) { g_time += ms * 1000; }
int64_t esp_timer_get_time() { return g_time; }

esp_err_t gpio_set_pull_mode(gpio_num_t p, gpio_pull_mode_t m) {
    g_pins[p].pull = m;
    return ESP_OK;
}
esp_err_t gpio_set_level(gpio_num_t p, uint32_t l) {
    g_pins[p].level = l;
    return ESP_OK;
}
esp_err_t gpio_set_direction(gpio_num_t, gpio_mode_t) { return ESP_OK; }
void esp_rom_gpio_connect_out_signal(uint32_t p, uint32_t signal, bool, bool) {
    g_pins[p].driver = signal == SIG_GPIO_OUT_IDX ? Driver::Software : Driver::Controller;
}

esp_err_t i2s_new_channel(const i2s_chan_config_t*, i2s_chan_handle_t* tx, i2s_chan_handle_t* rx) {
    if (tx != nullptr) *tx = g_speakers = new Channel{false};
    if (rx != nullptr) *rx = g_mics = new Channel{true};
    return ESP_OK;
}
esp_err_t i2s_del_channel(i2s_chan_handle_t c) {
    if (c->is_rx) touch(pins::MIC_SD_A, false), touch(pins::MIC_SD_B, false);
    (c->is_rx ? g_mics : g_speakers) = nullptr;
    delete c;
    return ESP_OK;
}
esp_err_t i2s_channel_reconfig_pdm_rx_gpio(i2s_chan_handle_t, const i2s_pdm_rx_gpio_config_t* g) {
    touch(g->clk, true);
    for (const gpio_num_t d : g->dins) touch(d, false);
    return g_reconfig_fails ? ESP_FAIL : ESP_OK;
}
esp_err_t i2s_channel_init_pdm_rx_mode(i2s_chan_handle_t c, const i2s_pdm_rx_config_t* m) { return i2s_channel_reconfig_pdm_rx_gpio(c, &m->gpio_cfg); }
esp_err_t i2s_channel_init_std_mode(i2s_chan_handle_t, const i2s_std_config_t*) { return ESP_OK; }
esp_err_t i2s_channel_register_event_callback(i2s_chan_handle_t c, const i2s_event_callbacks_t* a, void* ctx) {
    c->notifications = *a;
    c->ctx = ctx;
    return ESP_OK;
}
esp_err_t i2s_channel_enable(i2s_chan_handle_t c) {
    if (c->running || (c->is_rx && g_enable_fails)) return ESP_FAIL;
    c->running = true;
    c->started = g_time;
    c->blocks = 0;
    return ESP_OK;
}
esp_err_t i2s_channel_disable(i2s_chan_handle_t c) { return std::exchange(c->running, false) ? ESP_OK : ESP_FAIL; }
esp_err_t i2s_channel_read(i2s_chan_handle_t c, void*, size_t n, size_t* read_count, uint32_t) {
    if (!c->running) return ESP_FAIL;
    const int64_t before = c->blocks;
    while (c->blocks == before) next_notification();
    *read_count = n;
    return ESP_OK;
}
esp_err_t i2s_channel_write(i2s_chan_handle_t, const void*, size_t n, size_t* written, uint32_t) {
    *written = n;
    return ESP_OK;
}

namespace {

using voice::Audio;

void check_wires(const char* when) {
    for (const int p : {44, 42}) CHECK(g_pins[p].pull == GPIO_PULLDOWN_ONLY, "GPIO%d without a resistor to ground: %s", p, when);
}
void check_clock_stopped(const char* when) {
    const Pin& c = g_pins[pins::PDM_CLK];
    CHECK(c.driver == Driver::Software && c.level == 0 && (g_mics == nullptr || !g_mics->running), "clock not stopped: %s", when);
}
// Reads a while and compares the number given by the firmware with the real one, which the fake board knows.
void check_in_step(Audio& a, const char* when) {
    std::array<int32_t, voice::kMics * voice::kMicBlock> x;
    const int64_t offset_us = (g_mics->started - g_speakers->started) % 10'000;
    CHECK(offset_us < 100, "started %lld us after the start of the block: %s", (long long)offset_us, when);
    for (int i = 0; i < 40; ++i) {
        const bool good = a.read(x.data());
        CHECK(good == (i >= 10), "the first 100 ms are discarded: %s", when);
        const int64_t actual = (g_mics->started - g_speakers->started) / 10'000 + g_mics->blocks - 1;
        CHECK(a.heard() == actual, "block %u instead of %lld: %s", a.heard(), (long long)actual, when);
    }
}

} // namespace

int main() {
    CHECK(pins::MIC_SD_A == 44 && pins::MIC_SD_B == 42);
    check_wires("before starting the voice");
    for (const bool reduced : {false, true}) {
        Audio a;
        a.reduced_clock(reduced);
        CHECK(a.open() == ESP_OK);
        check_wires("audio open, microphones off");
        check_clock_stopped("powered on with the mute saved");
        for (int turn = 0; turn < 50; ++turn) {
            for (int i = 0; i < turn % 7; ++i) next_notification();
            g_time += turn * 137 % 9'000; // the command arrives at any point of the block
            if (turn % 5 == 0) g_flash_until = g_time + 35'000;
            a.mics(true);
            CHECK(a.mics_on());
            CHECK(g_pins[pins::PDM_CLK].driver == Driver::Controller);
            check_wires("microphones on");
            check_in_step(a, "just switched on");
            g_flash_until = g_time + 47'000; // several blocks, a single notification
            std::array<int32_t, voice::kMics * voice::kMicBlock> x;
            for (int i = 0; i < 20; ++i) a.read(x.data());
            const int64_t actual = (g_mics->started - g_speakers->started) / 10'000 + g_mics->blocks - 1;
            CHECK(a.heard() == actual, "after a flash write: %u instead of %lld", a.heard(), (long long)actual);
            a.mics(false);
            CHECK(!a.mics_on() && !a.read(x.data()));
            check_wires("muted");
            check_clock_stopped("muted");
        }
        for (bool* fault : {&g_reconfig_fails, &g_enable_fails}) {
            *fault = true;
            a.mics(true);
            CHECK(!a.mics_on());
            check_wires("switch-on failed");
            check_clock_stopped("switch-on failed");
            *fault = false;
        }
        a.mics(true);
        a.close();
        check_wires("audio closed");
        check_clock_stopped("audio closed");
    }
    return passed();
}
