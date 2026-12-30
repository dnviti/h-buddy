#include "temperatura.h"

#include "soc/soc_caps.h"

#if SOC_TEMP_SENSOR_SUPPORTED
#include "driver/temperature_sensor.h"

float temperatura_chip() {
    static temperature_sensor_handle_t sensore = [] {
        temperature_sensor_handle_t s = nullptr;
        const temperature_sensor_config_t c = TEMPERATURE_SENSOR_CONFIG_DEFAULT(20, 100);
        if (temperature_sensor_install(&c, &s) != ESP_OK || temperature_sensor_enable(s) != ESP_OK) s = nullptr;
        return s;
    }();
    float gradi = 0;
    if (sensore) temperature_sensor_get_celsius(sensore, &gradi);
    return gradi;
}

#else
#include "esp_rom_sys.h"
#include "soc/sens_reg.h"

// L'ESP32 di prima generazione ha un sensore interno non tarato, senza driver ufficiale: vale per le variazioni, non come termometro.
float temperatura_chip() {
    SET_PERI_REG_BITS(SENS_SAR_MEAS_WAIT2_REG, SENS_FORCE_XPD_SAR, 3, SENS_FORCE_XPD_SAR_S);
    SET_PERI_REG_BITS(SENS_SAR_TSENS_CTRL_REG, SENS_TSENS_CLK_DIV, 10, SENS_TSENS_CLK_DIV_S);
    CLEAR_PERI_REG_MASK(SENS_SAR_TSENS_CTRL_REG, SENS_TSENS_POWER_UP | SENS_TSENS_DUMP_OUT);
    SET_PERI_REG_MASK(SENS_SAR_TSENS_CTRL_REG, SENS_TSENS_POWER_UP_FORCE | SENS_TSENS_POWER_UP);
    esp_rom_delay_us(100);
    SET_PERI_REG_MASK(SENS_SAR_TSENS_CTRL_REG, SENS_TSENS_DUMP_OUT);
    esp_rom_delay_us(5);
    const uint32_t grezzo = GET_PERI_REG_BITS2(SENS_SAR_SLAVE_ADDR3_REG, SENS_TSENS_OUT, SENS_TSENS_OUT_S);
    CLEAR_PERI_REG_MASK(SENS_SAR_TSENS_CTRL_REG, SENS_TSENS_POWER_UP | SENS_TSENS_POWER_UP_FORCE | SENS_TSENS_DUMP_OUT);
    return (static_cast<float>(grezzo) - 32) / 1.8f;
}
#endif
