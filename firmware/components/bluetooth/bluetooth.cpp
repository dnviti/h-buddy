#include "bluetooth.h"

#include <algorithm>
#include <atomic>
#include <cstdio>
#include <cstring>

#include "common.h"
#include "esp_a2dp_api.h"
#include "esp_a2dp_legacy_api.h"
#include "esp_bt.h"
#include "esp_bt_device.h"
#include "esp_bt_main.h"
#include "esp_gap_bt_api.h"
#include "esp_log.h"
#include "esp_timer.h"
#include "nvs.h"
#include "resample.h"
#include "system.h"

static const char* TAG = "bluetooth";

namespace {
constexpr int64_t S = 1000000;
struct Speaker {
    esp_bd_addr_t address;
    char name[33];
    int8_t rssi;
};
constexpr size_t MAX_COUNT = 12;
enum class Link : uint8_t { No, Trying, Yes };
enum class Stream : uint8_t { Stopped, Requested, Active, Closing };

SemaphoreHandle_t s_lock; // protects what follows
Speaker s_seen[MAX_COUNT];
size_t s_count;
int64_t s_seen_when;
Speaker s_ours; // empty name = none
char s_error[64];

std::atomic<bool> s_scanning{false}, s_to_pair{false};
std::atomic<Link> s_link{Link::No};
std::atomic<Stream> s_stream{Stream::Stopped};
std::atomic<int> s_latency_ms{-1};
Resampler* s_resampler;

void set_error(const char* t) {
    Lock b(s_lock);
    strlcpy(s_error, t, sizeof s_error);
}

// ---------------------------------------------------------------- memory
void save(const Speaker* c) { // nullptr = forget
    nvs_handle_t h;
    if (nvs_open("hb", NVS_READWRITE, &h) != ESP_OK) return;
    if (c) nvs_set_blob(h, "bt_speaker", c, sizeof *c);
    else nvs_erase_key(h, "bt_speaker");
    nvs_commit(h);
    nvs_close(h);
}

void recall() {
    nvs_handle_t h;
    if (nvs_open("hb", NVS_READONLY, &h) != ESP_OK) return;
    size_t n = sizeof s_ours;
    if (nvs_get_blob(h, "bt_speaker", &s_ours, &n) != ESP_OK || n != sizeof s_ours) s_ours = Speaker{};
    s_ours.name[sizeof s_ours.name - 1] = 0;
    nvs_close(h);
}

// ---------------------------------------------------------------- scan and pairing
void seen(const esp_bt_gap_cb_param_t::disc_res_param& r) {
    Speaker c{};
    memcpy(c.address, r.bda, sizeof c.address);
    uint32_t device_class = 0;
    for (int i = 0; i < r.num_prop; i++) {
        const esp_bt_gap_dev_prop_t& p = r.prop[i];
        const auto name = [&](const void* t, size_t n) {
            n = std::min(n, sizeof c.name - 1);
            memcpy(c.name, t, n);
            c.name[n] = 0;
        };
        if (p.type == ESP_BT_GAP_DEV_PROP_COD) device_class = *static_cast<uint32_t*>(p.val);
        else if (p.type == ESP_BT_GAP_DEV_PROP_RSSI) c.rssi = *static_cast<int8_t*>(p.val);
        else if (p.type == ESP_BT_GAP_DEV_PROP_BDNAME) name(p.val, p.len);
        else if (p.type == ESP_BT_GAP_DEV_PROP_EIR && !c.name[0]) {
            uint8_t n = 0;
            auto* eir = static_cast<uint8_t*>(p.val);
            const uint8_t* t = esp_bt_gap_resolve_eir_data(eir, ESP_BT_EIR_TYPE_CMPL_LOCAL_NAME, &n);
            if (!t) t = esp_bt_gap_resolve_eir_data(eir, ESP_BT_EIR_TYPE_SHORT_LOCAL_NAME, &n);
            if (t) name(t, n);
        }
    }
    if (!(esp_bt_gap_get_cod_srvc(device_class) & ESP_BT_COD_SRVC_RENDERING) || !c.name[0]) return; // only speakers and headphones with a name
    Lock b(s_lock);
    for (size_t i = 0; i < s_count; i++)
        if (!memcmp(s_seen[i].address, c.address, sizeof c.address)) {
            s_seen[i] = c;
            return;
        }
    if (s_count < MAX_COUNT) s_seen[s_count++] = c;
}

void on_gap(esp_bt_gap_cb_event_t event, esp_bt_gap_cb_param_t* p) {
    switch (event) {
    case ESP_BT_GAP_DISC_RES_EVT: seen(p->disc_res); break;
    case ESP_BT_GAP_DISC_STATE_CHANGED_EVT:
        if (p->disc_st_chg.state != ESP_BT_GAP_DISCOVERY_STOPPED) break;
        {
            Lock b(s_lock);
            s_seen_when = esp_timer_get_time();
        }
        s_scanning = false;
        break;
    case ESP_BT_GAP_CFM_REQ_EVT: // only the speaker the person has just chosen is accepted
        esp_bt_gap_ssp_confirm_reply(p->cfm_req.bda, s_link == Link::Trying && !memcmp(p->cfm_req.bda, s_ours.address, ESP_BD_ADDR_LEN));
        break;
    case ESP_BT_GAP_AUTH_CMPL_EVT:
        if (p->auth_cmpl.stat != ESP_BT_STATUS_SUCCESS) set_error("The speaker refused the pairing.");
        break;
    default: break;
    }
}

// ---------------------------------------------------------------- music
int32_t supply_music(uint8_t* target, int32_t bytes) {
    if (!target || bytes <= 0) return 0;
    static int16_t input[2 * 288];
    auto* output = reinterpret_cast<int16_t*>(target);
    for (size_t remaining = bytes / 4; remaining;) {
        const size_t n = std::min<size_t>(remaining, 256);
        const size_t needed = s_resampler->needed(n);
        const size_t got = voice_music_pull(input, needed);
        memset(input + 2 * got, 0, (needed - got) * 4);
        s_resampler->produce(input, output, n);
        output += 2 * n;
        remaining -= n;
    }
    return bytes;
}

void on_a2dp(esp_a2d_cb_event_t event, esp_a2d_cb_param_t* p) {
    switch (event) {
    case ESP_A2D_CONNECTION_STATE_EVT:
        if (p->conn_stat.state == ESP_A2D_CONNECTION_STATE_CONNECTED) {
            s_link = Link::Yes;
            set_error("");
            if (s_to_pair.exchange(false)) save(&s_ours);
            ESP_LOGI(TAG, "connected to '%s'", s_ours.name);
        } else if (p->conn_stat.state == ESP_A2D_CONNECTION_STATE_DISCONNECTED) {
            if (s_link == Link::Trying) set_error("The speaker does not answer: switch it on and keep it close.");
            s_link = Link::No;
            s_stream = Stream::Stopped;
            s_latency_ms = -1;
        }
        break;
    case ESP_A2D_AUDIO_STATE_EVT:
        if (p->audio_stat.state == ESP_A2D_AUDIO_STATE_STARTED) s_stream = Stream::Active;
        else if (s_stream != Stream::Requested) s_stream = Stream::Stopped;
        break;
    case ESP_A2D_MEDIA_CTRL_ACK_EVT:
        if (p->media_ctrl_stat.status != ESP_A2D_MEDIA_CTRL_ACK_SUCCESS) s_stream = Stream::Stopped; // "loop" tries again
        else if (p->media_ctrl_stat.cmd == ESP_A2D_MEDIA_CTRL_CHECK_SRC_RDY) esp_a2d_media_ctrl(ESP_A2D_MEDIA_CTRL_START);
        else if (p->media_ctrl_stat.cmd == ESP_A2D_MEDIA_CTRL_SUSPEND) s_stream = Stream::Stopped;
        break;
    case ESP_A2D_REPORT_SNK_DELAY_VALUE_EVT: s_latency_ms = p->a2d_report_delay_value_stat.delay_value / 10; break;
    default: break;
    }
}

void connect() {
    set_error("");
    s_link = Link::Trying;
    if (esp_a2d_source_connect(s_ours.address) != ESP_OK) s_link = Link::No;
}

// Every half second: connects when needed, opens the stream only with music, otherwise leaves the radio free.
void loop(void*) {
    static int64_t next_attempt = 0, used_at = 0;
    static int failures = 0;
    const int64_t now = esp_timer_get_time();
    const bool wanted = with_config([](const Config& c) { return !strcmp(c.music_output, "bluetooth"); });
    const MusicMetrics m = voice_music_metrics();
    const bool playing = m.active && !m.paused;
    if (playing) used_at = now;

    if (s_link == Link::Yes) {
        failures = 0;
        voice_music_output(wanted);
        if (wanted && playing && s_stream == Stream::Stopped) {
            s_stream = Stream::Requested;
            s_resampler->reset();
            esp_a2d_media_ctrl(ESP_A2D_MEDIA_CTRL_CHECK_SRC_RDY);
        } else if (s_stream == Stream::Active && (!wanted || now - used_at > 15 * S)) {
            s_stream = Stream::Closing;
            esp_a2d_media_ctrl(ESP_A2D_MEDIA_CTRL_SUSPEND);
        }
        return;
    }
    voice_music_output(false); // speaker off or far away: the music goes back at once to H-Buddy's own speakers
    if (s_link != Link::No || s_scanning || !wanted || !playing || now < next_attempt) return;
    bool paired;
    {
        Lock b(s_lock);
        paired = s_ours.name[0] != 0;
    }
    if (!paired) return;
    next_attempt = now + std::min(10 << std::min(failures++, 5), 300) * S;
    connect();
}
} // namespace

