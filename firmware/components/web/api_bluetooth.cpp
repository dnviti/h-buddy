#include "bluetooth.h"

#include "interno.h"

esp_err_t api_bluetooth_cerca(httpd_req_t* r) {
    JsonDocument d;
    bluetooth_cerca(d.to<JsonObject>());
    return rispondi_json(r, d);
}

esp_err_t api_bluetooth_abbina(httpd_req_t* r) {
    JsonDocument d;
    if (!leggi_corpo(r, d)) return ESP_OK;
    if (!bluetooth_abbina(d["id"] | "")) return rispondi_errore(r, "409 Conflict", "bluetooth", "Cassa non disponibile: cerca di nuovo.");
    d.clear();
    d.to<JsonObject>();
    return rispondi_json(r, d, "202 Accepted");
}

esp_err_t api_bluetooth_dimentica(httpd_req_t* r) {
    bluetooth_dimentica();
    JsonDocument d;
    d.to<JsonObject>();
    return rispondi_json(r, d);
}
