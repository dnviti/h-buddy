#include <cstring>
#include <memory>

#include "internal.h"

size_t ChunkedWriter::write(const uint8_t* data, size_t n) {
    for (size_t rest = n; rest && result_ == ESP_OK;) {
        const size_t k = rest < sizeof chunk_ - n_ ? rest : sizeof chunk_ - n_;
        memcpy(chunk_ + n_, data, k);
        n_ += k;
        data += k;
        rest -= k;
        if (n_ == sizeof chunk_) {
            result_ = httpd_resp_send_chunk(r_, chunk_, n_);
            n_ = 0;
        }
    }
    return result_ == ESP_OK ? n : 0;
}

esp_err_t ChunkedWriter::finish() {
    if (n_ && result_ == ESP_OK) result_ = httpd_resp_send_chunk(r_, chunk_, n_);
    return result_ == ESP_OK ? httpd_resp_send_chunk(r_, nullptr, 0) : result_;
}

esp_err_t respond_json(httpd_req_t* r, const JsonDocument& d, const char* status) {
    httpd_resp_set_status(r, status);
    httpd_resp_set_type(r, "application/json");
    if (d.overflowed()) {
        httpd_resp_set_status(r, "503 Service Unavailable");
        return httpd_resp_sendstr(r, R"({"error":"memory","message":"Not enough memory: try again."})");
    }
    ChunkedWriter s(r);
    serializeJson(d, s);
    return s.finish();
}

esp_err_t respond_error(httpd_req_t* r, const char* status, const char* code, const char* message) {
    JsonDocument d;
    d["error"] = code;
    d["message"] = message;
    return respond_json(r, d, status);
}

bool read_body(httpd_req_t* r, JsonDocument& d) {
    constexpr size_t MAX_BODY = 4096;
    if (r->content_len == 0 || r->content_len > MAX_BODY) {
        // Body not read: the connection is closed, otherwise it would be taken for the next request.
        httpd_resp_set_hdr(r, "Connection", "close");
        respond_error(r, r->content_len ? "413 Content Too Large" : "400 Bad Request", "body", "Request empty or too long.");
        httpd_sess_trigger_close(r->handle, httpd_req_to_sockfd(r));
        return false;
    }
    std::unique_ptr<char, decltype(&free)> text(static_cast<char*>(malloc(r->content_len)), free);
    if (!text) {
        respond_error(r, "503 Service Unavailable", "memory", "Not enough memory: try again.");
        return false;
    }
    size_t received = 0;
    while (received < r->content_len) {
        const int n = httpd_req_recv(r, text.get() + received, r->content_len - received);
        if (n <= 0) {
            httpd_resp_send_err(r, HTTPD_408_REQ_TIMEOUT, nullptr);
            httpd_sess_trigger_close(r->handle, httpd_req_to_sockfd(r));
            return false;
        }
        received += n;
    }
    if (deserializeJson(d, text.get(), received, DeserializationOption::NestingLimit(4)) || !d.is<JsonObject>()) {
        respond_error(r, "400 Bad Request", "json", "Unreadable request.");
        return false;
    }
    return true;
}
