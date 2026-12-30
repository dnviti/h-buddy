// Wi-Fi: gli eventi segnano solo che cosa è successo, le decisioni sono tutte in rete_ciclo().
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
#include "portale.h"
#include "sistema.h"

static const char* TAG = "rete";

namespace {
constexpr int64_t S = 1000000;
constexpr int64_t ATTESA_IP = 20 * S;
constexpr int64_t PORTALE_DI_RISERVA = 300 * S; // senza rete da 5 minuti: si riaccende il punto di accesso
constexpr int64_t PORTALE_CODA = 60 * S;        // dopo il collegamento, se nessuno lo usa
constexpr int64_t PORTALE_CODA_MAX = 900 * S;

esp_netif_t *s_casa, *s_punto;
std::atomic<bool> s_associata{false}, s_con_ip{false}, s_config_nuova{false}, s_ricerca_finita{false};
std::atomic<int> s_motivo{0}; // motivo dell'ultima caduta non ancora trattata
std::atomic<uint32_t> s_ip{0};
std::atomic<int> s_ospiti{0};
std::atomic<const char*> s_errore{nullptr};
std::atomic<bool> s_portale{false};

// solo del compito «sistema»
bool s_tenta = false; // connect chiamato, esito non ancora arrivato
int s_falliti = 0;
int64_t s_prossimo = 0, s_associata_da = 0, s_senza_rete_da = 0, s_con_rete_da = 0;
struct Applicata {
    char ssid[33], password[65], nome_host[33], nome[33];
    bool ip_fisso;
    char ip[16], maschera[16], gateway[16], dns[16];
    bool operator==(const Applicata&) const = default;
} s_applicata;

const char* errore_da_motivo(int m) {
    switch (m) {
    case WIFI_REASON_4WAY_HANDSHAKE_TIMEOUT:
    case WIFI_REASON_HANDSHAKE_TIMEOUT:
    case WIFI_REASON_MIC_FAILURE:
    case WIFI_REASON_AUTH_FAIL: return "password";
    case WIFI_REASON_NO_AP_FOUND:
    case WIFI_REASON_NO_AP_FOUND_W_COMPATIBLE_SECURITY:
    case WIFI_REASON_NO_AP_FOUND_IN_AUTHMODE_THRESHOLD: return "non_trovata";
    default: return nullptr; // caduta passeggera
    }
}

void su_evento(void*, esp_event_base_t base, int32_t id, void* dati) {
    if (base == IP_EVENT) {
        if (id == IP_EVENT_STA_GOT_IP) {
            s_ip = static_cast<ip_event_got_ip_t*>(dati)->ip_info.ip.addr;
            s_con_ip = true;
        } else if (id == IP_EVENT_STA_LOST_IP) s_con_ip = false;
        return;
    }
    if (base == EVENTI_ALTO) {
        s_config_nuova = true;
        return;
    }
    switch (id) {
    case WIFI_EVENT_STA_CONNECTED: s_associata = true; break;
    case WIFI_EVENT_STA_DISCONNECTED:
        s_associata = false;
        s_con_ip = false;
        s_motivo = static_cast<wifi_event_sta_disconnected_t*>(dati)->reason;
        break;
    case WIFI_EVENT_SCAN_DONE: s_ricerca_finita = true; break;
    case WIFI_EVENT_AP_STACONNECTED: s_ospiti++; break;
    case WIFI_EVENT_AP_STADISCONNECTED: s_ospiti--; break;
    default: break;
    }
}

// Durante il dialogo la radio resta sveglia; a riposo dorme tra un segnale e l'altro del router.
void su_stato(void*, esp_event_base_t, int32_t, void* dati) {
    const Stato s = *static_cast<Stato*>(dati);
    const bool sveglia = s == Stato::Ascolto || s == Stato::Pensa || s == Stato::Parla || s == Stato::Aggiornamento;
    esp_wifi_set_ps(sveglia ? WIFI_PS_NONE : WIFI_PS_MIN_MODEM);
}

void copia_config(Applicata& a) {
    a = Applicata{};
    con_config([&](const Config& c) {
        strcpy(a.ssid, c.ssid);
        strcpy(a.password, c.wifi_password);
        strcpy(a.nome_host, c.nome_host);
        strcpy(a.nome, c.nome);
        a.ip_fisso = c.ip_fisso;
        strcpy(a.ip, c.ip);
        strcpy(a.maschera, c.maschera);
        strcpy(a.gateway, c.gateway);
        strcpy(a.dns, c.dns);
        return 0;
    });
}

void imposta_indirizzo(const Applicata& a) {
    esp_netif_dhcpc_stop(s_casa);
    esp_netif_ip_info_t ip{};
    if (!a.ip_fisso) {
        esp_netif_set_ip_info(s_casa, &ip);
        esp_netif_dhcpc_start(s_casa);
        return;
    }
    ip.ip.addr = esp_ip4addr_aton(a.ip);
    ip.netmask.addr = esp_ip4addr_aton(a.maschera);
    ip.gw.addr = esp_ip4addr_aton(a.gateway);
    esp_netif_set_ip_info(s_casa, &ip);
    esp_netif_dns_info_t dns{};
    dns.ip.type = ESP_IPADDR_TYPE_V4;
    dns.ip.u_addr.ip4.addr = a.dns[0] ? esp_ip4addr_aton(a.dns) : ip.gw.addr;
    esp_netif_set_dns_info(s_casa, ESP_NETIF_DNS_MAIN, &dns);
}

void applica_config(int64_t adesso) {
    static Applicata nuova;
    copia_config(nuova);
    if (nuova == s_applicata) return;
    mdns_hostname_set(nuova.nome_host);
    mdns_instance_name_set(nuova.nome);
    esp_netif_set_hostname(s_casa, nuova.nome_host);
    Applicata soli_nomi = s_applicata;
    strcpy(soli_nomi.nome, nuova.nome);
    const bool cambia_rete = !(soli_nomi == nuova);
    s_applicata = nuova;
    if (!cambia_rete) return;

    esp_wifi_disconnect();
    if (!nuova.ssid[0]) return;
    wifi_config_t c{};
    strncpy(reinterpret_cast<char*>(c.sta.ssid), nuova.ssid, sizeof c.sta.ssid);
    strncpy(reinterpret_cast<char*>(c.sta.password), nuova.password, sizeof c.sta.password);
    c.sta.scan_method = WIFI_ALL_CHANNEL_SCAN; // con più ripetitori sceglie il segnale migliore
    c.sta.sort_method = WIFI_CONNECT_AP_BY_SIGNAL;
    c.sta.threshold.authmode = nuova.password[0] ? WIFI_AUTH_WPA2_PSK : WIFI_AUTH_OPEN;
    c.sta.sae_pwe_h2e = WPA3_SAE_PWE_BOTH;
    c.sta.pmf_cfg.capable = true;
    const esp_err_t e = esp_wifi_set_config(WIFI_IF_STA, &c);
    if (e != ESP_OK) ESP_LOGE(TAG, "impostazione Wi-Fi: %s", esp_err_to_name(e));
    imposta_indirizzo(nuova);
    s_errore = nullptr;
    s_motivo = 0;
    s_tenta = false;
    s_falliti = 0;
    s_prossimo = adesso + S / 2;
    ESP_LOGI(TAG, "rete di casa: «%s»%s", nuova.ssid, nuova.ip_fisso ? ", indirizzo fisso" : "");
}

void portale_accendi() {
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
    esp_netif_dhcps_stop(s_punto);
    esp_netif_dhcps_option(s_punto, ESP_NETIF_OP_SET, ESP_NETIF_CAPTIVEPORTAL_URI, uri, strlen(uri));
    esp_netif_dhcps_start(s_punto);
    portale_dns_avvia();
    s_portale = true;
    ESP_LOGI(TAG, "punto di accesso «%s» acceso, pagina http://192.168.4.1 (%s)", reinterpret_cast<char*>(c.ap.ssid), esp_err_to_name(e));
}

void portale_spegni() {
    portale_dns_ferma();
    esp_wifi_set_mode(WIFI_MODE_STA);
    s_ospiti = 0;
    s_portale = false;
    ESP_LOGI(TAG, "punto di accesso spento");
}

int64_t attesa_dopo_fallimento() {
    // Con qualcuno sul portale i tentativi sono rari: ognuno lo scollega per un momento.
    if (s_portale && s_ospiti > 0) return s_falliti < 2 ? 3 * S : 60 * S;
    const int64_t base = std::min<int64_t>(60, 1LL << std::min(s_falliti, 6)) * S;
    return base / 2 + esp_random() % (base / 2 + 1);
}

void tratta_caduta(int motivo, int64_t adesso) {
    const bool era_nostra = motivo == WIFI_REASON_ASSOC_LEAVE;
    s_tenta = false;
    if (era_nostra) return;
    s_falliti++;
    if (const char* e = errore_da_motivo(motivo)) s_errore = e;
    s_prossimo = adesso + attesa_dopo_fallimento();
    ESP_LOGW(TAG, "Wi-Fi caduto o rifiutato: motivo %d, tentativo %d, riprovo tra %d ms", motivo, s_falliti,
             static_cast<int>((s_prossimo - adesso) / 1000));
}

void segui_portale(int64_t adesso) {
    if (!s_portale) {
        if (!accesso_impostato() || !s_applicata.ssid[0] || (s_senza_rete_da && adesso - s_senza_rete_da > PORTALE_DI_RISERVA)) portale_accendi();
        return;
    }
    if (!s_con_rete_da || !accesso_impostato()) return;
    const int64_t da = adesso - s_con_rete_da;
    if ((da > PORTALE_CODA && s_ospiti <= 0) || da > PORTALE_CODA_MAX) portale_spegni();
}
} // namespace

