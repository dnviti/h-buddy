#include <cstring>
#include <memory>
#include <tuple>

#include "internal.h"
#include "soc/soc_caps.h"
#include "system.h"

#if CONFIG_HB_BLUETOOTH
static constexpr bool WITH_BLUETOOTH = true;
#else
static constexpr bool WITH_BLUETOOTH = false;
#endif

esp_err_t api_config_read(httpd_req_t* r) {
    JsonDocument d;
    config_to_json(with_config([](const Config& c) { return c; }), d.to<JsonObject>());
    // The page hides the fields it does not receive: only what this board can do is shown.
    d["audio"].remove("muted"); // not a setting: it has its own command
    if (!BOARD_ECHO) {
        d["audio"].remove("processing");
        d["audio"].remove("interruptible");
        d["audio"].remove("mics_used");
        d["audio"].remove("mic_clock_reduced");
    }
    if (!WITH_BLUETOOTH) d["audio"].remove("music_output");
#if SOC_TOUCH_SENSOR_VERSION != 1
    d["button"].remove("touch");
    d["button"].remove("touch_threshold");
#endif
    d["access"]["password"]["set"] = access_is_set();
    size_t count = 0;
    const WakeModel* m = voice_models(&count);
    JsonArray models = d["wake_word"]["models"].to<JsonArray>();
    for (size_t i = 0; i < count; i++) {
        JsonObject o = models.add<JsonObject>();
        o["id"] = m[i].id;
        o["name"] = m[i].name;
    }
    return respond_json(r, d);
}

// Checks the new page password. Returns nullptr if there is none or it is not good (in that case it writes the error).
static const char* checked_new_password(httpd_req_t* r, JsonObjectConst access, bool first_time, JsonObject errors) {
    const char* next = access["password"] | static_cast<const char*>(nullptr);
    if (!next) {
        if (first_time || !access["password"].isNull()) errors["access.password"] = "Choose a password for this page.";
        return nullptr;
    }
    const size_t n = strlen(next);
    if (n < 8 || n > 64) {
        errors["access.password"] = "Use 8 to 64 characters.";
        return nullptr;
    }
    if (first_time) return next;
    const char* current = access["current_password"] | "";
    if (attempts_wait_s(r)) errors["access.current_password"] = "Too many attempts: wait a little.";
    else if (!access_verify(current)) {
        attempts_wrong(r);
        errors["access.current_password"] = "The current password is not right.";
    } else return next;
    return nullptr;
}

static bool is_known_model(const char* id) {
    size_t count = 0;
    const WakeModel* m = voice_models(&count);
    for (size_t i = 0; i < count; i++)
        if (!strcmp(m[i].id, id)) return true;
    return false;
}

esp_err_t api_config_change(httpd_req_t* r) {
    JsonDocument request, d;
    if (!read_body(r, request)) return ESP_OK;
    const bool first_time = !access_is_set();
    auto next = std::unique_ptr<Config>(new (std::nothrow) Config(with_config([](const Config& c) { return c; })));
    if (!next) return respond_error(r, "503 Service Unavailable", "memory", "Not enough memory: try again.");
    const auto needs_restart = [](const Config& c) { // what is read only at start; the rest is applied at once
        return std::tuple(c.touch, c.touch ? c.touch_threshold : 0);
    };
    const auto before = needs_restart(*next);

    JsonObject errors = d["errors"].to<JsonObject>();
    request["audio"].remove("muted");
    config_apply(*next, request.as<JsonObjectConst>(), errors);
    if (request["wake_word"]["model"].is<const char*>() && !is_known_model(next->model)) errors["wake_word.model"] = "Wake word not available.";
    if (first_time && !next->ssid[0]) errors["network.ssid"] = "Choose your home network.";
    const char* password = checked_new_password(r, request["access"], first_time, errors);
    d["restart_required"] = needs_restart(*next) != before;
    if (!WITH_BLUETOOTH && strcmp(next->music_output, "speakers")) errors["audio.music_output"] = "This board has no Bluetooth output.";
    if (errors.size()) {
        d["error"] = "fields";
        d["message"] = "Some fields are not right.";
        return respond_json(r, d, "400 Bad Request");
    }

    // First the configuration, then the password: if the first is not saved, the board stays in first setup.
    esp_err_t e = config_save(*next);
    if (e == ESP_OK && password) {
        e = access_set(password);
        if (e == ESP_OK) {
            sessions_close_all();
            d["csrf"] = session_open(r)->csrf;
        }
    }
    if (e != ESP_OK) return respond_error(r, "500 Internal Server Error", "save", "Saving failed.");
    return respond_json(r, d);
}

esp_err_t api_networks(httpd_req_t* r) {
    JsonDocument d;
    networks_to_json(d.to<JsonObject>());
    return respond_json(r, d);
}
