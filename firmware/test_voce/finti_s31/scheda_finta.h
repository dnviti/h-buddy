// Una ESP32-S31 finta quanto basta a esp_audio_pdm.cpp: piedini, due controllori I2S e un orologio simulato.
// Il driver finto è il caso peggiore: ogni volta che tocca un piedino ne toglie la resistenza interna.
#pragma once

#include <cstddef>
#include <cstdint>
#include <map>

#include "esp_err.h"

using TaskHandle_t = int*;
using BaseType_t = int;
using UBaseType_t = unsigned;
constexpr BaseType_t pdTRUE = 1, pdFALSE = 0;
#define configMAX_PRIORITIES 25
#define pdMS_TO_TICKS(x) (x)
UBaseType_t uxTaskPriorityGet(TaskHandle_t);
void vTaskPrioritySet(TaskHandle_t, UBaseType_t);
TaskHandle_t xTaskGetCurrentTaskHandle();
uint32_t ulTaskNotifyTake(BaseType_t, uint32_t);
void vTaskNotifyGiveFromISR(TaskHandle_t, BaseType_t*);
void vTaskDelay(uint32_t);
int64_t esp_timer_get_time();

using gpio_num_t = int;
enum gpio_pull_mode_t { GPIO_PULLUP_ONLY, GPIO_PULLDOWN_ONLY, GPIO_PULLUP_PULLDOWN, GPIO_FLOATING };
enum gpio_mode_t { GPIO_MODE_INPUT, GPIO_MODE_OUTPUT };
esp_err_t gpio_set_pull_mode(gpio_num_t, gpio_pull_mode_t);
esp_err_t gpio_set_level(gpio_num_t, uint32_t);
esp_err_t gpio_set_direction(gpio_num_t, gpio_mode_t);
void esp_rom_gpio_connect_out_signal(uint32_t, uint32_t, bool, bool);

struct Canale;
using i2s_chan_handle_t = Canale*;
struct i2s_event_data_t {};
using i2s_isr_callback_t = bool (*)(i2s_chan_handle_t, i2s_event_data_t*, void*);
struct i2s_event_callbacks_t {
    i2s_isr_callback_t on_recv, on_recv_q_ovf, on_sent, on_send_q_ovf;
};
struct i2s_chan_config_t {
    int id;
    uint32_t dma_desc_num, dma_frame_num;
    bool auto_clear_after_cb;
};
#define I2S_NUM_0 0
#define I2S_NUM_1 1
#define I2S_ROLE_MASTER 0
#define I2S_GPIO_UNUSED (-1)
#define I2S_CHANNEL_DEFAULT_CONFIG(id, ruolo) i2s_chan_config_t{id, 0, 0, false}
enum { I2S_CLK_SRC_DEFAULT, I2S_CLK_SRC_APLL };
enum { I2S_PDM_DSR_8S, I2S_PDM_DSR_16S };
enum { I2S_MCLK_MULTIPLE_512 = 512 };
enum { I2S_DATA_BIT_WIDTH_16BIT, I2S_DATA_BIT_WIDTH_32BIT, I2S_SLOT_MODE_STEREO };
enum i2s_pdm_slot_mask_t { I2S_PDM_RX_LINE0_SLOT_RIGHT = 1, I2S_PDM_RX_LINE0_SLOT_LEFT = 2, I2S_PDM_RX_LINE1_SLOT_RIGHT = 4, I2S_PDM_RX_LINE1_SLOT_LEFT = 8 };
struct i2s_pdm_rx_gpio_config_t {
    gpio_num_t clk;
    gpio_num_t dins[4];
};
struct i2s_pdm_rx_config_t {
    struct {
        uint32_t sample_rate_hz;
        int clk_src, dn_sample_mode;
        uint32_t bclk_div;
    } clk_cfg;
    struct {
        uint32_t amplify_num;
        i2s_pdm_slot_mask_t slot_mask;
    } slot_cfg;
    i2s_pdm_rx_gpio_config_t gpio_cfg;
};
#define I2S_PDM_RX_CLK_DEFAULT_CONFIG(hz) {hz, I2S_CLK_SRC_DEFAULT, I2S_PDM_DSR_8S, 8}
#define I2S_PDM_RX_SLOT_PCM_FMT_DEFAULT_CONFIG(bit, modo) {}
struct i2s_std_config_t {
    struct {
        uint32_t sample_rate_hz;
        int clk_src, mclk_multiple;
    } clk_cfg;
    struct {
        int bit;
    } slot_cfg;
    struct {
        gpio_num_t mclk, bclk, ws, dout, din;
    } gpio_cfg;
};
#define I2S_STD_CLK_DEFAULT_CONFIG(hz) {hz, I2S_CLK_SRC_DEFAULT, 256}
#define I2S_STD_PHILIPS_SLOT_DEFAULT_CONFIG(bit, modo) {bit}

esp_err_t i2s_new_channel(const i2s_chan_config_t*, i2s_chan_handle_t* suona, i2s_chan_handle_t* ascolta);
esp_err_t i2s_del_channel(i2s_chan_handle_t);
esp_err_t i2s_channel_init_pdm_rx_mode(i2s_chan_handle_t, const i2s_pdm_rx_config_t*);
esp_err_t i2s_channel_reconfig_pdm_rx_gpio(i2s_chan_handle_t, const i2s_pdm_rx_gpio_config_t*);
esp_err_t i2s_channel_init_std_mode(i2s_chan_handle_t, const i2s_std_config_t*);
esp_err_t i2s_channel_register_event_callback(i2s_chan_handle_t, const i2s_event_callbacks_t*, void*);
esp_err_t i2s_channel_enable(i2s_chan_handle_t);
esp_err_t i2s_channel_disable(i2s_chan_handle_t);
esp_err_t i2s_channel_read(i2s_chan_handle_t, void*, size_t, size_t*, uint32_t);
esp_err_t i2s_channel_write(i2s_chan_handle_t, const void*, size_t, size_t*, uint32_t);