void rete_ciclo() {
    const int64_t adesso = esp_timer_get_time();
    if (s_ricerca_finita.exchange(false)) reti_ricerca_finita();
    if (s_config_nuova.exchange(false)) applica_config(adesso);
    if (const int m = s_motivo.exchange(0)) tratta_caduta(m, adesso);

    if (s_con_ip) {
        if (!s_con_rete_da) {
            s_con_rete_da = adesso;
            s_senza_rete_da = s_associata_da = 0;
            s_falliti = 0;
            s_tenta = false;
            s_errore = nullptr;
            const DatiRete d = rete_dati();
            ESP_LOGI(TAG, "collegato: http://%s (http://%s.local), segnale %d dBm", d.ip, d.nome_host, d.rssi);
        }
    } else {
        s_con_rete_da = 0;
        if (!s_senza_rete_da) s_senza_rete_da = adesso;
        if (s_associata) {
            if (!s_associata_da) s_associata_da = adesso;
            if (adesso - s_associata_da > ATTESA_IP) {
                ESP_LOGW(TAG, "il router non dà un indirizzo");
                s_errore = "indirizzo";
                s_associata_da = 0;
                s_tenta = false;
                s_falliti++;
                s_prossimo = adesso + attesa_dopo_fallimento();
                esp_wifi_disconnect();
            }
        } else {
            s_associata_da = 0;
            if (s_applicata.ssid[0] && !s_tenta && adesso >= s_prossimo && !reti_ricerca_in_corso()) {
                const esp_err_t e = esp_wifi_connect();
                s_tenta = e == ESP_OK;
                if (e != ESP_OK) s_prossimo = adesso + 2 * S;
            }
        }
    }
    segui_portale(adesso);

    const bool configurazione = !accesso_impostato() || !s_applicata.ssid[0] || (s_portale && !s_con_ip && stato_attuale() == Stato::Configurazione);
    const Stato stato = stato_attuale();
    if (configurazione && (stato == Stato::Avvio || stato == Stato::SenzaRete)) stato_imposta(Stato::Configurazione);
    // Da qui in poi lo stato lo tiene «voce»: appena l'assistente è pronto passa a Riposo.
    if (!configurazione && (stato == Stato::Configurazione || stato == Stato::Avvio)) stato_imposta(Stato::SenzaRete);
}

