// A/B update: write to the free partition, check, restart. The confirmation is in health.cpp.
#include <atomic>
#include <cstring>

#include "esp_app_desc.h"
#include "esp_app_format.h"
#include "esp_log.h"
#include "esp_ota_ops.h"
#include "health.h"
#include "system.h"

static const char* TAG = "ota";

namespace {
constexpr size_t HEAD = sizeof(esp_image_header_t) + sizeof(esp_image_segment_header_t) + sizeof(esp_app_desc_t);
std::atomic<bool> s_busy{false};
esp_ota_handle_t s_write;
const esp_partition_t* s_where;
uint8_t s_head[HEAD]; // only used to check the start of the file
size_t s_head_n, s_written, s_total;
State s_previous_state;

// The project name says which board the file is for: "h-buddy-<board>".
bool is_right_project(const char* name) {
    return !strncmp(name, esp_app_get_description()->project_name, sizeof esp_app_desc_t::project_name);
}

const char* check_head() {
    const auto* image = reinterpret_cast<const esp_image_header_t*>(s_head);
    esp_app_desc_t d;
    memcpy(&d, s_head + HEAD - sizeof d, sizeof d);
    if (image->magic != ESP_IMAGE_HEADER_MAGIC || d.magic_word != ESP_APP_DESC_MAGIC_WORD) return "This file is not a firmware.";
    if (image->chip_id != CONFIG_IDF_FIRMWARE_CHIP_ID) return "Firmware for another type of board.";
    d.project_name[sizeof d.project_name - 1] = 0;
    if (!is_right_project(d.project_name)) return "Firmware of another device.";
    d.version[sizeof d.version - 1] = 0;
    ESP_LOGI(TAG, "receiving version %s (%u bytes) in %s", d.version, static_cast<unsigned>(s_total), s_where->label);
    return nullptr;
}
} // namespace

esp_err_t ota_begin(size_t size, const char** message) {
    if (s_busy.exchange(true)) {
        *message = "An update is already in progress.";
        return ESP_ERR_INVALID_STATE;
    }
    s_where = esp_ota_get_next_update_partition(nullptr);
    *message = nullptr;
    if (ota_on_trial()) *message = "The firmware just loaded is still on trial: try again shortly.";
    else if (!s_where || size > s_where->size) *message = "The file is too large.";
    else if (size <= HEAD) *message = "This file is not a firmware.";
    if (*message) {
        s_busy = false;
        return ESP_ERR_INVALID_ARG;
    }
    s_head_n = s_written = 0;
    s_total = size;
    s_write = 0;
    s_previous_state = state_current();
    return ESP_OK;
}

esp_err_t ota_write(const uint8_t* data, size_t n, const char** message) {
    if (s_head_n < HEAD) {
        const size_t k = n < HEAD - s_head_n ? n : HEAD - s_head_n;
        memcpy(s_head + s_head_n, data, k);
        s_head_n += k;
        data += k;
        n -= k;
        if (s_head_n < HEAD) return ESP_OK;
        if ((*message = check_head())) return ESP_ERR_INVALID_ARG;
        state_set(State::Updating);
        voice_updating(true);
        // Erases one sector at a time while writing: network and watchdog are not held up.
        esp_err_t e = esp_ota_begin(s_where, OTA_WITH_SEQUENTIAL_WRITES, &s_write);
        if (e == ESP_OK) e = esp_ota_write(s_write, s_head, HEAD);
        if (e != ESP_OK) {
            *message = "The board memory cannot be written.";
            return e;
        }
        s_written = HEAD;
    }
    if (!n) return ESP_OK;
    const esp_err_t e = esp_ota_write(s_write, data, n);
    if (e != ESP_OK) *message = "Writing failed.";
    s_written += n;
    return e;
}

esp_err_t ota_finish(const char** message) {
    esp_err_t e = s_written == s_total ? ESP_OK : ESP_ERR_INVALID_SIZE;
    if (e == ESP_OK) {
        e = esp_ota_end(s_write); // checks the checksum and SHA-256 of the whole image
        s_write = 0;
    }
    if (e == ESP_OK) {
        health_mark_ota(s_where->address);
        e = esp_ota_set_boot_partition(s_where);
    }
    if (e != ESP_OK) {
        *message = "The file is damaged or incomplete.";
        return e;
    }
    ESP_LOGI(TAG, "firmware written and checked, restarting");
    restart_in(1500, "update");
    return ESP_OK;
}

void ota_cancel() {
    if (s_write) esp_ota_abort(s_write);
    s_write = 0;
    if (state_current() == State::Updating) {
        voice_updating(false);
        state_set(s_previous_state == State::Setup ? State::Setup : State::Offline);
    }
    s_busy = false;
}
