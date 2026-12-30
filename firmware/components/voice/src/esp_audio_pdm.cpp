// ESP32-S31: four PDM microphones on the first controller, which converts them to PCM by itself, and I2S speakers on the second one.
// The two clocks come from the same APLL with an exact ratio: echo and reference never slide against each other.
// The microphones are switched on and off while the speakers play: they start at the beginning of a speaker block and take its number.
// The start notification arrives while the block is still in the controller's queue, so the echo arrives after its reference.
// The offset between the two stays fixed as long as the microphones are on.
// NEVER TESTED ON THE BOARD. To check first: the offset (the "echo: delay" line of test mode) and the order of the microphones.
#include <algorithm>
#include <cmath>

#include "board.h"
#include "driver/gpio.h"
#include "driver/i2s_pdm.h"
#include "esp_audio.h"
#include "esp_check.h"
#include "esp_log.h"
#include "esp_rom_gpio.h"
#include "esp_timer.h"
#include "soc/gpio_sig_map.h"

namespace voice {
namespace {

constexpr const char* TAG = "voice_i2s";
constexpr uint32_t kWaitMs = 30;
constexpr uint32_t kSpeakerQueue = 4;     // blocks: 40 ms pass between writing and hearing
constexpr uint32_t kMicQueue = 6;
constexpr uint32_t kMaxLate = 100; // microseconds

// Where each microphone sits in the data: on each line the one with SELECT at 3.3 V arrives first, then the one with SELECT to ground.
// M1 and M3 have SELECT to ground, M2 and M4 to 3.3 V. The order is documented for the ESP32-S3, not for the S31: it must be checked
// by tapping gently on one microphone at a time and watching which level rises on the page.
constexpr size_t kSlot[kMics] = {1, 0, 3, 2};

// The whole firmware assumes -26 dBFS microphones. The difference is recovered at once, inside the conversion to 16 bit.
uint32_t mic_amplification() {
    return static_cast<uint32_t>(std::clamp(std::round(std::pow(10.0f, (-26.0f - geometry::MICROPHONE_DBFS) / 20.0f)), 1.0f, 15.0f));
}

gpio_num_t pin(int n) { return static_cast<gpio_num_t>(n); }

i2s_pdm_rx_gpio_config_t mic_pins() {
    i2s_pdm_rx_gpio_config_t g{};
    g.clk = pin(pins::PDM_CLK);
    for (gpio_num_t& d : g.dins) d = I2S_GPIO_UNUSED;
    g.dins[0] = pin(pins::MIC_SD_A);
    g.dins[1] = pin(pins::MIC_SD_B);
    return g;
}

// The internal resistor is the only thing holding the wires steady when a cable is unplugged or the microphones, without a clock, leave them floating.
void wires_to_ground() {
    for (const int wire : {pins::MIC_SD_A, pins::MIC_SD_B}) gpio_set_pull_mode(pin(wire), GPIO_PULLDOWN_ONLY);
}

// From power-on, before app_main: it holds even if the voice never starts (recovery mode).
[[maybe_unused]] const bool s_wires_to_ground = (wires_to_ground(), true);

// The pin leaves the audio controller and stays low: when they are off no clock can reach the microphones.
void stop_clock() {
    const gpio_num_t clk = pin(pins::PDM_CLK);
    gpio_set_level(clk, 0);
    gpio_set_direction(clk, GPIO_MODE_OUTPUT);
    esp_rom_gpio_connect_out_signal(clk, SIG_GPIO_OUT_IDX, false, false);
    wires_to_ground();
}

} // namespace

esp_err_t Audio::open() {
    if (is_open()) return ESP_OK;
    lost_ = skipped_ = out_count_ = 0;
    reduced_ = reduced_wanted_;
    read_count_ = heard_ = written_ = play_block_ = 0;

    i2s_chan_config_t c = I2S_CHANNEL_DEFAULT_CONFIG(I2S_NUM_0, I2S_ROLE_MASTER);
    c.dma_desc_num = kMicQueue;
    c.dma_frame_num = ratio() * kBlock * kMics / 2; // the driver always counts two slots at a time
    ESP_RETURN_ON_ERROR(i2s_new_channel(&c, nullptr, &mics_), TAG, "microphone channel");
    i2s_pdm_rx_config_t m{};
    m.clk_cfg = I2S_PDM_RX_CLK_DEFAULT_CONFIG(48000); // 64 times: 3.072 MHz, the frequency at which the SNR is measured
    if (reduced_) {
        // 16 kHz times 128: 2.048 MHz. Twelve times that is still 24.576 MHz: the APLL stays the speakers' one.
        m.clk_cfg.sample_rate_hz = 16000;
        m.clk_cfg.dn_sample_mode = I2S_PDM_DSR_16S;
        m.clk_cfg.bclk_div = 12;
    }
    m.clk_cfg.clk_src = I2S_CLK_SRC_APLL;
    m.slot_cfg = I2S_PDM_RX_SLOT_PCM_FMT_DEFAULT_CONFIG(I2S_DATA_BIT_WIDTH_16BIT, I2S_SLOT_MODE_STEREO);
    m.slot_cfg.amplify_num = mic_amplification();
    m.slot_cfg.slot_mask = static_cast<i2s_pdm_slot_mask_t>(I2S_PDM_RX_LINE0_SLOT_RIGHT | I2S_PDM_RX_LINE0_SLOT_LEFT |
                                                            I2S_PDM_RX_LINE1_SLOT_RIGHT | I2S_PDM_RX_LINE1_SLOT_LEFT);
    m.gpio_cfg = mic_pins();
    esp_err_t e = i2s_channel_init_pdm_rx_mode(mics_, &m);
    if (e == ESP_OK) stop_clock();

    c = I2S_CHANNEL_DEFAULT_CONFIG(I2S_NUM_1, I2S_ROLE_MASTER);
    c.dma_desc_num = kSpeakerQueue;
    c.dma_frame_num = kOutputBlock;
    c.auto_clear_after_cb = true; // if a block is missing silence comes out, not the last sound repeated
    if (e == ESP_OK) e = i2s_new_channel(&c, &speakers_, nullptr);
    i2s_std_config_t s{};
    s.clk_cfg = I2S_STD_CLK_DEFAULT_CONFIG(48000);
    s.clk_cfg.clk_src = I2S_CLK_SRC_APLL;
    s.clk_cfg.mclk_multiple = I2S_MCLK_MULTIPLE_512; // 24.576 MHz like the microphones: both ask for the same APLL
    s.slot_cfg = I2S_STD_PHILIPS_SLOT_DEFAULT_CONFIG(I2S_DATA_BIT_WIDTH_32BIT, I2S_SLOT_MODE_STEREO);
    s.gpio_cfg.mclk = I2S_GPIO_UNUSED;
    s.gpio_cfg.bclk = pin(pins::AUDIO_BCLK);
    s.gpio_cfg.ws = pin(pins::AUDIO_WS);
    s.gpio_cfg.dout = pin(pins::AMP_DIN);
    s.gpio_cfg.din = I2S_GPIO_UNUSED;
    if (e == ESP_OK) e = i2s_channel_init_std_mode(speakers_, &s);

    i2s_event_callbacks_t listen_loop{};
    listen_loop.on_recv = [](i2s_chan_handle_t, i2s_event_data_t*, void* ctx) {
        Audio& a = *static_cast<Audio*>(ctx);
        a.lost_ += static_cast<uint32_t>(a.mic_counter_.notification(esp_timer_get_time()) - 1);
        return false;
    };
    listen_loop.on_recv_q_ovf = [](i2s_chan_handle_t, i2s_event_data_t*, void* ctx) {
        static_cast<Audio*>(ctx)->lost_.fetch_add(1, std::memory_order_relaxed);
        return false;
    };
    i2s_event_callbacks_t sound{};
    sound.on_sent = [](i2s_chan_handle_t, i2s_event_data_t*, void* ctx) {
        Audio& a = *static_cast<Audio*>(ctx);
        const auto n = static_cast<uint32_t>(a.speaker_counter_.notification(esp_timer_get_time()));
        a.skipped_ += n - 1;
        a.out_count_ += n;
        a.late_ = a.speaker_counter_.late();
        BaseType_t pass = pdFALSE;
        if (const TaskHandle_t t = a.waiter_; t != nullptr) vTaskNotifyGiveFromISR(t, &pass);
        return pass == pdTRUE;
    };
    sound.on_send_q_ovf = [](i2s_chan_handle_t, i2s_event_data_t*, void* ctx) {
        static_cast<Audio*>(ctx)->skipped_.fetch_add(1, std::memory_order_relaxed);
        return false;
    };
    if (e == ESP_OK) e = i2s_channel_register_event_callback(mics_, &listen_loop, this);
    if (e == ESP_OK) e = i2s_channel_register_event_callback(speakers_, &sound, this);
    speaker_counter_.start_at(esp_timer_get_time());
    if (e == ESP_OK) e = i2s_channel_enable(speakers_);
    powered_ = e == ESP_OK;
    if (e != ESP_OK) {
        ESP_LOGE(TAG, "audio not started: %s", esp_err_to_name(e));
        close();
    }
    return e;
}

void Audio::mics(bool on) {
    if (mics_ == nullptr || on == mics_on_) return;
    if (!on) {
        mics_on_ = false;
        i2s_channel_disable(mics_);
        stop_clock();
        return;
    }
    const i2s_pdm_rx_gpio_config_t g = mic_pins();
    if (i2s_channel_reconfig_pdm_rx_gpio(mics_, &g) != ESP_OK) return stop_clock();
    wires_to_ground();
    warmup_ = kWarmup;
    // No other task must slip in between the notification and the start.
    const UBaseType_t mine = uxTaskPriorityGet(nullptr);
    vTaskPrioritySet(nullptr, configMAX_PRIORITIES - 1);
    ulTaskNotifyTake(pdTRUE, 0);
    waiter_ = xTaskGetCurrentTaskHandle();
    bool punctual = false;
    for (int i = 0; i < 20 && !punctual; ++i) punctual = ulTaskNotifyTake(pdTRUE, pdMS_TO_TICKS(50)) != 0 && late_ < kMaxLate;
    read_count_ = out_count_ - lost_; // so the first block takes the number of the one the speakers are starting now
    mic_counter_.start_at(esp_timer_get_time());
    const esp_err_t e = i2s_channel_enable(mics_);
    waiter_ = nullptr;
    vTaskPrioritySet(nullptr, mine);
    mics_on_ = e == ESP_OK;
    if (!punctual) ESP_LOGW(TAG, "microphones started out of step with the speakers: the echo may remain");
    if (e != ESP_OK) {
        stop_clock();
        ESP_LOGE(TAG, "microphones not switched on: %s", esp_err_to_name(e));
    }
}

void Audio::close() {
    mics(false);
    for (i2s_chan_handle_t* c : {&speakers_, &mics_}) {
        if (*c == nullptr) continue;
        i2s_channel_disable(*c); // if it had not started it answers with an error, which does not matter here
        i2s_del_channel(*c);
        *c = nullptr;
    }
    powered_ = false;
    wires_to_ground();
}

bool Audio::read(int32_t* samples) {
    if (!mics_on_) {
        vTaskDelay(1);
        return false;
    }
    static std::array<int16_t, kMics * kMicBlock> x; // only the microphone task gets here
    const size_t samples_read = kMics * ratio() * kBlock, byte = samples_read * sizeof(int16_t);
    size_t n = 0;
    if (i2s_channel_read(mics_, x.data(), byte, &n, kWaitMs) != ESP_OK || n != byte) return false;
    heard_ = read_count_++ + lost_;
    if (warmup_ > 0) {
        --warmup_;
        return false;
    }
    for (size_t i = 0; i < samples_read; i += kMics)
        for (size_t c = 0; c < kMics; ++c) samples[i + c] = int32_t(x[i + kSlot[c]]) * 65536;
    return true;
}

// The speakers are not switched off: their clock must stay in step with the microphones' one. Without data they play silence.
void Audio::power_on() {}
void Audio::power_off() {}

bool Audio::write(const int16_t* stereo) {
    static std::array<int32_t, 2 * kOutputBlock> wide; // only the speaker task gets here
    for (size_t i = 0; i < wide.size(); ++i) wide[i] = int32_t(stereo[i]) * 65536;
    size_t written = 0;
    if (!powered_ || i2s_channel_write(speakers_, wide.data(), sizeof wide, &written, 100) != ESP_OK || written != sizeof wide) return false;
    // The block goes into the slot just played and gets its turn again after a full round of the queue.
    play_block_ = written_++ + skipped_ + kSpeakerQueue;
    return true;
}

} // namespace voice
