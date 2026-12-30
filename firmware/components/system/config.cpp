#include "config.h"

#include <cctype>
#include <cstddef>
#include <cstdio>
#include <cstring>

#define POS(field) offsetof(Config, field)
#define TEXT(sec, name, key, field, rule) {sec, name, key, Type::Text, rule, false, POS(field), 0, sizeof(Config::field), nullptr}
#define SECRET(sec, name, key, field, rule) {sec, name, key, Type::Text, rule, true, POS(field), 0, sizeof(Config::field), nullptr}
#define CHOICE(sec, name, key, field, choices) {sec, name, key, Type::Text, Rule::Choice, false, POS(field), 0, sizeof(Config::field), choices}
#define YESNO(sec, name, key, field) {sec, name, key, Type::YesNo, Rule::None, false, POS(field), 0, 1, nullptr}
#define NUM8(sec, name, key, field, min, max) {sec, name, key, Type::Number8, Rule::None, false, POS(field), min, max, nullptr}
#define NUM16(sec, name, key, field, min, max) {sec, name, key, Type::Number16, Rule::None, false, POS(field), min, max, nullptr}

const Field FIELDS[] = {
    TEXT("general", "name", "name", name, Rule::Required),
    TEXT("network", "ssid", "ssid", ssid, Rule::Required),
    SECRET("network", "password", "wifi_pw", wifi_password, Rule::WifiPassword),
    TEXT("network", "hostname", "hostname", hostname, Rule::Host),
    YESNO("network", "static_ip", "static_ip", static_ip),
    TEXT("network", "ip", "ip", ip, Rule::Ip),
    TEXT("network", "netmask", "netmask", netmask, Rule::Ip),
    TEXT("network", "gateway", "gateway", gateway, Rule::Ip),
    TEXT("network", "dns", "dns", dns, Rule::Ip),
    TEXT("assistant", "address", "assistant_addr", assistant_address, Rule::Https),
    YESNO("mqtt", "enabled", "mqtt_enabled", mqtt_enabled),
    TEXT("mqtt", "address", "mqtt_address", mqtt_address, Rule::None),
    NUM16("mqtt", "port", "mqtt_port", mqtt_port, 1, 65535),
    TEXT("mqtt", "user", "mqtt_user", mqtt_user, Rule::None),
    SECRET("mqtt", "password", "mqtt_pw", mqtt_password, Rule::None),
    TEXT("mqtt", "prefix", "mqtt_prefix", mqtt_prefix, Rule::Prefix),
    NUM8("audio", "volume", "volume", volume, 0, 100),
    NUM8("audio", "max_volume", "max_volume", max_volume, 10, 100),
    NUM8("audio", "gain_db", "gain_db", gain_db, 0, 36),
    YESNO("audio", "sounds", "sounds", sounds),
    NUM8("audio", "music_during_dialogue", "music_dialogue", music_during_dialogue, 0, 100),
    YESNO("audio", "muted", "muted", muted),
    CHOICE("audio", "processing", "processing", processing, "automatic|far|separate"),
    YESNO("audio", "interruptible", "interruptible", interruptible),
    NUM8("audio", "mics_used", "mics_used", mics_used, 2, 4),
    YESNO("audio", "mic_clock_reduced", "mic_clock", mic_clock_reduced),
    CHOICE("audio", "music_output", "music_output", music_output, "speakers|bluetooth"),
    YESNO("wake_word", "enabled", "wake_enabled", wake_word_enabled),
    NUM8("wake_word", "sensitivity", "sensitivity", sensitivity, 0, 100),
    TEXT("wake_word", "model", "model", model, Rule::None),
    YESNO("light", "enabled", "light_enabled", light_enabled),
    NUM8("light", "brightness", "brightness", brightness, 1, 100),
    YESNO("light", "night", "night", night),
    TEXT("light", "night_from", "night_from", night_from, Rule::Time),
    TEXT("light", "night_to", "night_to", night_to, Rule::Time),
    NUM8("light", "night_brightness", "night_bright", night_brightness, 0, 100),
    CHOICE("button", "short", "button_short", button_short, "talk|stop|none"),
    YESNO("button", "factory_reset", "button_reset", button_factory_reset),
    YESNO("button", "touch", "touch", touch),
    NUM8("button", "touch_threshold", "touch_threshold", touch_threshold, 5, 90),
    NUM16("access", "session_min", "session_min", session_min, 5, 43200),
};
const size_t FIELD_COUNT = sizeof FIELDS / sizeof *FIELDS;