DatiRete rete_dati() {
    DatiRete d{};
    d.collegata = s_con_ip;
    d.portale = s_portale;
    d.errore = s_errore;
    con_config([&](const Config& c) {
        strcpy(d.ssid, c.ssid);
        strcpy(d.nome_host, c.nome_host);
        return 0;
    });
    const esp_ip4_addr_t ip{d.collegata ? s_ip.load() : 0};
    if (d.collegata) esp_ip4addr_ntoa(&ip, d.ip, sizeof d.ip);
    int segnale = 0;
    if (d.collegata && esp_wifi_sta_get_rssi(&segnale) == ESP_OK) d.rssi = segnale;
    uint8_t m[6];
    esp_read_mac(m, ESP_MAC_WIFI_STA);
    snprintf(d.mac, sizeof d.mac, "%02X:%02X:%02X:%02X:%02X:%02X", m[0], m[1], m[2], m[3], m[4], m[5]);
    return d;
}

esp_err_t rete_avvia() {
    ESP_ERROR_CHECK(esp_netif_init());
    s_casa = esp_netif_create_default_wifi_sta();
    s_punto = esp_netif_create_default_wifi_ap();
    const wifi_init_config_t c = WIFI_INIT_CONFIG_DEFAULT();
    ESP_ERROR_CHECK(esp_wifi_init(&c));
    ESP_ERROR_CHECK(esp_wifi_set_storage(WIFI_STORAGE_RAM));
    ESP_ERROR_CHECK(esp_event_handler_register(WIFI_EVENT, ESP_EVENT_ANY_ID, su_evento, nullptr));
    ESP_ERROR_CHECK(esp_event_handler_register(IP_EVENT, ESP_EVENT_ANY_ID, su_evento, nullptr));
    ESP_ERROR_CHECK(esp_event_handler_register(EVENTI_ALTO, static_cast<int32_t>(EventoAlto::Configurazione), su_evento, nullptr));
    ESP_ERROR_CHECK(esp_event_handler_register(EVENTI_ALTO, static_cast<int32_t>(EventoAlto::Stato), su_stato, nullptr));
    ESP_ERROR_CHECK(esp_wifi_set_mode(WIFI_MODE_STA));
    ESP_ERROR_CHECK(esp_wifi_start());
    esp_wifi_set_country_code("IT", true);
    esp_wifi_set_ps(WIFI_PS_MIN_MODEM);

    esp_err_t e = mdns_init();
    const DatiRete io = rete_dati();
    if (e == ESP_OK) e = mdns_hostname_set(io.nome_host); // serve prima del servizio
    if (e == ESP_OK) {
        mdns_txt_item_t testo[] = {{"tipo", "altoparlante"}, {"versione", sistema_versione()}};
        e = mdns_service_add(nullptr, "_http", "_tcp", 80, testo, 2);
    }
    if (e != ESP_OK) ESP_LOGE(TAG, "mDNS: %s", esp_err_to_name(e));
    s_config_nuova = true;
    return ESP_OK;
}
