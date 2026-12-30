// Network task of the assistant: the only one that touches the WebSocket. The other modules leave requests in a queue
// and audio in a buffer, so they never wait for the network.
#include <algorithm>
#include <cstring>

#include "button_press.h"
#include "common.h"
#include "esp_log.h"
#include "esp_random.h"
#include "esp_task_wdt.h"
#include "esp_timer.h"
#include "internal.h"
#include "system.h"

static const char* TAG = "assistant";

std::atomic<uint32_t> g_turn{0};
std::atomic<uint32_t> g_busy{0};

namespace {
constexpr int64_t S = 1000000;
constexpr int64_t PING_INTERVAL = 20 * S, NO_PONG = 50 * S;
constexpr int CODE_LIFETIME_S = 300;

QueueHandle_t s_queue;
SemaphoreHandle_t s_lock; // protects the data for the page
std::atomic<bool> s_ready{false}, s_paired{false};
std::atomic<int> s_latency_ms{-1};
char s_error[80];

void error_set(const char* text) {
    Lock b(s_lock);
    strlcpy(s_error, text, sizeof s_error);
}

// ------------------------------------------------ network task only
Link s_net;
Dialogue s_dialogue(s_net);
char s_code[8];
int64_t s_code_expires = 0, s_retry = 0, s_ping = 0, s_ping_sent = 0, s_heard = 0, s_open_since = 0;
int s_failures = 0;
bool s_denied = false; // the key is no longer valid: waiting for a new pairing
char s_address[97];
int s_known_volume = -1; // the last one Home Assistant knows
int s_known_muted = -1;

// Without an address the assistant is not configured: it does not try to connect and says so.
const char* idle_error() { return s_address[0] ? "" : "The Home Assistant address is missing."; }

void put_identity(JsonDocument& d) {
    d["id"] = system_mac().text;
    d["version"] = system_version();
}

bool introduce() {
    JsonDocument d;
    char key[48];
    if (s_code[0]) {
        d["type"] = "pair";
        d["code"] = s_code;
    } else {
        if (!key_load(key)) return false;
        d["type"] = "enter";
        d["key"] = key;
        d["protocol"] = 2;
    }
    put_identity(d);
    return s_net.send_json(d);
}

void disconnect(int64_t now, int64_t wait) {
    s_ready = false;
    s_latency_ms = -1;
    s_dialogue.dropped();
    s_net.close();
    s_retry = now + wait;
}

void handle_drop(int64_t now) {
    int64_t wait = reconnect_wait_ms(++s_failures, esp_random()) * 1000LL;
    const int code = s_net.close_code();
    switch (static_cast<CloseCode>(code)) {
    case CloseCode::Denied:
        s_denied = true;
        error_set("Access denied: pair H-Buddy again.");
        break;
    case CloseCode::Code:
        s_code[0] = 0;
        error_set("Code expired or refused: ask for a new one.");
        break;
    case CloseCode::Replaced: wait = std::max(wait, 300 * S); error_set("Another board is using the same pairing."); break;
    case CloseCode::TooMany: wait = std::max(wait, 120 * S); error_set("Home Assistant asks to wait."); break;
    default: error_set("Connection lost: trying again."); break;
    }
    ESP_LOGW(TAG, "connection closed (code %d), trying again in %d s", code, static_cast<int>(wait / S));
    disconnect(now, wait);
}

void connect(int64_t now) {
    if (!clock_ready()) { // without the date the certificate cannot be verified
        error_set("Waiting for the exact time from the internet.");
        s_retry = now + 2 * S;
        return;
    }
    Address a;
    const char* error = "The Home Assistant address is not valid.";
    esp_task_wdt_delete(nullptr); // name lookup, connection and certificate can take longer than the limit
    const bool ok = parse_address(s_address, a) && s_net.open(a, error) && introduce();
    esp_task_wdt_add(nullptr);
    now = esp_timer_get_time();
    if (!ok) {
        error_set(error);
        disconnect(now, reconnect_wait_ms(++s_failures, esp_random()) * 1000LL);
        return;
    }
    s_open_since = s_heard = s_ping = now;
    s_ping_sent = 0;
}

void receive_key(JsonDocument& d) {
    const char* key = d["key"] | "";
    const size_t n = strlen(key);
    if (!s_code[0] || n < 40 || n > 46 || key_save(key) != ESP_OK) {
        ESP_LOGE(TAG, "pairing failed");
        return;
    }
    s_code[0] = 0;
    s_denied = false;
    s_paired = true;
    ESP_LOGI(TAG, "paired with Home Assistant");
    introduce();
}

void volume_from_ha(int percent) {
    if (percent < 0 || percent > 100) return;
    s_known_volume = percent;
    Config c = with_config([](const Config& x) { return x; });
    c.volume = percent;
    config_save(c);
}

bool receive_text() {
    JsonDocument d;
    if (deserializeJson(d, s_net.text(), s_net.length()) || !d.is<JsonObject>()) {
        ESP_LOGW(TAG, "unreadable message");
        return true;
    }
    const char* type = d["type"] | "";
    if (!strcmp(type, "paired")) receive_key(d);
    else if (!strcmp(type, "ready")) {
        s_ready = true;
        s_failures = 0;
        error_set("");
        s_known_volume = s_known_muted = -1; // Home Assistant wants volume and mute at every login
        music_repeat_state();
        ESP_LOGI(TAG, "assistant ready");
    } else if (!strcmp(type, "error") && (d["turn"] | 0u) == 0) error_set(d["message"] | "Home Assistant error.");
    else if (!strcmp(type, "music")) music_message(d);
    else if (!strcmp(type, "volume")) volume_from_ha(d["percent"] | -1);
    else if (!strcmp(type, "mute")) {
        if (d["enabled"].is<bool>()) mute_set(d["enabled"], "ha");
        s_known_muted = -1; // always answers with the real state
    } else if (!strcmp(type, "button")) {
        d.clear();
        d["type"] = "button_result";
        d["result"] = result_name(button_press(ButtonOrigin::Ha));
        return s_net.send_json(d);
    }
    else return s_dialogue.message(d);
    return true;
}

// Music and volume towards Home Assistant.
bool update_ha() {
    if (!s_ready) return true;
    const int volume = with_config([](const Config& c) { return static_cast<int>(c.volume); });
    if (volume != s_known_volume) {
        s_known_volume = volume;
        JsonDocument d;
        d["type"] = "volume";
        d["percent"] = volume;
        if (!s_net.send_json(d)) return false;
    }
    const int muted = voice_metrics().muted;
    if (muted != s_known_muted) {
        s_known_muted = muted;
        JsonDocument d;
        d["type"] = "mute_state";
        d["enabled"] = muted != 0;
        if (!s_net.send_json(d)) return false;
    }
    JsonDocument d;
    return !music_state_json(d) || s_net.send_json(d);
}

void change_address(int64_t now) {
    char next[97];
    with_config([&](const Config& c) { return strlcpy(next, c.assistant_address, sizeof next); });
    if (!strcmp(next, s_address)) return;
    strcpy(s_address, next);
    error_set(idle_error());
    s_failures = 0;
    disconnect(now, 0);
}

bool run(const Request& r, int64_t now) {
    switch (r.type) {
    case Request::Pair:
        strcpy(s_code, r.code);
        s_code_expires = now + CODE_LIFETIME_S * S;
        s_failures = 0;
        error_set("");
        disconnect(now, 0);
        return true;
    case Request::Forget:
        s_code[0] = 0;
        s_denied = s_paired = false;
        error_set(idle_error());
        disconnect(now, 0);
        return true;
    case Request::Config: change_address(now); return true;
    case Request::Begin:
    case Request::Text: {
        const bool starts = s_ready;
        const bool ok = !starts || s_dialogue.request(r);
        if (!starts) {
            voice_error("network");
            dialogue_release(r.turn);
        }
        if (r.type == Request::Text) free(r.text);
        return ok;
    }
    default: return !s_ready || s_dialogue.request(r);
    }
}

bool listen_network(int64_t now) {
    if (s_dialogue.is_holding()) { // the speakers are full: TCP slows down the sender
        vTaskDelay(pdMS_TO_TICKS(10));
        return true;
    }
    switch (s_net.read(s_dialogue.is_listening() ? 10 : 40)) {
    case Link::Incoming::Closed: return false;
    case Link::Incoming::None: return true;
    case Link::Incoming::Audio: s_dialogue.audio(reinterpret_cast<const uint8_t*>(s_net.text()), s_net.length()); break;
    case Link::Incoming::Pong:
        if (s_ping_sent) s_latency_ms = static_cast<int>((esp_timer_get_time() - s_ping_sent) / 1000);
        break;
    case Link::Incoming::Text:
        if (!receive_text()) return false;
        break;
    }
    s_heard = now;
    return true;
}

bool keep_alive(int64_t now) {
    if (now - s_heard > NO_PONG) {
        ESP_LOGW(TAG, "no answer from Home Assistant");
        return false;
    }
    if (!s_ready && !s_code[0] && now - s_open_since > 20 * S) return false; // "ready" never arrived
    if (now - s_ping < PING_INTERVAL) return true;
    s_ping = s_ping_sent = now;
    return s_net.send_ping();
}

void task(void*) {
    esp_task_wdt_add(nullptr);
    s_paired = [] {
        char key[48];
        return key_load(key);
    }();
    for (;;) {
        esp_task_wdt_reset();
        int64_t now = esp_timer_get_time();
        bool alive = true;
        Request r;
        while (alive && xQueueReceive(s_queue, &r, s_net.is_open() ? 0 : pdMS_TO_TICKS(200)) == pdTRUE) alive = run(r, now);
        if (s_code[0] && now > s_code_expires) {
            s_code[0] = 0;
            error_set("Code expired: ask for a new one.");
            disconnect(now, 0);
        }
        if (s_net.is_open()) {
            alive = alive && s_dialogue.loop(now) && listen_network(now) && update_ha() && keep_alive(now);
            if (!alive) handle_drop(esp_timer_get_time());
        } else if ((s_code[0] || (s_paired && !s_denied)) && s_address[0] && now >= s_retry && network_data().connected &&
                   state_current() != State::Updating) connect(now);
    }
}

bool enqueue(Request& r) { return s_queue && xQueueSend(s_queue, &r, 0) == pdTRUE; }

uint32_t new_turn() { // reserves the dialogue; 0 if not possible
    static portMUX_TYPE mux = portMUX_INITIALIZER_UNLOCKED;
    uint32_t turn = 0;
    portENTER_CRITICAL(&mux);
    if (s_ready && !g_busy) g_busy = turn = ++g_turn;
    portEXIT_CRITICAL(&mux);
    if (turn) output_open(turn);
    return turn;
}
} // namespace

