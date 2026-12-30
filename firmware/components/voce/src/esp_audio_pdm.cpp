// ESP32-S31: quattro microfoni PDM sul primo controllore, che li converte da solo in PCM, e casse I2S sul secondo.
// I due clock nascono dallo stesso APLL con rapporto esatto: eco e riferimento non scivolano mai l'uno rispetto all'altro.
// I microfoni si accendono e si spengono mentre le casse suonano: partono all'inizio di un blocco delle casse e ne prendono il numero.
// L'avviso di inizio arriva quando il blocco è ancora nella coda del controllore, quindi l'eco arriva dopo il suo riferimento.
// Lo scarto fra i due resta fisso finché i microfoni sono accesi.
// MAI PROVATO SULLA SCHEDA. Da controllare per primi: lo scarto (riga «eco: ritardo» del modo prova) e l'ordine dei microfoni.
#include <algorithm>
#include <cmath>

#include "scheda.h"
#include "driver/gpio.h"
#include "driver/i2s_pdm.h"
#include "esp_audio.h"
#include "esp_check.h"
#include "esp_log.h"
#include "esp_rom_gpio.h"
#include "esp_timer.h"
#include "soc/gpio_sig_map.h"

namespace voce {
namespace {

constexpr const char* TAG = "voce_i2s";
constexpr uint32_t kAttesaMs = 30;
constexpr uint32_t kCodaCasse = 4;     // blocchi: fra scrivere e sentire passano 40 ms
constexpr uint32_t kCodaMicrofoni = 6;
constexpr uint32_t kTardiMassimo = 100; // microsecondi

// Dove sta ogni microfono nei dati: per ogni linea arriva prima quello con SELECT a 3,3 V, poi quello a massa.
// M1 e M3 hanno SELECT a massa, M2 e M4 a 3,3 V. L'ordine è documentato per l'ESP32-S3, per l'S31 no: va verificato
// battendo piano su un microfono alla volta e guardando quale livello sale nella pagina.
constexpr size_t kPosto[kMicrofoni] = {1, 0, 3, 2};

// Tutto il firmware ragiona con microfoni da -26 dBFS. La differenza si recupera subito, dentro la conversione a 16 bit.
uint32_t amplificazione_microfoni() {
    return static_cast<uint32_t>(std::clamp(std::round(std::pow(10.0f, (-26.0f - geometria::MICROFONO_DBFS) / 20.0f)), 1.0f, 15.0f));
}

gpio_num_t piedino(int n) { return static_cast<gpio_num_t>(n); }

i2s_pdm_rx_gpio_config_t piedini_microfoni() {
    i2s_pdm_rx_gpio_config_t g{};
    g.clk = piedino(piedini::PDM_CLK);
    for (gpio_num_t& d : g.dins) d = I2S_GPIO_UNUSED;
    g.dins[0] = piedino(piedini::MIC_SD_A);
    g.dins[1] = piedino(piedini::MIC_SD_B);
    return g;
}

// La resistenza interna è l'unica cosa che tiene fermi i fili quando un cavo è staccato o i microfoni, senza clock, li lasciano liberi.
void fili_a_massa() {
    for (const int filo : {piedini::MIC_SD_A, piedini::MIC_SD_B}) gpio_set_pull_mode(piedino(filo), GPIO_PULLDOWN_ONLY);
}

// Dall'accensione, prima di app_main: vale anche se la voce non parte mai (modo di recupero).
[[maybe_unused]] const bool s_fili_a_massa = (fili_a_massa(), true);

// Il piedino lascia il controllore audio e resta basso: da spenti nessun clock può arrivare ai microfoni.
void ferma_clock() {
    const gpio_num_t clk = piedino(piedini::PDM_CLK);
    gpio_set_level(clk, 0);
    gpio_set_direction(clk, GPIO_MODE_OUTPUT);
    esp_rom_gpio_connect_out_signal(clk, SIG_GPIO_OUT_IDX, false, false);
    fili_a_massa();
}

} // namespace

esp_err_t Audio::apri() {
    if (aperto()) return ESP_OK;
    persi_ = saltati_ = usciti_ = 0;
    ridotto_ = ridotto_voluto_;
    letti_ = ascoltato_ = scritti_ = suonera_ = 0;

    i2s_chan_config_t c = I2S_CHANNEL_DEFAULT_CONFIG(I2S_NUM_0, I2S_ROLE_MASTER);
    c.dma_desc_num = kCodaMicrofoni;
    c.dma_frame_num = rapporto() * kBlocco * kMicrofoni / 2; // il driver conta sempre due posti per volta
    ESP_RETURN_ON_ERROR(i2s_new_channel(&c, nullptr, &microfoni_), TAG, "canale dei microfoni");
    i2s_pdm_rx_config_t m{};
    m.clk_cfg = I2S_PDM_RX_CLK_DEFAULT_CONFIG(48000); // 64 volte: 3,072 MHz, la frequenza a cui si misura l'SNR
    if (ridotto_) {
        // 16 kHz per 128 volte: 2,048 MHz. Dodici volte tanto fa sempre 24,576 MHz: l'APLL resta quello delle casse.
        m.clk_cfg.sample_rate_hz = 16000;
        m.clk_cfg.dn_sample_mode = I2S_PDM_DSR_16S;
        m.clk_cfg.bclk_div = 12;
    }
    m.clk_cfg.clk_src = I2S_CLK_SRC_APLL;
    m.slot_cfg = I2S_PDM_RX_SLOT_PCM_FMT_DEFAULT_CONFIG(I2S_DATA_BIT_WIDTH_16BIT, I2S_SLOT_MODE_STEREO);
    m.slot_cfg.amplify_num = amplificazione_microfoni();
    m.slot_cfg.slot_mask = static_cast<i2s_pdm_slot_mask_t>(I2S_PDM_RX_LINE0_SLOT_RIGHT | I2S_PDM_RX_LINE0_SLOT_LEFT |
                                                            I2S_PDM_RX_LINE1_SLOT_RIGHT | I2S_PDM_RX_LINE1_SLOT_LEFT);
    m.gpio_cfg = piedini_microfoni();
    esp_err_t e = i2s_channel_init_pdm_rx_mode(microfoni_, &m);
    if (e == ESP_OK) ferma_clock();

    c = I2S_CHANNEL_DEFAULT_CONFIG(I2S_NUM_1, I2S_ROLE_MASTER);
    c.dma_desc_num = kCodaCasse;
    c.dma_frame_num = kBloccoUscita;
    c.auto_clear_after_cb = true; // se manca un blocco esce silenzio, non l'ultimo suono ripetuto
    if (e == ESP_OK) e = i2s_new_channel(&c, &casse_, nullptr);
    i2s_std_config_t s{};
    s.clk_cfg = I2S_STD_CLK_DEFAULT_CONFIG(48000);
    s.clk_cfg.clk_src = I2S_CLK_SRC_APLL;
    s.clk_cfg.mclk_multiple = I2S_MCLK_MULTIPLE_512; // 24,576 MHz come i microfoni: tutti e due chiedono lo stesso APLL
    s.slot_cfg = I2S_STD_PHILIPS_SLOT_DEFAULT_CONFIG(I2S_DATA_BIT_WIDTH_32BIT, I2S_SLOT_MODE_STEREO);
    s.gpio_cfg.mclk = I2S_GPIO_UNUSED;
    s.gpio_cfg.bclk = piedino(piedini::AUDIO_BCLK);
    s.gpio_cfg.ws = piedino(piedini::AUDIO_WS);
    s.gpio_cfg.dout = piedino(piedini::AMP_DIN);
    s.gpio_cfg.din = I2S_GPIO_UNUSED;
    if (e == ESP_OK) e = i2s_channel_init_std_mode(casse_, &s);

    i2s_event_callbacks_t ascolto{};
    ascolto.on_recv = [](i2s_chan_handle_t, i2s_event_data_t*, void* noi) {
        Audio& a = *static_cast<Audio*>(noi);
        a.persi_ += static_cast<uint32_t>(a.conta_microfoni_.avviso(esp_timer_get_time()) - 1);
        return false;
    };
    ascolto.on_recv_q_ovf = [](i2s_chan_handle_t, i2s_event_data_t*, void* noi) {
        static_cast<Audio*>(noi)->persi_.fetch_add(1, std::memory_order_relaxed);
        return false;
    };
    i2s_event_callbacks_t suono{};
    suono.on_sent = [](i2s_chan_handle_t, i2s_event_data_t*, void* noi) {
        Audio& a = *static_cast<Audio*>(noi);
        const auto n = static_cast<uint32_t>(a.conta_casse_.avviso(esp_timer_get_time()));
        a.saltati_ += n - 1;
        a.usciti_ += n;
        a.tardi_ = a.conta_casse_.tardi();
        BaseType_t passa = pdFALSE;
        if (const TaskHandle_t t = a.attende_; t != nullptr) vTaskNotifyGiveFromISR(t, &passa);
        return passa == pdTRUE;
    };
    suono.on_send_q_ovf = [](i2s_chan_handle_t, i2s_event_data_t*, void* noi) {
        static_cast<Audio*>(noi)->saltati_.fetch_add(1, std::memory_order_relaxed);
        return false;
    };
    if (e == ESP_OK) e = i2s_channel_register_event_callback(microfoni_, &ascolto, this);
    if (e == ESP_OK) e = i2s_channel_register_event_callback(casse_, &suono, this);
    conta_casse_.parti(esp_timer_get_time());
    if (e == ESP_OK) e = i2s_channel_enable(casse_);
    accese_ = e == ESP_OK;
    if (e != ESP_OK) {
        ESP_LOGE(TAG, "audio non avviato: %s", esp_err_to_name(e));
        chiudi();
    }
    return e;
}

void Audio::microfoni(bool accesi) {
    if (microfoni_ == nullptr || accesi == microfoni_accesi_) return;
    if (!accesi) {
        microfoni_accesi_ = false;
        i2s_channel_disable(microfoni_);
        ferma_clock();
        return;
    }
    const i2s_pdm_rx_gpio_config_t g = piedini_microfoni();
    if (i2s_channel_reconfig_pdm_rx_gpio(microfoni_, &g) != ESP_OK) return ferma_clock();
    fili_a_massa();
    da_scaldare_ = kRiscaldamento;
    // Dall'avviso alla partenza non deve infilarsi nessun altro compito.
    const UBaseType_t mia = uxTaskPriorityGet(nullptr);
    vTaskPrioritySet(nullptr, configMAX_PRIORITIES - 1);
    ulTaskNotifyTake(pdTRUE, 0);
    attende_ = xTaskGetCurrentTaskHandle();
    bool puntuale = false;
    for (int i = 0; i < 20 && !puntuale; ++i) puntuale = ulTaskNotifyTake(pdTRUE, pdMS_TO_TICKS(50)) != 0 && tardi_ < kTardiMassimo;
    letti_ = usciti_ - persi_; // così il primo blocco prende il numero di quello che le casse iniziano adesso
    conta_microfoni_.parti(esp_timer_get_time());
    const esp_err_t e = i2s_channel_enable(microfoni_);
    attende_ = nullptr;
    vTaskPrioritySet(nullptr, mia);
    microfoni_accesi_ = e == ESP_OK;
    if (!puntuale) ESP_LOGW(TAG, "microfoni partiti senza il passo delle casse: l'eco può restare");
    if (e != ESP_OK) {
        ferma_clock();
        ESP_LOGE(TAG, "microfoni non accesi: %s", esp_err_to_name(e));
    }
}

void Audio::chiudi() {
    microfoni(false);
    for (i2s_chan_handle_t* c : {&casse_, &microfoni_}) {
        if (*c == nullptr) continue;
        i2s_channel_disable(*c); // se non era partito risponde con un errore, che qui non conta
        i2s_del_channel(*c);
        *c = nullptr;
    }
    accese_ = false;
    fili_a_massa();
}

bool Audio::leggi(int32_t* campioni) {
    if (!microfoni_accesi_) {
        vTaskDelay(1);
        return false;
    }
    static std::array<int16_t, kMicrofoni * kBloccoMicrofoni> x; // solo il compito dei microfoni arriva qui
    const size_t campioni_letti = kMicrofoni * rapporto() * kBlocco, byte = campioni_letti * sizeof(int16_t);
    size_t n = 0;
    if (i2s_channel_read(microfoni_, x.data(), byte, &n, kAttesaMs) != ESP_OK || n != byte) return false;
    ascoltato_ = letti_++ + persi_;
    if (da_scaldare_ > 0) {
        --da_scaldare_;
        return false;
    }
    for (size_t i = 0; i < campioni_letti; i += kMicrofoni)
        for (size_t c = 0; c < kMicrofoni; ++c) campioni[i + c] = int32_t(x[i + kPosto[c]]) * 65536;
    return true;
}

// Le casse non si spengono: il loro clock deve restare in passo con quello dei microfoni. Senza dati suonano silenzio.
void Audio::accendi() {}
void Audio::spegni() {}

bool Audio::scrivi(const int16_t* stereo) {
    static std::array<int32_t, 2 * kBloccoUscita> largo; // solo il compito delle casse arriva qui
    for (size_t i = 0; i < largo.size(); ++i) largo[i] = int32_t(stereo[i]) * 65536;
    size_t scritti = 0;
    if (!accese_ || i2s_channel_write(casse_, largo.data(), sizeof largo, &scritti, 100) != ESP_OK || scritti != sizeof largo) return false;
    // Il blocco entra nel posto appena suonato e tocca di nuovo a lui dopo un giro intero della coda.
    suonera_ = scritti_++ + saltati_ + kCodaCasse;
    return true;
}

} // namespace voce