void config_defaults(Config& c, const uint8_t mac[6]) {
    c = Config{};
    strcpy(c.name, "H-Buddy");
    snprintf(c.hostname, sizeof c.hostname, "h-buddy-%02x%02x", mac[4], mac[5]);
    strcpy(c.netmask, "255.255.255.0");
    c.mqtt_port = 1883;
    strcpy(c.mqtt_prefix, "homeassistant");
    c.volume = 60;
    c.max_volume = 85;
    c.gain_db = 12;
    c.sounds = true;
    c.music_during_dialogue = 10;
    strcpy(c.processing, "automatic");
    c.interruptible = true;
    c.mics_used = 4;
    strcpy(c.music_output, "speakers");
    c.wake_word_enabled = true;
    c.sensitivity = 50;
    strcpy(c.model, "okay_nabu");
    c.light_enabled = true;
    c.brightness = 60;
    strcpy(c.night_from, "22:30");
    strcpy(c.night_to, "07:00");
    c.night_brightness = 10;
    strcpy(c.button_short, "talk");
    c.button_factory_reset = true;
    c.touch_threshold = 20;
    c.session_min = 720;
}

void config_to_json(const Config& c, JsonObject output) {
    const auto* base = reinterpret_cast<const uint8_t*>(&c);
    for (const Field& f : FIELDS) {
        JsonObject section = output[f.section];
        if (section.isNull()) section = output[f.section].to<JsonObject>();
        const uint8_t* p = base + f.position;
        switch (f.type) {
        case Type::YesNo: section[f.name] = *reinterpret_cast<const bool*>(p); break;
        case Type::Number8: section[f.name] = *p; break;
        case Type::Number16: section[f.name] = *reinterpret_cast<const uint16_t*>(p); break;
        case Type::Text:
            if (f.secret) section[f.name]["set"] = *p != 0;
            else section[f.name] = reinterpret_cast<const char*>(p);
        }
    }
}

static bool parse_number(const char*& t, int max_digits, int max, int& n) {
    int digits = 0;
    for (n = 0; isdigit(static_cast<unsigned char>(*t)) && digits < max_digits; t++, digits++) n = n * 10 + (*t - '0');
    return digits > 0 && n <= max;
}

bool is_valid_ip(const char* t) {
    int n = 0;
    for (int i = 0; i < 4; i++) {
        if (i && *t++ != '.') return false;
        if (!parse_number(t, 3, 255, n)) return false;
    }
    return *t == 0;
}

static bool time_to_minutes(const char* t, int& minutes) {
    int h = 0, m = 0;
    if (strlen(t) != 5 || t[2] != ':' || !parse_number(t, 2, 23, h)) return false;
    t++;
    if (!parse_number(t, 2, 59, m) || *t) return false;
    minutes = h * 60 + m;
    return true;
}

bool in_time_range(int minutes, const char* from, const char* to) {
    int x = 0, y = 0;
    if (!time_to_minutes(from, x) || !time_to_minutes(to, y)) return false;
    return x <= y ? minutes >= x && minutes < y : minutes >= x || minutes < y;
}

static bool is_valid_hostname(const char* t) {
    const size_t n = strlen(t);
    if (n == 0 || t[0] == '-' || t[n - 1] == '-') return false;
    for (; *t; t++)
        if (!(islower(static_cast<unsigned char>(*t)) || isdigit(static_cast<unsigned char>(*t)) || *t == '-')) return false;
    return true;
}

static bool is_valid_https(const char* t) {
    if (strncmp(t, "https://", 8) != 0 || !isalnum(static_cast<unsigned char>(t[8]))) return false;
    for (t += 8; *t && *t != ':'; t++)
        if (!(isalnum(static_cast<unsigned char>(*t)) || *t == '.' || *t == '-')) return false;
    if (!*t) return true;
    int port = 0;
    return parse_number(++t, 5, 65535, port) && port > 0 && *t == 0;
}

