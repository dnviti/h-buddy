#include <cstring>

#include "button_logic.h"
#include "button_press.h"
#include "driver/gpio.h"
#include "esp_log.h"
#include "esp_timer.h"
#include "light.h"
#include "system.h"
#include "touch.h"

static const char* TAG = "button";

namespace {
using Action = ButtonLogic::Action;
ButtonLogic s_button;

void short_press() {
    char action[8];
    with_config([&](const Config& c) { return strlcpy(action, c.button_short, sizeof action); });
    ESP_LOGI(TAG, "action: %s", action);
    if (!strcmp(action, "talk")) button_press(ButtonOrigin::Button);
    else if (!strcmp(action, "stop")) voice_stop();
}

void factory_reset() {
    ESP_LOGW(TAG, "factory reset");
    config_erase();
    restart_in(300, "factory_reset");
}
} // namespace

void button_start() {
    gpio_config_t c{};
    c.pin_bit_mask = 1ULL << pins::BUTTON;
    c.mode = GPIO_MODE_INPUT;
    c.pull_up_en = GPIO_PULLUP_ENABLE;
    gpio_config(&c);
    touch_start();
}

void button_loop() {
    const bool wire = gpio_get_level(static_cast<gpio_num_t>(pins::BUTTON)) == 0;
    const bool allowed = with_config([](const Config& c) { return c.button_factory_reset; });
    const Action a = s_button.step(esp_timer_get_time(), wire, touch_pressed(), allowed);
    light_button_held(s_button.mute_ready(allowed), s_button.warning_s(allowed));
    switch (a) {
    case Action::None: break;
    case Action::Short: short_press(); break;
    case Action::Mute: mute_set(!voice_metrics().muted, "button"); break;
    case Action::FactoryReset: factory_reset(); break;
    }
}
