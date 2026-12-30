// Configuration: one structure, one table that describes every field (JSON, NVS memory and checks use the same one).
// config.cpp does not depend on the board: it is tested on the PC, see test/.
#pragma once

#include <ArduinoJson.h>

#include <cstdint>

struct Config {
    char name[33];
    // network
    char ssid[33];
    char wifi_password[65];
    char hostname[33];
    bool static_ip;
    char ip[16], netmask[16], gateway[16], dns[16];
    // assistant
    char assistant_address[97];
    // mqtt
    bool mqtt_enabled;
    char mqtt_address[65];
    uint16_t mqtt_port;
    char mqtt_user[33];
    char mqtt_password[65];
    char mqtt_prefix[33];
    // audio
    uint8_t volume, max_volume, gain_db;
    bool sounds;
    uint8_t music_during_dialogue;
    bool muted; // changed with mute_set(), not from the settings page
    char processing[12];
    bool interruptible;
    uint8_t mics_used;
    bool mic_clock_reduced;
    char music_output[10];
    // wake word
    bool wake_word_enabled;
    uint8_t sensitivity;
    char model[24];
    // light
    bool light_enabled;
    uint8_t brightness;
    bool night;
    char night_from[6], night_to[6];
    uint8_t night_brightness;
    // button
    char button_short[8];
    bool button_factory_reset;
    bool touch;
    uint8_t touch_threshold;
    // access
    uint16_t session_min;
    bool operator==(const Config&) const = default;
};

enum class Type : uint8_t { YesNo, Number8, Number16, Text };
enum class Rule : uint8_t { None, Required, Host, Ip, Https, Time, Choice, WifiPassword, Prefix };

struct Field {
    const char* section;
    const char* name;
    const char* key; // NVS, at most 15 characters: never change it, the saved value would be lost
    Type type;
    Rule rule;
    bool secret;
    uint16_t position;
    uint16_t min; // for numbers
    uint16_t max; // for numbers; for texts the size of the field, final zero included
    const char* choices; // "a|b|c"
};

extern const Field FIELDS[];
extern const size_t FIELD_COUNT;

void config_defaults(Config& c, const uint8_t mac[6]);
// Secrets only as {"set":true|false}. Does not write access.password or wake_word.models: "web" adds them.
void config_to_json(const Config& c, JsonObject output);
// Applies to `c` the fields that are present. Errors in `errors` as "section.field": text; in that case `c` must be thrown away.
// The keys access.password and access.current_password are skipped: the caller handles them.
bool config_apply(Config& c, JsonObjectConst changes, JsonObject errors);
bool is_valid_ip(const char* t);
// True if `minutes` (0-1439) falls between "HH:MM" and "HH:MM", also across midnight.
bool in_time_range(int minutes, const char* from, const char* to);