bool assistant_ready() { return s_ready; }

bool assistant_begin(const char* origin) {
    Request r{};
    r.type = Request::Begin;
    r.turn = new_turn();
    if (!r.turn) return false;
    strlcpy(r.origin, origin, sizeof r.origin);
    if (enqueue(r)) return true;
    dialogue_release(r.turn);
    return false;
}

void assistant_cancel() {
    Request r{};
    r.type = Request::Cancel;
    r.turn = g_busy.exchange(0); // from here a new turn can start: requests stay in order
    if (r.turn) enqueue(r);
}

bool assistant_text(const char* question) {
    Request r{};
    r.type = Request::Text;
    r.text = strdup(question);
    if (!r.text) return false;
    r.turn = new_turn();
    if (r.turn && enqueue(r)) return true;
    if (r.turn) dialogue_release(r.turn);
    free(r.text);
    return false;
}

AssistantData assistant_data() {
    AssistantData d{s_ready, s_paired, s_latency_ms, {}};
    if (!s_lock) return d;
    Lock b(s_lock);
    strcpy(d.error, s_error);
    return d;
}

esp_err_t assistant_pair(char code[7], int* expires_s) {
    if (!s_queue || !network_data().connected) return ESP_ERR_INVALID_STATE;
    uint32_t n;
    do n = esp_random();
    while (n >= 4294000000u); // so every code has the same probability
    snprintf(code, 7, "%06u", static_cast<unsigned>(n % 1000000));
    Request r{};
    r.type = Request::Pair;
    strcpy(r.code, code);
    *expires_s = CODE_LIFETIME_S;
    return enqueue(r) ? ESP_OK : ESP_ERR_TIMEOUT;
}

void assistant_forget() {
    key_erase();
    Request r{};
    r.type = Request::Forget;
    enqueue(r);
}

void assistant_start() {
    s_lock = xSemaphoreCreateMutex();
    music_prepare();
    s_queue = xQueueCreate(6, sizeof(Request));
    if (!output_prepare()) ESP_LOGE(TAG, "out of memory");
    with_config([](const Config& c) { return strlcpy(s_address, c.assistant_address, sizeof s_address); });
    error_set(idle_error());
    ESP_ERROR_CHECK(esp_event_handler_register(
        HB_EVENTS, static_cast<int32_t>(HbEvent::Config),
        [](void*, esp_event_base_t, int32_t, void*) {
            Request r{};
            r.type = Request::Config;
            enqueue(r);
        },
        nullptr));
    xTaskCreatePinnedToCore(task, "assistant", 7168, nullptr, 5, nullptr, CORE_NETWORK);
}