esp_err_t bluetooth_start() {
    s_lock = xSemaphoreCreateMutex();
    s_resampler = new (std::nothrow) Resampler;
    if (!s_lock || !s_resampler) return ESP_ERR_NO_MEM;
    recall();
    esp_bt_controller_config_t c = BT_CONTROLLER_INIT_CONFIG_DEFAULT();
    esp_err_t e = esp_bt_controller_init(&c);
    if (e == ESP_OK) e = esp_bt_controller_enable(ESP_BT_MODE_CLASSIC_BT);
    esp_bluedroid_config_t b = BT_BLUEDROID_INIT_CONFIG_DEFAULT();
    if (e == ESP_OK) e = esp_bluedroid_init_with_cfg(&b);
    if (e == ESP_OK) e = esp_bluedroid_enable();
    if (e == ESP_OK) e = esp_bt_gap_register_callback(on_gap);
    if (e == ESP_OK) e = esp_a2d_register_callback(on_a2dp);
    if (e == ESP_OK) e = esp_a2d_source_init();
    if (e == ESP_OK) e = esp_a2d_source_register_data_callback(supply_music);
    if (e != ESP_OK) {
        ESP_LOGE(TAG, "not started: %s", esp_err_to_name(e));
        return e;
    }
    esp_bt_io_cap_t capability = ESP_BT_IO_CAP_NONE;
    esp_bt_gap_set_security_param(ESP_BT_SP_IOCAP_MODE, &capability, sizeof capability);
    // Nobody can find us or connect: we are the ones who call the speaker.
    esp_bt_gap_set_scan_mode(ESP_BT_NON_CONNECTABLE, ESP_BT_NON_DISCOVERABLE);
    static esp_timer_handle_t tick;
    esp_timer_create_args_t t{};
    t.name = "bluetooth";
    t.callback = loop;
    e = esp_timer_create(&t, &tick);
    return e == ESP_OK ? esp_timer_start_periodic(tick, S / 2) : e;
}

