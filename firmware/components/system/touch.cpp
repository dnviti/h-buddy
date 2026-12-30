#include "touch.h"

#include "soc/soc_caps.h"

#if SOC_TOUCH_SENSOR_VERSION == 1
#include "driver/touch_sens.h"
#include "esp_log.h"
#include "system.h"

namespace {
constexpr int CHANNEL = 8; // GPIO33
touch_channel_handle_t s_channel;
int s_threshold;
float s_base; // reading without fingers, followed slowly
bool s_pressed;

esp_err_t prepare() {
    touch_sensor_sample_config_t sample = TOUCH_SENSOR_V1_DEFAULT_SAMPLE_CONFIG(5.0, TOUCH_VOLT_LIM_L_0V5, TOUCH_VOLT_LIM_H_1V7);
    const touch_sensor_config_t c = TOUCH_SENSOR_DEFAULT_BASIC_CONFIG(1, &sample);
    touch_sensor_handle_t sensor;
    esp_err_t e = touch_sensor_new_controller(&c, &sensor);
    if (e != ESP_OK) return e;
    touch_channel_config_t config{};
    config.abs_active_thresh[0] = 1;
    config.charge_speed = TOUCH_CHARGE_SPEED_7;
    config.init_charge_volt = TOUCH_INIT_CHARGE_VOLT_DEFAULT;
    config.group = TOUCH_CHAN_TRIG_GROUP_BOTH;
    e = touch_sensor_new_channel(sensor, CHANNEL, &config, &s_channel);
    const touch_sensor_filter_config_t filter = TOUCH_SENSOR_DEFAULT_FILTER_CONFIG();
    if (e == ESP_OK) e = touch_sensor_config_filter(sensor, &filter);
    if (e == ESP_OK) e = touch_sensor_enable(sensor);
    if (e == ESP_OK) e = touch_sensor_start_continuous_scanning(sensor);
    return e;
}
} // namespace

void touch_start() {
    const bool enabled = with_config([](const Config& c) {
        s_threshold = c.touch_threshold;
        return c.touch;
    });
    if (!enabled) return;
    if (const esp_err_t e = prepare(); e != ESP_OK) {
        ESP_LOGE("touch", "not started: %s", esp_err_to_name(e));
        s_channel = nullptr;
    }
}

bool touch_pressed() {
    uint32_t value = 0;
    if (!s_channel || touch_channel_read_data(s_channel, TOUCH_CHAN_DATA_TYPE_SMOOTH, &value) != ESP_OK || !value) return false;
    if (s_base < 1) s_base = value;
    const float decrease = 100 * (s_base - value) / s_base; // a finger lowers the reading
    s_pressed = decrease > (s_pressed ? s_threshold * 0.6f : s_threshold);
    if (!s_pressed) s_base += (value - s_base) * 0.01f;
    return s_pressed;
}

#else // the other chips read the other way round and have other channels: to be written when there is a pad to test
void touch_start() {}
bool touch_pressed() { return false; }
#endif
