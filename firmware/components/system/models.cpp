// Voice models in a partition of their own ("model", only on the boards that have it): updated without changing the firmware.
// There is only one copy: if the file is wrong voice does not start, but page and updates stay and it can be loaded again.
#include <atomic>
#include <cctype>
#include <cstring>

#include "esp_log.h"
#include "esp_partition.h"
#include "system.h"

namespace {
constexpr size_t SECTOR = 4096;
std::atomic<bool> s_busy{false};
const esp_partition_t* s_where;
size_t s_written, s_total;

// Start of an ESP-SR file: how many models (32-bit integer), then the name of the first in 32 characters.
bool looks_right(const uint8_t* t, size_t n) {
    uint32_t count;
    if (n < 40) return false;
    memcpy(&count, t, 4);
    if (count < 1 || count > 32 || !t[4]) return false;
    for (size_t i = 4; i < 36 && t[i]; i++)
        if (!isalnum(t[i]) && t[i] != '_' && t[i] != '-') return false;
    return true;
}
} // namespace

bool models_updatable() {
    return esp_partition_find_first(ESP_PARTITION_TYPE_DATA, ESP_PARTITION_SUBTYPE_DATA_SPIFFS, "model") != nullptr;
}

esp_err_t models_begin(size_t size, const char** message) {
    s_where = esp_partition_find_first(ESP_PARTITION_TYPE_DATA, ESP_PARTITION_SUBTYPE_DATA_SPIFFS, "model");
    *message = nullptr;
    if (!s_where) *message = "This board has no models to update.";
    else if (size < 40 || size > s_where->size) *message = "The models file has the wrong size.";
    if (*message) return ESP_ERR_INVALID_ARG;
    if (s_busy.exchange(true) || state_current() == State::Updating) {
        *message = "An update is already in progress.";
        return ESP_ERR_INVALID_STATE;
    }
    s_written = 0;
    s_total = size;
    return ESP_OK;
}

esp_err_t models_write(const uint8_t* data, size_t n, const char** message) {
    if (s_written == 0) {
        if (!looks_right(data, n)) {
            *message = "This file does not contain voice models.";
            return ESP_ERR_INVALID_ARG;
        }
        state_set(State::Updating);
        voice_updating(true); // stops reading from the partition
    }
    esp_err_t e = ESP_OK;
    // Erases only when it gets there: the network is not held up.
    for (size_t s = (s_written + SECTOR - 1) / SECTOR * SECTOR; e == ESP_OK && s < s_written + n; s += SECTOR)
        e = esp_partition_erase_range(s_where, s, SECTOR);
    if (e == ESP_OK) e = esp_partition_write(s_where, s_written, data, n);
    if (e != ESP_OK) *message = "Writing failed.";
    s_written += n;
    return e;
}

esp_err_t models_finish(const char** message) {
    if (s_written != s_total) {
        *message = "The file is incomplete.";
        return ESP_ERR_INVALID_SIZE;
    }
    ESP_LOGI("models", "%u bytes written, restarting", static_cast<unsigned>(s_total));
    restart_in(1500, "update");
    return ESP_OK;
}

void models_cancel() {
    if (s_written) restart_in(1500, "requested"); // voice starts from scratch with what is there
    s_busy = false;
}
