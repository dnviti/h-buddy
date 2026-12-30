// Wi-Fi: the events only record what happened, all decisions are in network_loop().
#include <algorithm>
#include <atomic>
#include <cstring>

#include "esp_log.h"
#include "esp_mac.h"
#include "esp_netif.h"
#include "esp_random.h"
#include "esp_timer.h"
#include "esp_wifi.h"
#include "mdns.h"
#include "portal.h"
#include "system.h"

static const char* TAG = "network";

namespace {
constexpr int64_t S = 1000000;
constexpr int64_t IP_TIMEOUT = 20 * S;
constexpr int64_t FALLBACK_PORTAL = 300 * S; // offline for 5 minutes: the access point comes back on
constexpr int64_t PORTAL_LINGER = 60 * S;    // after the connection, if nobody is using it
constexpr int64_t PORTAL_LINGER_MAX = 900 * S;

esp_netif_t *s_home, *s_ap;
std::atomic<bool> s_associated{false}, s_has_ip{false}, s_new_config{false}, s_scan_done{false};
std::atomic<int> s_reason{0}; // reason of the last drop not yet handled
std::atomic<uint32_t> s_ip{0};
std::atomic<int> s_guests{0};
std::atomic<const char*> s_error{nullptr};
std::atomic<bool> s_portal{false};

// only the "system" task
bool s_trying = false; // connect called, result not yet arrived
int s_failures = 0;
int64_t s_next_attempt = 0, s_associated_since = 0, s_offline_since = 0, s_online_since = 0;
struct Applied {
    char ssid[33], password[65], hostname[33], name[33];
    bool static_ip;
    char ip[16], netmask[16], gateway[16], dns[16];
    bool operator==(const Applied&) const = default;
} s_applied;

const char* error_from_reason(int m) {
    switch (m) {
    case WIFI_REASON_4WAY_HANDSHAKE_TIMEOUT:
    case WIFI_REASON_HANDSHAKE_TIMEOUT:
    case WIFI_REASON_MIC_FAILURE:
    case WIFI_REASON_AUTH_FAIL: return "password";
    case WIFI_REASON_NO_AP_FOUND:
    case WIFI_REASON_NO_AP_FOUND_W_COMPATIBLE_SECURITY:
    case WIFI_REASON_NO_AP_FOUND_IN_AUTHMODE_THRESHOLD: return "not_found";
    default: return nullptr; // passing drop
    }
}

void on_event(void*, esp_event_base_t base, int32_t id, void* data) {
    if (base == IP_EVENT) {
        if (id == IP_EVENT_STA_GOT_IP) {
            s_ip = static_cast<ip_event_got_ip_t*>(data)->ip_info.ip.addr;
            s_has_ip = true;
        } else if (id == IP_EVENT_STA_LOST_IP) s_has_ip = false;
        return;
    }
    if (base == HB_EVENTS) {
        s_new_config = true;
        return;
    }
    switch (id) {
    case WIFI_EVENT_STA_CONNECTED: s_associated = true; break;
    case WIFI_EVENT_STA_DISCONNECTED:
        s_associated = false;
        s_has_ip = false;
        s_reason = static_cast<wifi_event_sta_disconnected_t*>(data)->reason;
        break;
    case WIFI_EVENT_SCAN_DONE: s_scan_done = true; break;
    case WIFI_EVENT_AP_STACONNECTED: s_guests++; break;
    case WIFI_EVENT_AP_STADISCONNECTED: s_guests--; break;
    default: break;
    }
}

// During the dialogue the radio stays awake; when idle it sleeps between one router beacon and the next.
void on_state(void*, esp_event_base_t, int32_t, void* data) {
    const State s = *static_cast<State*>(data);
    const bool awake = s == State::Listening || s == State::Thinking || s == State::Speaking || s == State::Updating;
    esp_wifi_set_ps(awake ? WIFI_PS_NONE : WIFI_PS_MIN_MODEM);
}

void copy_config(Applied& a) {
    a = Applied{};
    with_config([&](const Config& c) {
        strcpy(a.ssid, c.ssid);
        strcpy(a.password, c.wifi_password);
        strcpy(a.hostname, c.hostname);
        strcpy(a.name, c.name);
        a.static_ip = c.static_ip;
        strcpy(a.ip, c.ip);
        strcpy(a.netmask, c.netmask);
        strcpy(a.gateway, c.gateway);
        strcpy(a.dns, c.dns);
        return 0;
    });
}

void set_address(const Applied& a) {
    esp_netif_dhcpc_stop(s_home);
    esp_netif_ip_info_t ip{};
    if (!a.static_ip) {
        esp_netif_set_ip_info(s_home, &ip);
        esp_netif_dhcpc_start(s_home);
        return;
    }
    ip.ip.addr = esp_ip4addr_aton(a.ip);
    ip.netmask.addr = esp_ip4addr_aton(a.netmask);
    ip.gw.addr = esp_ip4addr_aton(a.gateway);
    esp_netif_set_ip_info(s_home, &ip);
    esp_netif_dns_info_t dns{};
    dns.ip.type = ESP_IPADDR_TYPE_V4;
    dns.ip.u_addr.ip4.addr = a.dns[0] ? esp_ip4addr_aton(a.dns) : ip.gw.addr;
    esp_netif_set_dns_info(s_home, ESP_NETIF_DNS_MAIN, &dns);
}

void apply_config(int64_t now) {
    static Applied next;
    copy_config(next);
    if (next == s_applied) return;
    mdns_hostname_set(next.hostname);
    mdns_instance_name_set(next.name);
    esp_netif_set_hostname(s_home, next.hostname);
    Applied names_only = s_applied;
    strcpy(names_only.name, next.name);
    const bool network_changes = !(names_only == next);
    s_applied = next;
    if (!network_changes) return;

    esp_wifi_disconnect();
    if (!next.ssid[0]) return;
    wifi_config_t c{};
    strncpy(reinterpret_cast<char*>(c.sta.ssid), next.ssid, sizeof c.sta.ssid);
    strncpy(reinterpret_cast<char*>(c.sta.password), next.password, sizeof c.sta.password);
    c.sta.scan_method = WIFI_ALL_CHANNEL_SCAN; // with several repeaters it chooses the best signal
    c.sta.sort_method = WIFI_CONNECT_AP_BY_SIGNAL;
    c.sta.threshold.authmode = next.password[0] ? WIFI_AUTH_WPA2_PSK : WIFI_AUTH_OPEN;
    c.sta.sae_pwe_h2e = WPA3_SAE_PWE_BOTH;
    c.sta.pmf_cfg.capable = true;
    const esp_err_t e = esp_wifi_set_config(WIFI_IF_STA, &c);
    if (e != ESP_OK) ESP_LOGE(TAG, "Wi-Fi settings: %s", esp_err_to_name(e));
    set_address(next);
    s_error = nullptr;
    s_reason = 0;
    s_trying = false;
    s_failures = 0;
    s_next_attempt = now + S / 2;
    ESP_LOGI(TAG, "home network: '%s'%s", next.ssid, next.static_ip ? ", static address" : "");
}

void portal_on() {
    wifi_config_t c{};
    uint8_t mac[6];
    esp_read_mac(mac, ESP_MAC_WIFI_STA);
    c.ap.ssid_len = snprintf(reinterpret_cast<char*>(c.ap.ssid), sizeof c.ap.ssid, "H-Buddy-%02X%02X", mac[4], mac[5]);
    c.ap.channel = 1;
    c.ap.max_connection = 3;
    c.ap.authmode = WIFI_AUTH_OPEN;
    c.ap.beacon_interval = 100;
    esp_wifi_set_mode(WIFI_MODE_APSTA);
    const esp_err_t e = esp_wifi_set_config(WIFI_IF_AP, &c);
    static char uri[] = "http://192.168.4.1/";
    esp_netif_dhcps_stop(s_ap);
    esp_netif_dhcps_option(s_ap, ESP_NETIF_OP_SET, ESP_NETIF_CAPTIVEPORTAL_URI, uri, strlen(uri));
    esp_netif_dhcps_start(s_ap);
    portal_dns_start();
    s_portal = true;
    ESP_LOGI(TAG, "access point '%s' on, page http://192.168.4.1 (%s)", reinterpret_cast<char*>(c.ap.ssid), esp_err_to_name(e));
}

void portal_off() {
    portal_dns_stop();
    esp_wifi_set_mode(WIFI_MODE_STA);
    s_guests = 0;
    s_portal = false;
    ESP_LOGI(TAG, "access point off");
}

int64_t wait_after_failure() {
    // With someone on the portal attempts are rare: each one disconnects them for a moment.
    if (s_portal && s_guests > 0) return s_failures < 2 ? 3 * S : 60 * S;
    const int64_t base = std::min<int64_t>(60, 1LL << std::min(s_failures, 6)) * S;
    return base / 2 + esp_random() % (base / 2 + 1);
}

void handle_drop(int reason, int64_t now) {
    const bool was_ours = reason == WIFI_REASON_ASSOC_LEAVE;
    s_trying = false;
    if (was_ours) return;
    s_failures++;
    if (const char* e = error_from_reason(reason)) s_error = e;
    s_next_attempt = now + wait_after_failure();
    ESP_LOGW(TAG, "Wi-Fi dropped or refused: reason %d, attempt %d, trying again in %d ms", reason, s_failures,
             static_cast<int>((s_next_attempt - now) / 1000));
}

void follow_portal(int64_t now) {
    if (!s_portal) {
        if (!access_is_set() || !s_applied.ssid[0] || (s_offline_since && now - s_offline_since > FALLBACK_PORTAL)) portal_on();
        return;
    }
    if (!s_online_since || !access_is_set()) return;
    const int64_t elapsed = now - s_online_since;
    if ((elapsed > PORTAL_LINGER && s_guests <= 0) || elapsed > PORTAL_LINGER_MAX) portal_off();
}
} // namespace