BluetoothData bluetooth_data() {
    BluetoothData d{};
    d.latency_ms = -1;
    if (!s_lock) return d;
    d.connected = s_link == Link::Yes;
    d.latency_ms = s_latency_ms;
    Lock b(s_lock);
    if (!s_to_pair) strcpy(d.name, s_ours.name);
    strcpy(d.error, s_error);
    return d;
}

void bluetooth_scan(JsonObject output) {
    JsonArray list = output["devices"].to<JsonArray>();
    if (!s_lock) {
        output["in_progress"] = false;
        return;
    }
    Lock b(s_lock);
    if (!s_scanning && s_link != Link::Trying && (!s_seen_when || esp_timer_get_time() - s_seen_when > 30 * S)) {
        s_count = 0;
        s_scanning = esp_bt_gap_start_discovery(ESP_BT_INQ_MODE_GENERAL_INQUIRY, 8, 0) == ESP_OK; // about 10 seconds
    }
    output["in_progress"] = s_scanning.load();
    for (size_t i = 0; i < s_count; i++) {
        const uint8_t* a = s_seen[i].address;
        char id[18];
        snprintf(id, sizeof id, "%02x:%02x:%02x:%02x:%02x:%02x", a[0], a[1], a[2], a[3], a[4], a[5]);
        JsonObject o = list.add<JsonObject>();
        o["id"] = id;
        o["name"] = s_seen[i].name;
        o["rssi"] = s_seen[i].rssi;
    }
}

bool bluetooth_pair(const char* id) {
    unsigned a[6];
    if (!s_lock || s_link != Link::No || sscanf(id, "%x:%x:%x:%x:%x:%x", &a[0], &a[1], &a[2], &a[3], &a[4], &a[5]) != 6) return false;
    {
        Lock b(s_lock);
        const Speaker* chosen = nullptr;
        for (size_t i = 0; i < s_count; i++)
            if (std::equal(a, a + 6, s_seen[i].address)) chosen = &s_seen[i];
        if (!chosen) return false;
        s_ours = *chosen;
    }
    if (s_scanning) esp_bt_gap_cancel_discovery();
    s_to_pair = true;
    connect();
    return true;
}

void bluetooth_forget() {
    if (!s_lock) return;
    Config c = with_config([](const Config& x) { return x; });
    strcpy(c.music_output, "speakers");
    config_save(c);
    esp_bd_addr_t address;
    {
        Lock b(s_lock);
        memcpy(address, s_ours.address, sizeof address);
        s_ours = Speaker{};
        s_error[0] = 0;
    }
    if (s_link != Link::No) esp_a2d_source_disconnect(address);
    esp_bt_gap_remove_bond_device(address);
    save(nullptr);
}
