#include "esp_afe.h"

#include <algorithm>

#include "assi.h"
#include "comune.h"
#include "esp_log.h"
#include "esp_afe_sr_models.h"

namespace voce {
namespace {

constexpr const char* TAG = "voce_afe";
constexpr int kPrioritaInterna = 10;

srmodel_list_t* modelli_sr() {
    static srmodel_list_t* lista = esp_srmodel_init("model"); // la partizione resta mappata: si apre una volta sola
    return lista;
}

} // namespace

// Con 3 si toglie quello dietro. Con 2 restano sinistra e davanti: 49,5 mm, dentro i 40-65 consigliati da Espressif;
// sinistra e destra sarebbero a 70.
bool Afe::usato(size_t microfono, uint8_t quanti) {
    if (quanti >= 4) return true;
    return quanti == 3 ? microfono != 3 : microfono == 0 || microfono == 2;
}

esp_err_t Afe::apri(Elaborazione quale, uint8_t microfoni) {
    chiudi();
    // Con 4 microfoni AECNET1 occupa da sola il 95% di un core, MIMO il 72% (misure Espressif, S31): i conti sono in LEGGIMI.md.
    quale_ = quale == Elaborazione::Automatica ? Elaborazione::VociSeparate : quale;
    srmodel_list_t* modelli = modelli_sr();
    if (modelli == nullptr) {
        ESP_LOGE(TAG, "partizione dei modelli assente o vuota");
        return ESP_ERR_NOT_FOUND;
    }
    std::array<plane_coord_t, kMontati> posti;
    std::array<char, kIngressi + 1> formato{};
    for (size_t i = 0; i < kMontati; ++i) {
        const auto p = assi::espsr(i);
        posti[i] = {p.x, p.y, p.z};
        formato[i] = usato(i, microfoni) ? 'M' : 'X';
    }
    formato[kMontati] = 'R';
    const afe_input_layout_t disposizione{formato.data(), posti.data()};
    const bool separate = quale_ == Elaborazione::VociSeparate;
    afe_config_t* c = afe_config_init_with_layout(&disposizione, modelli, separate ? AFE_TYPE_MIMO : AFE_TYPE_FAR_FIELD, AFE_MODE_HIGH_PERF);
    if (c == nullptr) return ESP_ERR_INVALID_STATE;
    c->aec_init = true;
    c->se_init = true;
    c->wakenet_init = false; // la parola la cerca microWakeWord, su ogni voce
    c->ns_init = false;      // AECNET1 toglie già il rumore; per MIMO è la configurazione misurata da Espressif
    c->agc_init = false;     // il guadagno lo mette Guadagno, uguale per tutte le schede
    c->vad_init = separate;  // solo MIMO lo pretende
    if (separate) {
        c->mixer = AFE_MIXER_MODE_VAD;
    } else {
        c->aec_mode = AEC_MODE_AECNET1;
    }
    c->memory_alloc_mode = AFE_MEMORY_ALLOC_MORE_PSRAM;
    c->afe_perferred_core = CORE_AUDIO;
    c->afe_perferred_priority = kPrioritaInterna;
    c = afe_config_check(c);
    iface_ = esp_afe_handle_from_config(c);
    dati_ = iface_ != nullptr ? iface_->create_from_config(c) : nullptr;
    const bool rete = c->aec_mode == AEC_MODE_AECNET1;
    afe_config_free(c);
    if (dati_ == nullptr) return ESP_ERR_NO_MEM;
    if (!separate && !rete) ESP_LOGW(TAG, "AECNET1 non disponibile: resterà più eco");
    if (iface_->get_feed_channel_num(dati_) != int(kIngressi)) {
        chiudi();
        return ESP_ERR_INVALID_SIZE;
    }
    per_volta_ = size_t(iface_->get_feed_chunksize(dati_));
    iface_->print_pipeline(dati_);
    return ESP_OK;
}

void Afe::chiudi() {
    if (dati_ != nullptr) iface_->destroy(dati_);
    dati_ = nullptr;
    iface_ = nullptr;
}

bool Afe::prendi(Risultato& r, uint32_t attesa_ms) {
    const afe_fetch_result_t* f = iface_->fetch_with_delay(dati_, pdMS_TO_TICKS(attesa_ms));
    if (f == nullptr || f->ret_value == ESP_FAIL || f->data_size <= 0) return false;
    r.n = size_t(f->data_size) / sizeof(int16_t);
    r.gradi = -1;
    r.riserva = f->ringbuff_free_pct;
    r.canali = 0;
    if (f->channels != nullptr) {
        float fiducia = 0;
        for (int i = 0; i < f->channel_num && r.canali < kCanali; ++i) {
            const afe_channel_t& c = f->channels[i];
            r.vie[r.canali++] = c.channel_data;
            if (c.vad_state == VAD_SPEECH && c.doa_degrees >= 0 && c.doa_conf > fiducia) {
                fiducia = c.doa_conf;
                r.gradi = c.doa_degrees;
            }
        }
    }
    if (r.canali == 0) r.vie[r.canali++] = f->data;
    r.vie[r.canali] = f->data;
    return true;
}

} // namespace voce