void network_loop() {
    const int64_t now = esp_timer_get_time();
    if (s_scan_done.exchange(false)) network_scan_done();
    if (s_new_config.exchange(false)) apply_config(now);
    if (const int m = s_reason.exchange(0)) handle_drop(m, now);

    if (s_has_ip) {
        if (!s_online_since) {
            s_online_since = now;
            s_offline_since = s_associated_since = 0;
            s_failures = 0;
            s_trying = false;
            s_error = nullptr;
            const NetworkData d = network_data();
            ESP_LOGI(TAG, "connected: http://%s (http://%s.local), signal %d dBm", d.ip, d.hostname, d.rssi);
        }
    } else {
        s_online_since = 0;
        if (!s_offline_since) s_offline_since = now;
        if (s_associated) {
            if (!s_associated_since) s_associated_since = now;
            if (now - s_associated_since > IP_TIMEOUT) {
                ESP_LOGW(TAG, "the router does not give an address");
                s_error = "address";
                s_associated_since = 0;
                s_trying = false;
                s_failures++;
                s_next_attempt = now + wait_after_failure();
                esp_wifi_disconnect();
            }
        } else {
            s_associated_since = 0;
            if (s_applied.ssid[0] && !s_trying && now >= s_next_attempt && !network_scan_in_progress()) {
                const esp_err_t e = esp_wifi_connect();
                s_trying = e == ESP_OK;
                if (e != ESP_OK) s_next_attempt = now + 2 * S;
            }
        }
    }
    follow_portal(now);

    const bool setup = !access_is_set() || !s_applied.ssid[0] || (s_portal && !s_has_ip && state_current() == State::Setup);
    const State state = state_current();
    if (setup && (state == State::Boot || state == State::Offline)) state_set(State::Setup);
    // From here on "voice" keeps the state: as soon as the assistant is ready it goes to Idle.
    if (!setup && (state == State::Setup || state == State::Boot)) state_set(State::Offline);
}

