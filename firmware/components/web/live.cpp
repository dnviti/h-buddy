// WebSocket of the page: metrics every 100 ms only if someone is watching, plus question, answer and errors.
#include <atomic>
#include <cstring>

#include "esp_timer.h"
#include "internal.h"
#include "lwip/sockets.h"
#include "system.h"

namespace {
constexpr int MAX_GUESTS = 3;
struct Guest {
    int fd = -1;
    char cookie[33];
};
Guest s_guests[MAX_GUESTS]; // only in the server task
httpd_handle_t s_server;
esp_timer_handle_t s_tick;
std::atomic<bool> s_queued{false}, s_someone{false};

bool can_receive(int fd) { // a sleeping phone must not stop the server
    fd_set writable;
    FD_ZERO(&writable);
    FD_SET(fd, &writable);
    timeval no_wait{};
    return select(fd + 1, nullptr, &writable, nullptr, &no_wait) == 1;
}

void send_to_all(const char* text, size_t n) {
    httpd_ws_frame_t f{};
    f.type = HTTPD_WS_TYPE_TEXT;
    f.final = true;
    f.payload = reinterpret_cast<uint8_t*>(const_cast<char*>(text));
    f.len = n;
    bool someone = false;
    for (Guest& o : s_guests) {
        if (o.fd < 0) continue;
        if (httpd_ws_get_fd_info(s_server, o.fd) != HTTPD_WS_CLIENT_WEBSOCKET) {
            o.fd = -1;
            continue;
        }
        if (!session_active(o.cookie)) {
            httpd_sess_trigger_close(s_server, o.fd);
            o.fd = -1;
            continue;
        }
        someone = true;
        if (can_receive(o.fd) && httpd_ws_send_frame_async(s_server, o.fd, &f) != ESP_OK) httpd_sess_trigger_close(s_server, o.fd);
    }
    if (!someone) {
        s_someone = false;
        esp_timer_stop(s_tick);
    }
}

void send_metrics(void*) {
    s_queued = false;
    const VoiceMetrics v = voice_metrics();
    char direction[16] = "null", mics[32] = "", levels[40] = "";
    if (v.direction_valid) snprintf(direction, sizeof direction, "%.1f", v.direction_deg);
    for (int i = 0, a = 0, b = 0; i < v.mic_count && i < 4; i++) {
        a += snprintf(mics + a, sizeof mics - a, "%s%s", i ? "," : "", v.mics[i] ? "true" : "false");
        b += snprintf(levels + b, sizeof levels - b, "%s%.1f", i ? "," : "", v.level_db[i]);
    }
    char t[256];
    const int n = snprintf(t, sizeof t,
                           "{\"type\":\"metrics\",\"state\":\"%s\",\"microphones\":[%s],\"levels\":[%s],\"direction\":%s,\"muted\":%s,\"confidence\":%.2f}",
                           state_name(state_current()), mics, levels, direction, v.muted ? "true" : "false", v.wake_confidence);
    if (n > 0 && n < static_cast<int>(sizeof t)) send_to_all(t, n);
}

void tick(void*) {
    if (!s_queued.exchange(true) && httpd_queue_work(s_server, send_metrics, nullptr) != ESP_OK) s_queued = false;
}

void on_event(void*, esp_event_base_t, int32_t id, void* data) {
    if (!s_someone) return;
    JsonDocument d;
    switch (static_cast<HbEvent>(id)) {
    case HbEvent::QuestionText:
    case HbEvent::AnswerText:
        d["type"] = static_cast<HbEvent>(id) == HbEvent::QuestionText ? "question_text" : "answer_text";
        d["text"] = static_cast<const char*>(data);
        break;
    case HbEvent::Error:
        d["type"] = "error";
        d["code"] = static_cast<const ErrorData*>(data)->code;
        d["message"] = static_cast<const ErrorData*>(data)->message;
        break;
    default: return;
    }
    const size_t n = measureJson(d) + 1;
    auto* text = static_cast<char*>(malloc(n));
    if (!text) return;
    serializeJson(d, text, n);
    const auto send = [](void* arg) {
        auto* t = static_cast<char*>(arg);
        send_to_all(t, strlen(t));
        free(t);
    };
    if (httpd_queue_work(s_server, send, text) != ESP_OK) free(text);
}
} // namespace

esp_err_t live_before(httpd_req_t* r) {
    if (!host_valid(r) || !origin_valid(r)) {
        respond_error(r, "403 Forbidden", "origin", "Connection not allowed.");
        return ESP_FAIL;
    }
    const Session* s = session_of(r);
    if (!s) {
        respond_error(r, "401 Unauthorized", "session", "Login needed.");
        return ESP_FAIL;
    }
    for (Guest& o : s_guests)
        if (o.fd >= 0 && httpd_ws_get_fd_info(s_server, o.fd) != HTTPD_WS_CLIENT_WEBSOCKET) o.fd = -1;
    for (Guest& o : s_guests) {
        if (o.fd >= 0) continue;
        o.fd = httpd_req_to_sockfd(r);
        strcpy(o.cookie, s->cookie);
        s_someone = true;
        if (!esp_timer_is_active(s_tick)) esp_timer_start_periodic(s_tick, 100000);
        return ESP_OK;
    }
    respond_error(r, "503 Service Unavailable", "too_many", "Too many pages open.");
    return ESP_FAIL;
}

esp_err_t live_message(httpd_req_t* r) {
    if (r->method == HTTP_GET) return ESP_OK;
    // The page sends no commands from here: read and throw away, with a limit.
    uint8_t trash[128];
    httpd_ws_frame_t f{};
    f.payload = trash;
    const esp_err_t e = httpd_ws_recv_frame(r, &f, 0);
    if (e != ESP_OK || f.len > sizeof trash) return ESP_FAIL;
    return f.len ? httpd_ws_recv_frame(r, &f, sizeof trash) : ESP_OK;
}

void live_start(httpd_handle_t server) {
    s_server = server;
    esp_timer_create_args_t t{};
    t.name = "live";
    t.callback = tick;
    ESP_ERROR_CHECK(esp_timer_create(&t, &s_tick));
    ESP_ERROR_CHECK(esp_event_handler_register(HB_EVENTS, ESP_EVENT_ANY_ID, on_event, nullptr));
}
