#include <atomic>
#include <cstring>

#include "esp_timer.h"
#include "esp_wifi.h"
#include "portale.h"
#include "sistema.h"

namespace {
struct Rete {
    char ssid[33];
    int8_t rssi;
    bool protetta;
};
constexpr size_t MASSIMO = 20;
constexpr int64_t VECCHIA_US = 20 * 1000000LL;
Rete* s_reti; // esiste solo dopo la prima ricerca
size_t s_quante;
int64_t s_quando;
std::atomic<bool> s_in_corso{false};

SemaphoreHandle_t blocco() {
    static StaticSemaphore_t memoria;
    static SemaphoreHandle_t m = xSemaphoreCreateMutexStatic(&memoria);
    return m;
}

void aggiungi(const wifi_ap_record_t& r) {
    const char* nome = reinterpret_cast<const char*>(r.ssid);
    if (!nome[0]) return;
    for (size_t i = 0; i < s_quante; i++)
        if (!strcmp(s_reti[i].ssid, nome)) return; // già presente con segnale migliore: arrivano in ordine di segnale
    if (s_quante == MASSIMO) return;
    Rete& n = s_reti[s_quante++];
    strlcpy(n.ssid, nome, sizeof n.ssid);
    n.rssi = r.rssi;
    n.protetta = r.authmode != WIFI_AUTH_OPEN;
}
} // namespace

bool reti_ricerca_in_corso() { return s_in_corso; }

void reti_ricerca_finita() {
    Blocco b(blocco());
    if (!s_reti) s_reti = static_cast<Rete*>(calloc(MASSIMO, sizeof(Rete)));
    if (s_reti) {
        s_quante = 0;
        wifi_ap_record_t r;
        while (esp_wifi_scan_get_ap_record(&r) == ESP_OK) aggiungi(r);
    }
    esp_wifi_clear_ap_list();
    s_quando = esp_timer_get_time();
    s_in_corso = false;
}

void rete_metti_json_reti(JsonObject uscita) {
    Blocco b(blocco());
    if (!s_in_corso && (!s_quando || esp_timer_get_time() - s_quando > VECCHIA_US)) {
        s_in_corso = true;
        wifi_scan_config_t c{};
        c.scan_time.active.min = 60;
        c.scan_time.active.max = 120;
        c.home_chan_dwell_time = 60; // tra un canale e l'altro torna da chi è collegato al portale
        if (esp_wifi_scan_start(&c, false) != ESP_OK) {
            s_in_corso = false; // sta tentando un collegamento: la pagina richiede tra poco
            uscita["in_corso"] = true;
            uscita["reti"].to<JsonArray>();
            return;
        }
    }
    uscita["in_corso"] = s_in_corso.load();
    JsonArray reti = uscita["reti"].to<JsonArray>();
    for (size_t i = 0; i < s_quante; i++) {
        JsonObject r = reti.add<JsonObject>();
        r["ssid"] = s_reti[i].ssid;
        r["rssi"] = s_reti[i].rssi;
        r["protetta"] = s_reti[i].protetta;
    }
}
