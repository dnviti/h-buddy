// Banco di prova HW-394: microfoni sul primo controllore a 16 kHz, casse sul secondo a 48 kHz.
#include "comune.h"
#include "driver/gpio.h"
#include "esp_audio.h"
#include "esp_check.h"

namespace voce {
namespace {

constexpr const char* TAG = "voce_i2s";
constexpr uint32_t kAttesaMs = 30;

gpio_num_t piedino(int n) { return static_cast<gpio_num_t>(n); }

i2s_std_config_t base(uint32_t frequenza, i2s_data_bit_width_t bit, int bclk, int ws) {
    i2s_std_config_t s{};
    s.clk_cfg = I2S_STD_CLK_DEFAULT_CONFIG(frequenza);
    s.slot_cfg = I2S_STD_PHILIPS_SLOT_DEFAULT_CONFIG(bit, I2S_SLOT_MODE_STEREO);
    s.gpio_cfg.mclk = I2S_GPIO_UNUSED;
    s.gpio_cfg.bclk = piedino(bclk);
    s.gpio_cfg.ws = piedino(ws);
    s.gpio_cfg.dout = I2S_GPIO_UNUSED;
    s.gpio_cfg.din = I2S_GPIO_UNUSED;
    return s;
}

} // namespace

// INMP441: SCK fra 0,5 e 3,2 MHz e 64 periodi per campione. A 16 kHz con due posti da 32 bit sono 1,024 MHz.
// MAX98357A: a 48 kHz accetta 32 periodi. BCLK e LRC partono e si fermano insieme: la scheda tecnica vieta di
// togliere LRC lasciando BCLK.
esp_err_t Audio::apri() {
    if (aperto()) return ESP_OK;
    i2s_chan_config_t c = I2S_CHANNEL_DEFAULT_CONFIG(I2S_NUM_0, I2S_ROLE_MASTER);
    c.dma_desc_num = 6; // 60 ms di margine per il compito che legge
    c.dma_frame_num = kBloccoMicrofoni;
    ESP_RETURN_ON_ERROR(i2s_new_channel(&c, nullptr, &microfoni_), TAG, "canale dei microfoni");
    auto s = base(16000, I2S_DATA_BIT_WIDTH_32BIT, piedini::MIC_SCK, piedini::MIC_WS);
    s.gpio_cfg.din = piedino(piedini::MIC_SD);
    i2s_event_callbacks_t avvisi{};
    avvisi.on_recv_q_ovf = [](i2s_chan_handle_t, i2s_event_data_t*, void* noi) {
        static_cast<Audio*>(noi)->persi_.fetch_add(1, std::memory_order_relaxed);
        return false;
    };
    esp_err_t e = i2s_channel_init_std_mode(microfoni_, &s);
    // Filo staccato: con la resistenza interna si leggono zeri e non disturbi.
    if (e == ESP_OK) e = gpio_set_pull_mode(piedino(piedini::MIC_SD), GPIO_PULLDOWN_ONLY);
    if (e == ESP_OK) e = i2s_channel_register_event_callback(microfoni_, &avvisi, this);

    c = I2S_CHANNEL_DEFAULT_CONFIG(I2S_NUM_1, I2S_ROLE_MASTER);
    c.dma_desc_num = 4;
    c.dma_frame_num = kBloccoUscita;
    c.auto_clear_after_cb = true; // se manca un blocco esce silenzio, non l'ultimo suono ripetuto
    if (e == ESP_OK) e = i2s_new_channel(&c, &casse_, nullptr);
    s = base(48000, I2S_DATA_BIT_WIDTH_16BIT, piedini::AMP_BCLK, piedini::AMP_LRC);
    s.gpio_cfg.dout = piedino(piedini::AMP_DIN);
    if (e == ESP_OK) e = i2s_channel_init_std_mode(casse_, &s);
    if (e != ESP_OK) chiudi();
    return e;
}

void Audio::chiudi() {
    spegni();
    if (casse_ != nullptr) i2s_del_channel(casse_);
    microfoni(false);
    if (microfoni_ != nullptr) i2s_del_channel(microfoni_);
    casse_ = microfoni_ = nullptr;
}

void Audio::microfoni(bool accesi) {
    if (microfoni_ == nullptr || accesi == microfoni_accesi_) return;
    da_scaldare_ = kRiscaldamento;
    if (accesi) microfoni_accesi_ = i2s_channel_enable(microfoni_) == ESP_OK;
    else microfoni_accesi_ = i2s_channel_disable(microfoni_) != ESP_OK;
}

bool Audio::leggi(int32_t* campioni) {
    size_t letti = 0;
    constexpr size_t kByte = kMicrofoni * kBloccoMicrofoni * sizeof(int32_t);
    if (!microfoni_accesi_) {
        vTaskDelay(1);
        return false;
    }
    if (i2s_channel_read(microfoni_, campioni, kByte, &letti, kAttesaMs) != ESP_OK || letti != kByte) return false;
    if (da_scaldare_ == 0) return true;
    --da_scaldare_;
    return false;
}

void Audio::accendi() {
    if (casse_ != nullptr && !accese_) accese_ = i2s_channel_enable(casse_) == ESP_OK;
}

void Audio::spegni() {
    if (accese_) i2s_channel_disable(casse_);
    accese_ = false;
}

bool Audio::scrivi(const int16_t* stereo) {
    size_t scritti = 0;
    constexpr size_t kByte = 2 * kBloccoUscita * sizeof(int16_t);
    return accese_ && i2s_channel_write(casse_, stereo, kByte, &scritti, 100) == ESP_OK && scritti == kByte;
}

} // namespace voce
