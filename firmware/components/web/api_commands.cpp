#include <cstring>

#include "assistant.h"
#include "button_press.h"
#include "internal.h"
#include "system.h"

static esp_err_t respond_empty(httpd_req_t* r, const char* status = "200 OK") {
    JsonDocument d;
    d.to<JsonObject>();
    return respond_json(r, d, status);
}

esp_err_t api_pair(httpd_req_t* r) {
    char code[7];
    int expires = 0;
    if (!with_config([](const Config& c) { return c.assistant_address[0]; }))
        return respond_error(r, "409 Conflict", "assistant", "First enter the Home Assistant address.");
    if (assistant_pair(code, &expires) != ESP_OK)
        return respond_error(r, "409 Conflict", "assistant", "H-Buddy cannot reach Home Assistant: check network and address.");
    JsonDocument d;
    d["code"] = code;
    d["expires_s"] = expires;
    return respond_json(r, d);
}

esp_err_t api_forget(httpd_req_t* r) {
    assistant_forget();
    return respond_empty(r);
}

esp_err_t api_ask(httpd_req_t* r) {
    JsonDocument d;
    if (!read_body(r, d)) return ESP_OK;
    const char* text = d["text"] | "";
    size_t characters = 0;
    for (const char* p = text; *p; p++) characters += (static_cast<uint8_t>(*p) & 0xC0) != 0x80;
    if (characters == 0 || characters > 500) return respond_error(r, "400 Bad Request", "text", "Write a question, at most 500 characters.");
    if (!assistant_ready()) return respond_error(r, "409 Conflict", "assistant", "The assistant is not connected.");
    if (!assistant_text(text)) return respond_error(r, "409 Conflict", "busy", "It is already answering: wait or press stop.");
    return respond_empty(r, "202 Accepted");
}

static esp_err_t factory_reset(httpd_req_t* r, const char* password) {
    if (attempts_wait_s(r)) return respond_error(r, "429 Too Many Requests", "wait", "Too many attempts: wait a little.");
    if (!access_verify(password)) {
        attempts_wrong(r);
        return respond_error(r, "400 Bad Request", "password", "Wrong password.");
    }
    if (config_erase() != ESP_OK) return respond_error(r, "500 Internal Server Error", "memory", "Erasing failed.");
    restart_in(1000, "factory_reset");
    return respond_empty(r);
}

esp_err_t api_command(httpd_req_t* r) {
    JsonDocument d;
    if (!read_body(r, d)) return ESP_OK;
    const char* action = d["action"] | "";
    if (!strcmp(action, "volume")) {
        const int value = d["value"] | -1;
        if (value < 0 || value > 100) return respond_error(r, "400 Bad Request", "value", "The volume goes from 0 to 100.");
        Config c = with_config([](const Config& x) { return x; });
        c.volume = value;
        if (config_save(c) != ESP_OK) return respond_error(r, "500 Internal Server Error", "save", "Saving failed.");
    } else if (!strcmp(action, "mute")) {
        if (!d["enabled"].is<bool>()) return respond_error(r, "400 Bad Request", "enabled", "Yes or no is needed.");
        const bool enabled = d["enabled"];
        if (!mute_set(enabled, "web"))
            return respond_error(r, "503 Service Unavailable", "mute", enabled ? "There is no confirmation that the microphones are off: try again or unplug the cable." : "The microphones could not be turned back on: try again.");
        d.clear();
        d["muted"] = voice_metrics().muted;
        return respond_json(r, d);
    } else if (!strcmp(action, "button")) {
        d.clear();
        d["result"] = result_name(button_press(ButtonOrigin::Web));
        return respond_json(r, d);
    } else if (!strcmp(action, "stop")) voice_stop();
    else if (!strcmp(action, "test_sound")) voice_test_sound("test");
    else if (!strcmp(action, "identify")) {
        light_identify();
        voice_test_sound("identify");
    } else if (!strcmp(action, "music_pause")) music_pause(true);
    else if (!strcmp(action, "music_resume")) music_pause(false);
    else if (!strcmp(action, "music_stop")) music_stop();
    else if (!strcmp(action, "restart")) restart_in(1000, "requested");
    else if (!strcmp(action, "factory_reset")) return factory_reset(r, d["password"] | "");
    else return respond_error(r, "400 Bad Request", "action", "Unknown command.");
    return respond_empty(r);
}