static bool is_valid_choice(const char* choices, const char* t) {
    const size_t n = strlen(t);
    for (const char* p = choices; p; p = strchr(p, '|')) {
        if (*p == '|') p++;
        if (n && strncmp(p, t, n) == 0 && (p[n] == '|' || p[n] == 0)) return true;
    }
    return false;
}

static const char* check_text(const Field& f, const char* t) {
    const size_t n = strlen(t);
    if (n >= f.max) return "Text too long.";
    for (const char* p = t; *p; p++)
        if (static_cast<unsigned char>(*p) < 0x20 || *p == 0x7f) return "Contains characters that are not allowed.";
    switch (f.rule) {
    case Rule::None: break;
    case Rule::Required: return n ? nullptr : "Cannot be empty.";
    case Rule::Host: return is_valid_hostname(t) ? nullptr : "Use only lower case letters, numbers and hyphens.";
    case Rule::Ip: return !n || is_valid_ip(t) ? nullptr : "Invalid address.";
    case Rule::Https: return !n || is_valid_https(t) ? nullptr : "Enter an address like https://home.example.com, with nothing after it."; // empty: not configured
    case Rule::Time: {
        int m;
        return time_to_minutes(t, m) ? nullptr : "Enter a time like 22:30.";
    }
    case Rule::Choice: return is_valid_choice(f.choices, t) ? nullptr : "Value not allowed.";
    case Rule::WifiPassword: return n == 0 || n >= 8 ? nullptr : "The Wi-Fi password has at least 8 characters.";
    case Rule::Prefix:
        if (!n || strpbrk(t, "#+ ") || t[0] == '/' || t[n - 1] == '/') return "Invalid prefix.";
        break;
    }
    return nullptr;
}

static const char* set_field(const Field& f, uint8_t* p, JsonVariantConst v) {
    if (f.type == Type::YesNo) {
        if (!v.is<bool>()) return "Yes or no is needed.";
        *reinterpret_cast<bool*>(p) = v.as<bool>();
        return nullptr;
    }
    if (f.type == Type::Text) {
        if (!v.is<const char*>()) return "A text is needed.";
        const char* t = v.as<const char*>();
        if (strlen(t) != v.as<JsonString>().size()) return "Contains characters that are not allowed.";
        if (const char* e = check_text(f, t)) return e;
        memset(p, 0, f.max);
        memcpy(p, t, strlen(t));
        return nullptr;
    }
    if (!v.is<long>()) return "A whole number is needed.";
    const long n = v.as<long>();
    if (n < f.min || n > f.max) return "Number out of range.";
    if (f.type == Type::Number8) *p = static_cast<uint8_t>(n);
    else *reinterpret_cast<uint16_t*>(p) = static_cast<uint16_t>(n);
    return nullptr;
}

static void check_together(const Config& c, JsonObject errors) {
    if (c.static_ip) {
        if (!c.ip[0]) errors["network.ip"] = "A static address needs the IP.";
        if (!c.netmask[0]) errors["network.netmask"] = "A static address needs the netmask.";
        if (!c.gateway[0]) errors["network.gateway"] = "A static address needs the gateway.";
    }
    if (c.mqtt_enabled && !c.mqtt_address[0]) errors["mqtt.address"] = "Enter the server address.";
}

bool config_apply(Config& c, JsonObjectConst changes, JsonObject errors) {
    char key[48];
    auto* base = reinterpret_cast<uint8_t*>(&c);
    for (JsonPairConst section : changes) {
        const char* s = section.key().c_str();
        if (!section.value().is<JsonObjectConst>()) {
            errors[s] = "Invalid section.";
            continue;
        }
        for (JsonPairConst v : section.value().as<JsonObjectConst>()) {
            const char* name = v.key().c_str();
            if (!strcmp(s, "access") && (!strcmp(name, "password") || !strcmp(name, "current_password"))) continue;
            const Field* found = nullptr;
            for (const Field& f : FIELDS)
                if (!strcmp(f.section, s) && !strcmp(f.name, name)) found = &f;
            const char* error = found ? set_field(*found, base + found->position, v.value()) : "Unknown field.";
            if (error) {
                snprintf(key, sizeof key, "%.20s.%.24s", s, name);
                errors[key] = error;
            }
        }
    }
    check_together(c, errors);
    return errors.size() == 0;
}
