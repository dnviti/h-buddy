#include "tocco.h"

#include "soc/soc_caps.h"

#if SOC_TOUCH_SENSOR_VERSION == 1
#include "driver/touch_sens.h"
#include "esp_log.h"
#include "sistema.h"

namespace {
constexpr int CANALE = 8; // GPIO33
touch_channel_handle_t s_canale;
int s_soglia;
float s_base; // lettura senza dita, seguita lentamente
bool s_premuto;

esp_err_t prepara() {
    touch_sensor_sample_config_t misura = TOUCH_SENSOR_V1_DEFAULT_SAMPLE_CONFIG(5.0, TOUCH_VOLT_LIM_L_0V5, TOUCH_VOLT_LIM_H_1V7);
    const touch_sensor_config_t c = TOUCH_SENSOR_DEFAULT_BASIC_CONFIG(1, &misura);
    touch_sensor_handle_t sensore;
    esp_err_t e = touch_sensor_new_controller(&c, &sensore);
    if (e != ESP_OK) return e;
    touch_channel_config_t canale{};
    canale.abs_active_thresh[0] = 1;
    canale.charge_speed = TOUCH_CHARGE_SPEED_7;
    canale.init_charge_volt = TOUCH_INIT_CHARGE_VOLT_DEFAULT;
    canale.group = TOUCH_CHAN_TRIG_GROUP_BOTH;
    e = touch_sensor_new_channel(sensore, CANALE, &canale, &s_canale);
    const touch_sensor_filter_config_t filtro = TOUCH_SENSOR_DEFAULT_FILTER_CONFIG();
    if (e == ESP_OK) e = touch_sensor_config_filter(sensore, &filtro);
    if (e == ESP_OK) e = touch_sensor_enable(sensore);
    if (e == ESP_OK) e = touch_sensor_start_continuous_scanning(sensore);
    return e;
}
} // namespace

void tocco_avvia() {
    const bool attivo = con_config([](const Config& c) {
        s_soglia = c.tocco_soglia;
        return c.tocco;
    });
    if (!attivo) return;
    if (const esp_err_t e = prepara(); e != ESP_OK) {
        ESP_LOGE("tocco", "non avviato: %s", esp_err_to_name(e));
        s_canale = nullptr;
    }
}

bool tocco_premuto() {
    uint32_t valore = 0;
    if (!s_canale || touch_channel_read_data(s_canale, TOUCH_CHAN_DATA_TYPE_SMOOTH, &valore) != ESP_OK || !valore) return false;
    if (s_base < 1) s_base = valore;
    const float calo = 100 * (s_base - valore) / s_base; // un dito fa scendere la lettura
    s_premuto = calo > (s_premuto ? s_soglia * 0.6f : s_soglia);
    if (!s_premuto) s_base += (valore - s_base) * 0.01f;
    return s_premuto;
}

#else // gli altri chip leggono al contrario e hanno altri canali: da scrivere quando ci sarà una piastra da provare
void tocco_avvia() {}
bool tocco_premuto() { return false; }
#endif
