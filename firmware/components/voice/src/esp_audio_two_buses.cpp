// HW-394 test bench: microphones on the first controller at 16 kHz, speakers on the second at 48 kHz.
#include "common.h"
#include "driver/gpio.h"
#include "esp_audio.h"
#include "esp_check.h"

namespace voice {
namespace {

constexpr const char* TAG = "voice_i2s";
constexpr uint32_t kWaitMs = 30;

gpio_num_t pin(int n) { return static_cast<gpio_num_t>(n); }

i2s_std_config_t base(uint32_t rate, i2s_data_bit_width_t bit, int bclk, int ws) {
    i2s_std_config_t s{};
    s.clk_cfg = I2S_STD_CLK_DEFAULT_CONFIG(rate);
    s.slot_cfg = I2S_STD_PHILIPS_SLOT_DEFAULT_CONFIG(bit, I2S_SLOT_MODE_STEREO);
    s.gpio_cfg.mclk = I2S_GPIO_UNUSED;
    s.gpio_cfg.bclk = pin(bclk);
    s.gpio_cfg.ws = pin(ws);
    s.gpio_cfg.dout = I2S_GPIO_UNUSED;
    s.gpio_cfg.din = I2S_GPIO_UNUSED;
    return s;
}

} // namespace

// INMP441: SCK between 0.5 and 3.2 MHz and 64 periods per sample. At 16 kHz with two 32-bit slots that is 1.024 MHz.
// MAX98357A: at 48 kHz it accepts 32 periods. BCLK and LRC start and stop together: the datasheet forbids
// removing LRC while leaving BCLK.
esp_err_t Audio::open() {
    if (is_open()) return ESP_OK;
    i2s_chan_config_t c = I2S_CHANNEL_DEFAULT_CONFIG(I2S_NUM_0, I2S_ROLE_MASTER);
    c.dma_desc_num = 6; // 60 ms of margin for the reading task
    c.dma_frame_num = kMicBlock;
    ESP_RETURN_ON_ERROR(i2s_new_channel(&c, nullptr, &mics_), TAG, "microphone channel");
    auto s = base(16000, I2S_DATA_BIT_WIDTH_32BIT, pins::MIC_SCK, pins::MIC_WS);
    s.gpio_cfg.din = pin(pins::MIC_SD);
    i2s_event_callbacks_t notifications{};
    notifications.on_recv_q_ovf = [](i2s_chan_handle_t, i2s_event_data_t*, void* ctx) {
        static_cast<Audio*>(ctx)->lost_.fetch_add(1, std::memory_order_relaxed);
        return false;
    };
    esp_err_t e = i2s_channel_init_std_mode(mics_, &s);
    // Disconnected wire: with the internal resistor zeros are read and not noise.
    if (e == ESP_OK) e = gpio_set_pull_mode(pin(pins::MIC_SD), GPIO_PULLDOWN_ONLY);
    if (e == ESP_OK) e = i2s_channel_register_event_callback(mics_, &notifications, this);

    c = I2S_CHANNEL_DEFAULT_CONFIG(I2S_NUM_1, I2S_ROLE_MASTER);
    c.dma_desc_num = 4;
    c.dma_frame_num = kOutputBlock;
    c.auto_clear_after_cb = true; // if a block is missing silence comes out, not the last sound repeated
    if (e == ESP_OK) e = i2s_new_channel(&c, &speakers_, nullptr);
    s = base(48000, I2S_DATA_BIT_WIDTH_16BIT, pins::AMP_BCLK, pins::AMP_LRC);
    s.gpio_cfg.dout = pin(pins::AMP_DIN);
    if (e == ESP_OK) e = i2s_channel_init_std_mode(speakers_, &s);
    if (e != ESP_OK) close();
    return e;
}

void Audio::close() {
    power_off();
    if (speakers_ != nullptr) i2s_del_channel(speakers_);
    mics(false);
    if (mics_ != nullptr) i2s_del_channel(mics_);
    speakers_ = mics_ = nullptr;
}

void Audio::mics(bool on) {
    if (mics_ == nullptr || on == mics_on_) return;
    warmup_ = kWarmup;
    if (on) mics_on_ = i2s_channel_enable(mics_) == ESP_OK;
    else mics_on_ = i2s_channel_disable(mics_) != ESP_OK;
}

bool Audio::read(int32_t* samples) {
    size_t read_count = 0;
    constexpr size_t kBytes = kMics * kMicBlock * sizeof(int32_t);
    if (!mics_on_) {
        vTaskDelay(1);
        return false;
    }
    if (i2s_channel_read(mics_, samples, kBytes, &read_count, kWaitMs) != ESP_OK || read_count != kBytes) return false;
    if (warmup_ == 0) return true;
    --warmup_;
    return false;
}

void Audio::power_on() {
    if (speakers_ != nullptr && !powered_) powered_ = i2s_channel_enable(speakers_) == ESP_OK;
}

void Audio::power_off() {
    if (powered_) i2s_channel_disable(speakers_);
    powered_ = false;
}

bool Audio::write(const int16_t* stereo) {
    size_t written = 0;
    constexpr size_t kBytes = 2 * kOutputBlock * sizeof(int16_t);
    return powered_ && i2s_channel_write(speakers_, stereo, kBytes, &written, 100) == ESP_OK && written == kBytes;
}

} // namespace voice
