#include <cstring>

#include "internal.h"
#include "nvs.h"

static constexpr const char* NAMESPACE = "hb"; // the same as the configuration: the factory reset erases this too
static constexpr const char* NAME = "assistant_key";

bool key_load(char output[48]) {
    nvs_handle_t h;
    if (nvs_open(NAMESPACE, NVS_READONLY, &h) != ESP_OK) return false;
    size_t n = 48;
    const bool ok = nvs_get_str(h, NAME, output, &n) == ESP_OK && n > 1;
    nvs_close(h);
    return ok;
}

esp_err_t key_save(const char* key) {
    nvs_handle_t h;
    esp_err_t e = nvs_open(NAMESPACE, NVS_READWRITE, &h);
    if (e != ESP_OK) return e;
    e = nvs_set_str(h, NAME, key);
    if (e == ESP_OK) e = nvs_commit(h);
    nvs_close(h);
    return e;
}

void key_erase() {
    nvs_handle_t h;
    if (nvs_open(NAMESPACE, NVS_READWRITE, &h) != ESP_OK) return;
    nvs_erase_key(h, NAME);
    nvs_commit(h);
    nvs_close(h);
}
