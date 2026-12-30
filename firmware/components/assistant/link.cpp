#include <cstring>

#include "esp_crt_bundle.h"
#include "esp_log.h"
#include "esp_transport_ssl.h"
#include "esp_transport_ws.h"
#include "internal.h"

static const char* TAG = "assistant";
static constexpr int WRITE_TIMEOUT_MS = 4000;

bool Link::open(const Address& a, const char*& error) {
    close();
    n_ = partial_ = frame_ = 0;
    code_ = 0;
    buffer_ = static_cast<char*>(malloc(BUFFER));
    ssl_ = esp_transport_ssl_init();
    ws_ = ssl_ ? esp_transport_ws_init(ssl_) : nullptr;
    if (!buffer_ || !ws_) {
        error = "Not enough memory.";
        close();
        return false;
    }
    // Certificate always verified, name included: there is no option to skip the check.
    esp_transport_ssl_crt_bundle_attach(ssl_, esp_crt_bundle_attach);
    esp_transport_ws_config_t c{};
    c.ws_path = "/api/h_buddy/link";
    c.user_agent = "h-buddy";
    c.propagate_control_frames = true;
    esp_transport_ws_set_config(ws_, &c);
    if (esp_transport_connect(ws_, a.host, a.port, 10000) >= 0) return true;

    const int status = esp_transport_ws_get_upgrade_request_status(ws_);
    const esp_tls_error_handle_t tls = esp_transport_get_error_handle(ssl_);
    if (status == 404) error = "Home Assistant answers, but the updated integration is missing.";
    else if (status >= 400) error = "Home Assistant refused the connection.";
    else if (tls && tls->esp_tls_flags) error = "Invalid certificate: connection refused.";
    else error = "Home Assistant cannot be reached.";
    ESP_LOGW(TAG, "%s (http %d, tls 0x%x)", error, status, tls ? tls->esp_tls_error_code : 0);
    close();
    return false;
}

void Link::close() {
    if (ws_) {
        esp_transport_close(ws_);
        esp_transport_destroy(ws_);
    }
    if (ssl_) esp_transport_destroy(ssl_);
    free(buffer_);
    ws_ = ssl_ = nullptr;
    buffer_ = nullptr;
}

bool Link::send(int opcode, const char* data, size_t n) {
    return ws_ && esp_transport_ws_send_raw(ws_, static_cast<ws_transport_opcodes_t>(opcode | WS_TRANSPORT_OPCODES_FIN), data, n, WRITE_TIMEOUT_MS) >= 0;
}

bool Link::send_json(const JsonDocument& d) {
    const size_t n = measureJson(d) + 1;
    auto* t = static_cast<char*>(malloc(n));
    if (!t) return false;
    serializeJson(d, t, n);
    const bool ok = send(WS_TRANSPORT_OPCODES_TEXT, t, n - 1);
    free(t);
    return ok;
}

bool Link::send_audio(const int16_t* pcm, size_t samples) {
    return send(WS_TRANSPORT_OPCODES_BINARY, reinterpret_cast<const char*>(pcm), samples * 2);
}

bool Link::send_ping() { return send(WS_TRANSPORT_OPCODES_PING, nullptr, 0); }

Link::Incoming Link::read(int wait_ms) {
    const int ready = esp_transport_poll_read(ws_, wait_ms);
    if (ready == 0) return Incoming::None;
    if (ready < 0) return Incoming::Closed;
    const int received = esp_transport_read(ws_, buffer_ + partial_, BUFFER - 1 - partial_, 2000);
    if (received < 0) return Incoming::Closed;
    const ws_transport_opcodes_t type = esp_transport_ws_get_read_opcode(ws_);
    switch (type) {
    case WS_TRANSPORT_OPCODES_PING: return send(WS_TRANSPORT_OPCODES_PONG, buffer_ + partial_, received) ? Incoming::None : Incoming::Closed;
    case WS_TRANSPORT_OPCODES_PONG: return Incoming::Pong;
    case WS_TRANSPORT_OPCODES_CLOSE:
        if (received >= 2) code_ = static_cast<uint8_t>(buffer_[partial_]) << 8 | static_cast<uint8_t>(buffer_[partial_ + 1]);
        return Incoming::Closed;
    case WS_TRANSPORT_OPCODES_BINARY:
        n_ = received;
        return received ? Incoming::Audio : Incoming::None;
    case WS_TRANSPORT_OPCODES_TEXT:
    case WS_TRANSPORT_OPCODES_CONT:
        partial_ += received;
        if (partial_ >= BUFFER - 1) { // beyond the agreed limit: something is wrong, better to start again
            ESP_LOGE(TAG, "message too long");
            return Incoming::Closed;
        }
        frame_ += received;
        if (frame_ < static_cast<size_t>(esp_transport_ws_get_read_payload_len(ws_))) return Incoming::None;
        frame_ = 0;
        if (!esp_transport_ws_get_fin_flag(ws_)) return Incoming::None;
        n_ = partial_;
        buffer_[n_] = 0;
        partial_ = 0;
        return Incoming::Text;
    default: return Incoming::None;
    }
}
