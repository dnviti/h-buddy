#include "esp_afe.h"

#include <algorithm>

#include "axes.h"
#include "common.h"
#include "esp_log.h"
#include "esp_afe_sr_models.h"

namespace voice {
namespace {

constexpr const char* TAG = "voice_afe";
constexpr int kInternalPriority = 10;

srmodel_list_t* sr_models() {
    static srmodel_list_t* list = esp_srmodel_init("model"); // the partition stays mapped: it is opened only once
    return list;
}

} // namespace

// With 3 the back one is left out. With 2, left and front remain: 49.5 mm, within the 40-65 recommended by Espressif;
// left and right would be at 70.
bool Afe::in_use(size_t mic, uint8_t count) {
    if (count >= 4) return true;
    return count == 3 ? mic != 3 : mic == 0 || mic == 2;
}

esp_err_t Afe::open(Processing which, uint8_t mics) {
    close();
    // With 4 microphones AECNET1 alone takes 95% of a core, MIMO 72% (Espressif measurements, S31): the figures are in README.md.
    which_ = which == Processing::Automatic ? Processing::SeparateVoices : which;
    srmodel_list_t* models = sr_models();
    if (models == nullptr) {
        ESP_LOGE(TAG, "model partition missing or empty");
        return ESP_ERR_NOT_FOUND;
    }
    std::array<plane_coord_t, kFitted> slots;
    std::array<char, kInputs + 1> format{};
    for (size_t i = 0; i < kFitted; ++i) {
        const auto p = axes::espsr(i);
        slots[i] = {p.x, p.y, p.z};
        format[i] = in_use(i, mics) ? 'M' : 'X';
    }
    format[kFitted] = 'R';
    const afe_input_layout_t layout{format.data(), slots.data()};
    const bool separate = which_ == Processing::SeparateVoices;
    afe_config_t* c = afe_config_init_with_layout(&layout, models, separate ? AFE_TYPE_MIMO : AFE_TYPE_FAR_FIELD, AFE_MODE_HIGH_PERF);
    if (c == nullptr) return ESP_ERR_INVALID_STATE;
    c->aec_init = true;
    c->se_init = true;
    c->wakenet_init = false; // the wake word is searched by microWakeWord, on every voice
    c->ns_init = false;      // AECNET1 already removes the noise; for MIMO this is the configuration measured by Espressif
    c->agc_init = false;     // the gain is applied by Gain, the same for all boards
    c->vad_init = separate;  // only MIMO requires it
    if (separate) {
        c->mixer = AFE_MIXER_MODE_VAD;
    } else {
        c->aec_mode = AEC_MODE_AECNET1;
    }
    c->memory_alloc_mode = AFE_MEMORY_ALLOC_MORE_PSRAM;
    c->afe_perferred_core = CORE_AUDIO;
    c->afe_perferred_priority = kInternalPriority;
    c = afe_config_check(c);
    iface_ = esp_afe_handle_from_config(c);
    data_ = iface_ != nullptr ? iface_->create_from_config(c) : nullptr;
    const bool neural = c->aec_mode == AEC_MODE_AECNET1;
    afe_config_free(c);
    if (data_ == nullptr) return ESP_ERR_NO_MEM;
    if (!separate && !neural) ESP_LOGW(TAG, "AECNET1 not available: more echo will remain");
    if (iface_->get_feed_channel_num(data_) != int(kInputs)) {
        close();
        return ESP_ERR_INVALID_SIZE;
    }
    per_step_ = size_t(iface_->get_feed_chunksize(data_));
    iface_->print_pipeline(data_);
    return ESP_OK;
}

void Afe::close() {
    if (data_ != nullptr) iface_->destroy(data_);
    data_ = nullptr;
    iface_ = nullptr;
}

bool Afe::fetch(Output& r, uint32_t wait_ms) {
    const afe_fetch_result_t* f = iface_->fetch_with_delay(data_, pdMS_TO_TICKS(wait_ms));
    if (f == nullptr || f->ret_value == ESP_FAIL || f->data_size <= 0) return false;
    r.n = size_t(f->data_size) / sizeof(int16_t);
    r.degrees = -1;
    r.spare = f->ringbuff_free_pct;
    r.channels = 0;
    if (f->channels != nullptr) {
        float confidence = 0;
        for (int i = 0; i < f->channel_num && r.channels < kChannels; ++i) {
            const afe_channel_t& c = f->channels[i];
            r.paths[r.channels++] = c.channel_data;
            if (c.vad_state == VAD_SPEECH && c.doa_degrees >= 0 && c.doa_conf > confidence) {
                confidence = c.doa_conf;
                r.degrees = c.doa_degrees;
            }
        }
    }
    if (r.channels == 0) r.paths[r.channels++] = f->data;
    r.paths[r.channels] = f->data;
    return true;
}

} // namespace voice