NetworkData network_data() {
    NetworkData d{};
    d.connected = s_has_ip;
    d.portal = s_portal;
    d.error = s_error;
    with_config([&](const Config& c) {
        strcpy(d.ssid, c.ssid);
        strcpy(d.hostname, c.hostname);
        return 0;
    });
    const esp_ip4_addr_t ip{d.connected ? s_ip.load() : 0};
    if (d.connected) esp_ip4addr_ntoa(&ip, d.ip, sizeof d.ip);
    int signal = 0;
    if (d.connected && esp_wifi_sta_get_rssi(&signal) == ESP_OK) d.rssi = signal;
    uint8_t m[6];
    esp_read_mac(m, ESP_MAC_WIFI_STA);
    snprintf(d.mac, sizeof d.mac, "%02X:%02X:%02X:%02X:%02X:%02X", m[0], m[1], m[2], m[3], m[4], m[5]);
    return d;
}

esp_err_t network_start() {
    ESP_ERROR_CHECK(esp_netif_init());
    s_home = esp_netif_create_default_wifi_sta();
    s_ap = esp_netif_create_default_wifi_ap();
    const wifi_init_config_t c = WIFI_INIT_CONFIG_DEFAULT();
    ESP_ERROR_CHECK(esp_wifi_init(&c));
    ESP_ERROR_CHECK(esp_wifi_set_storage(WIFI_STORAGE_RAM));
    ESP_ERROR_CHECK(esp_event_handler_register(WIFI_EVENT, ESP_EVENT_ANY_ID, on_event, nullptr));
    ESP_ERROR_CHECK(esp_event_handler_register(IP_EVENT, ESP_EVENT_ANY_ID, on_event, nullptr));
    ESP_ERROR_CHECK(esp_event_handler_register(HB_EVENTS, static_cast<int32_t>(HbEvent::Config), on_event, nullptr));
    ESP_ERROR_CHECK(esp_event_handler_register(HB_EVENTS, static_cast<int32_t>(HbEvent::State), on_state, nullptr));
    ESP_ERROR_CHECK(esp_wifi_set_mode(WIFI_MODE_STA));
    ESP_ERROR_CHECK(esp_wifi_start());
    esp_wifi_set_country_code("IT", true);
    esp_wifi_set_ps(WIFI_PS_MIN_MODEM);

    esp_err_t e = mdns_init();
    const NetworkData me = network_data();
    if (e == ESP_OK) e = mdns_hostname_set(me.hostname); // needed before the service
    if (e == ESP_OK) {
        mdns_txt_item_t txt[] = {{"type", "speaker"}, {"version", system_version()}};
        e = mdns_service_add(nullptr, "_http", "_tcp", 80, txt, 2);
    }
    if (e != ESP_OK) ESP_LOGE(TAG, "mDNS: %s", esp_err_to_name(e));
    s_new_config = true;
    return ESP_OK;
}
