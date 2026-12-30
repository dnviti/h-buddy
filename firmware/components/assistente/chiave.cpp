#include <cstring>

#include "interno.h"
#include "nvs.h"

static constexpr const char* SPAZIO = "alto"; // lo stesso della configurazione: il ripristino cancella anche questa
static constexpr const char* NOME = "ass_chiave";

bool chiave_leggi(char uscita[48]) {
    nvs_handle_t h;
    if (nvs_open(SPAZIO, NVS_READONLY, &h) != ESP_OK) return false;
    size_t n = 48;
    const bool ok = nvs_get_str(h, NOME, uscita, &n) == ESP_OK && n > 1;
    nvs_close(h);
    return ok;
}

esp_err_t chiave_scrivi(const char* chiave) {
    nvs_handle_t h;
    esp_err_t e = nvs_open(SPAZIO, NVS_READWRITE, &h);
    if (e != ESP_OK) return e;
    e = nvs_set_str(h, NOME, chiave);
    if (e == ESP_OK) e = nvs_commit(h);
    nvs_close(h);
    return e;
}

void chiave_cancella() {
    nvs_handle_t h;
    if (nvs_open(SPAZIO, NVS_READWRITE, &h) != ESP_OK) return;
    nvs_erase_key(h, NOME);
    nvs_commit(h);
    nvs_close(h);
}
