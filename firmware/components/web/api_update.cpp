#include <algorithm>
#include <memory>

#include "esp_log.h"
#include "internal.h"
#include "system.h"

namespace {
struct Destination {
    esp_err_t (*begin)(size_t, const char**);
    esp_err_t (*write)(const uint8_t*, size_t, const char**);
    esp_err_t (*finish)(const char**);
    void (*cancel)();
};
constexpr Destination FIRMWARE{ota_begin, ota_write, ota_finish, ota_cancel};
constexpr Destination MODELS{models_begin, models_write, models_finish, models_cancel};

// The file arrives in a separate task: meanwhile the page keeps answering.
void receive(void* arg) {
    auto* r = static_cast<httpd_req_t*>(arg);
    const auto& target = *static_cast<const Destination*>(r->user_ctx);
    constexpr size_t CHUNK = 2048;
    std::unique_ptr<uint8_t[]> chunk(new (std::nothrow) uint8_t[CHUNK]);
    const char* message = "Not enough memory: try again.";
    esp_err_t e = chunk ? ESP_OK : ESP_ERR_NO_MEM;
    size_t remaining = r->content_len, filled = 0;
    int timeouts = 0;
    while (e == ESP_OK && remaining) {
        const int n = httpd_req_recv(r, reinterpret_cast<char*>(chunk.get()) + filled, std::min(remaining, CHUNK - filled));
        if (n == HTTPD_SOCK_ERR_TIMEOUT && ++timeouts < 4) continue;
        if (n <= 0) {
            message = "Upload interrupted.";
            e = ESP_FAIL;
            break;
        }
        timeouts = 0;
        remaining -= n;
        filled += n;
        if (remaining && filled < CHUNK) continue; // whole chunks: fewer writes, and the start of the file is checked all at once
        e = target.write(chunk.get(), filled, &message);
        filled = 0;
    }
    if (e == ESP_OK) e = target.finish(&message);
    if (e == ESP_OK) {
        JsonDocument d;
        d.to<JsonObject>();
        respond_json(r, d);
    } else {
        ESP_LOGW("web", "update refused: %s", message);
        target.cancel();
        httpd_resp_set_hdr(r, "Connection", "close");
        respond_error(r, "400 Bad Request", "update", message);
        if (remaining) httpd_sess_trigger_close(r->handle, httpd_req_to_sockfd(r));
    }
    chunk.reset();
    httpd_req_async_handler_complete(r);
    vTaskDelete(nullptr);
}

esp_err_t update(httpd_req_t* r, const Destination& target) {
    const char* message;
    if (target.begin(r->content_len, &message) != ESP_OK) {
        respond_error(r, "400 Bad Request", "update", message);
        return ESP_FAIL;
    }
    httpd_req_t* copy;
    if (httpd_req_async_handler_begin(r, &copy) == ESP_OK) {
        copy->user_ctx = const_cast<Destination*>(&target);
        if (xTaskCreatePinnedToCore(receive, "update", 4608, copy, 4, nullptr, CORE_NETWORK) == pdPASS) return ESP_OK;
        httpd_req_async_handler_complete(copy);
    }
    target.cancel();
    respond_error(r, "503 Service Unavailable", "memory", "Not enough memory: try again.");
    return ESP_FAIL;
}
} // namespace

esp_err_t api_update(httpd_req_t* r) { return update(r, FIRMWARE); }
esp_err_t api_update_models(httpd_req_t* r) { return update(r, MODELS); }
