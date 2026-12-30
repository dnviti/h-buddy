#include <cmath>
#include <cstdio>
#include <cstring>
#include <vector>

#include "check.h"
#include "config.h"
#include "logic.h"
#include "resample.h"

int s_errors = 0, s_checks = 0;
void test_network_dialogue();
void test_button();

static const uint8_t MAC[6] = {0xfc, 0xe8, 0xc0, 0x7f, 0x1c, 0xe4};

// Applies a JSON and returns the key of the first error ("" if all is well).
static std::string apply(Config& c, const char* json) {
    JsonDocument d, e;
    CHECK(!deserializeJson(d, json));
    const bool ok = config_apply(c, d.as<JsonObjectConst>(), e.to<JsonObject>());
    CHECK(ok == (e.size() == 0));
    return ok ? "" : e.as<JsonObject>().begin()->key().c_str();
}

static void test_config() {
    Config base;
    config_defaults(base, MAC);
    CHECK(!strcmp(base.hostname, "h-buddy-1ce4") && !strcmp(base.name, "H-Buddy"));
    CHECK(!base.assistant_address[0]); // no default server: the assistant starts out not configured
    // The default values must pass their own checks, otherwise saving without changes would give an error.
    JsonDocument all;
    config_to_json(base, all.to<JsonObject>());
    all["network"]["ssid"] = "Home";
    all["network"].remove("password");
    all["mqtt"].remove("password");
    std::string t;
    serializeJson(all, t);
    Config c = base;
    CHECK(apply(c, t.c_str()) == "");
    strcpy(base.ssid, "Home");
    CHECK(c == base);

    // NVS keys: unique and at most 15 characters.
    for (size_t i = 0; i < FIELD_COUNT; i++) {
        CHECK(strlen(FIELDS[i].key) <= 15);
        for (size_t j = 0; j < i; j++) CHECK(strcmp(FIELDS[i].key, FIELDS[j].key));
    }
    const struct { const char *json, *error; } CASES[] = {
        {R"({"general":{"name":"Café"}})", ""},
        {R"({"general":{"name":""}})", "general.name"},
        {R"({"general":{"name":"0123456789012345678901234567890123"}})", "general.name"},
        {R"({"general":{"name":"a\u0000b"}})", "general.name"},
        {R"({"general":{"name":"a\nb"}})", "general.name"},
        {R"({"general":{"name":5}})", "general.name"},
        {R"({"general":{"dunno":1}})", "general.dunno"},
        {R"({"dunno":{"name":1}})", "dunno.name"},
        {R"({"network":7})", "network"},
        {R"({"network":{"password":"short"}})", "network.password"},
        {R"({"network":{"password":""}})", ""},
        {R"({"network":{"hostname":"With-Capitals"}})", "network.hostname"},
        {R"({"network":{"hostname":"-a"}})", "network.hostname"},
        {R"({"network":{"static_ip":true}})", "network.ip"},
        {R"({"network":{"static_ip":true,"ip":"192.168.1.60","gateway":"192.168.1.1"}})", ""},
        {R"({"network":{"ip":"192.168.1.256"}})", "network.ip"},
        {R"({"network":{"ip":"1.2.3"}})", "network.ip"},
        {R"({"assistant":{"address":""}})", ""},
        {R"({"assistant":{"address":"http://ha.home"}})", "assistant.address"},
        {R"({"assistant":{"address":"https://ha.home:8123"}})", ""},
        {R"({"assistant":{"address":"https://ha.home/path"}})", "assistant.address"},
        {R"({"assistant":{"address":"https://u@evil.example"}})", "assistant.address"},
        {R"({"mqtt":{"enabled":true}})", "mqtt.address"},
        {R"({"mqtt":{"port":0}})", "mqtt.port"},
        {R"({"mqtt":{"port":70000}})", "mqtt.port"},
        {R"({"mqtt":{"prefix":"a/#"}})", "mqtt.prefix"},
        {R"({"audio":{"volume":101}})", "audio.volume"},
        {R"({"audio":{"volume":-1}})", "audio.volume"},
        {R"({"audio":{"volume":"5"}})", "audio.volume"},
        {R"({"audio":{"volume":50.5}})", "audio.volume"},
        {R"({"light":{"night_from":"24:00"}})", "light.night_from"},
        {R"({"light":{"night_from":"7:00"}})", "light.night_from"},
        {R"({"button":{"short":"stop"}})", ""},
        {R"({"button":{"short":"stop|"}})", "button.short"},
        {R"({"button":{"short":""}})", "button.short"},
        {R"({"access":{"password":"x","current_password":"y"}})", ""},
    };
    for (const auto& k : CASES) {
        Config x = base;
        const std::string e = apply(x, k.json);
        CHECK(e == k.error);
        if (e != k.error) printf("   %s -> \"%s\"\n", k.json, e.c_str());
    }
    // Secrets do not get out.
    strcpy(base.wifi_password, "topsecret");
    strcpy(base.mqtt_password, "hidden");
    JsonDocument d;
    config_to_json(base, d.to<JsonObject>());
    t.clear();
    serializeJson(d, t);
    CHECK(t.find("topsecret") == t.npos && t.find("hidden") == t.npos);
    CHECK(d["network"]["password"]["set"] == true);

    CHECK(in_time_range(23 * 60, "22:30", "07:00") && in_time_range(60, "22:30", "07:00") && !in_time_range(7 * 60, "22:30", "07:00"));
    CHECK(in_time_range(600, "09:00", "18:00") && !in_time_range(1200, "09:00", "18:00") && !in_time_range(600, "10:00", "10:00"));
}

static void test_link() {
    // Fake Home Assistant: sends at most what it was promised; the memory must never overflow.
    constexpr size_t CAPACITY = 16001;
    Credit c;
    size_t filled = 0, from_ha = 0, in_transit = 0, played = 0;
    for (int round = 0; round < 20000; round++) {
        from_ha += c.to_send(CAPACITY - filled);
        const size_t sending = std::min<size_t>(from_ha, round % 3 ? 1280 : 0);
        from_ha -= sending;
        in_transit += sending;
        const size_t arriving = std::min<size_t>(in_transit, (round * 7919) % 3000 & ~1u);
        in_transit -= arriving;
        filled += arriving;
        c.arrived(arriving);
        CHECK(filled <= CAPACITY);
        const size_t play = std::min<size_t>(filled, 640);
        filled -= play;
        played += play;
    }
    CHECK(played > 20000ul * 640 * 9 / 10); // the stream does not get stuck

    for (int f = 0; f < 40; f++)
        for (uint32_t random : {0u, 12345u, 0xffffffffu}) {
            const uint32_t ms = reconnect_wait_ms(f, random);
            CHECK(ms >= 1000 && ms <= 120000);
        }
    Address a;
    CHECK(parse_address("https://home.example.org", a) && a.port == 443 && !strcmp(a.host, "home.example.org"));
    CHECK(parse_address("https://home:8123", a) && a.port == 8123 && !strcmp(a.host, "home"));
    CHECK(!parse_address("", a) && !parse_address("http://home", a) && !parse_address("https://", a) && !parse_address("https://home:0", a));
}

// Power of the tone at `hz` and of the rest, in dB relative to full scale.
static void measure(const std::vector<int16_t>& x, double hz, double& tone, double& rest) {
    const size_t skip = 200, n = 44100; // exactly one second: whole periods, the measurement does not pollute itself
    double a = 0, b = 0, tot = 0;
    for (size_t i = 0; i < n; i++) {
        const double v = x[2 * (i + skip)] / 32768.0, f = 2 * M_PI * hz * i / 44100;
        a += v * cos(f), b += v * sin(f), tot += v * v;
    }
    const double p = 2 * (a * a + b * b) / n / n;
    tone = 10 * log10(p + 1e-20);
    rest = 10 * log10(fabs(tot / n - p) + 1e-20);
}

static void test_resample() {
    for (double hz : {441.0, 1000.0, 10000.0, 15000.0, 23000.0}) {
        Resampler r;
        std::vector<int16_t> output;
        size_t i = 0;
        for (size_t chunk = 1; output.size() < 2 * 44400; chunk = chunk % 256 + 37) {
            std::vector<int16_t> in(2 * r.needed(chunk));
            for (size_t k = 0; k < in.size() / 2; k++, i++) {
                in[2 * k] = lround(16000 * sin(2 * M_PI * hz * i / 48000));
                in[2 * k + 1] = 0;
            }
            std::vector<int16_t> out(2 * chunk);
            r.produce(in.data(), out.data(), chunk);
            output.insert(output.end(), out.begin(), out.end());
        }
        CHECK(std::abs(static_cast<double>(i) / (output.size() / 2) - 48000.0 / 44100) < 1e-4);
        double tone, rest;
        measure(output, hz, tone, rest);
        printf("  tone %5.0f Hz: %6.1f dB, rest %6.1f dB\n", hz, tone, rest);
        if (hz < 16000) CHECK(fabs(tone - 20 * log10(16000 / 32768.0 / sqrt(2))) < 1.0 && rest < -75);
        else CHECK(tone < -25 && rest < -45); // folds back to 21.1 kHz, attenuated and out of the audible range
        bool right_silent = true;
        for (size_t k = 1; k < output.size(); k += 2) right_silent &= output[k] == 0;
        CHECK(right_silent);
    }
}

int main() {
    test_config();
    test_link();
    test_network_dialogue();
    test_button();
    test_resample();
    printf("%d checks, %d errors\n", s_checks, s_errors);
    return s_errors != 0;
}
