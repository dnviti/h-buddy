#include "bluetooth.h"

#include "internal.h"

esp_err_t api_bluetooth_scan(httpd_req_t* r) {
    JsonDocument d;
    bluetooth_scan(d.to<JsonObject>());
    return respond_json(r, d);
}

esp_err_t api_bluetooth_pair(httpd_req_t* r) {
    JsonDocument d;
    if (!read_body(r, d)) return ESP_OK;
    if (!bluetooth_pair(d["id"] | "")) return respond_error(r, "409 Conflict", "bluetooth", "Speaker not available: scan again.");
    d.clear();
    d.to<JsonObject>();
    return respond_json(r, d, "202 Accepted");
}

esp_err_t api_bluetooth_forget(httpd_req_t* r) {
    bluetooth_forget();
    JsonDocument d;
    d.to<JsonObject>();
    return respond_json(r, d);
}
