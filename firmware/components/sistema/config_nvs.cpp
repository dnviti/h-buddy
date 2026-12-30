// Ogni campo ha la sua chiave NVS: un campo nuovo prende il valore predefinito senza migrazioni.
#include <cstring>
#include <memory>

#include "esp_log.h"
#include "esp_mac.h"
#include "nvs.h"
#include "sistema.h"

static const char* TAG = "config";
static constexpr const char* SPAZIO = "alto";
// Da alzare solo quando cambia il significato di un valore già salvato; in quel caso si aggiunge un passo in migra().
static constexpr uint8_t VERSIONE = 2;

SemaphoreHandle_t g_blocco_config;
Config g_config;

static esp_err_t leggi(nvs_handle_t h, const Campo& f, uint8_t* p) {
    switch (f.tipo) {
    case Tipo::SiNo:
    case Tipo::Numero8: {
        uint8_t v;
        const esp_err_t e = nvs_get_u8(h, f.chiave, &v);
        if (e == ESP_OK && v >= f.minimo && v <= f.massimo) *p = v;
        return e;
    }
    case Tipo::Numero16: {
        uint16_t v;
        const esp_err_t e = nvs_get_u16(h, f.chiave, &v);
        if (e == ESP_OK && v >= f.minimo && v <= f.massimo) memcpy(p, &v, sizeof v);
        return e;
    }
    case Tipo::Testo: {
        size_t n = f.massimo;
        return nvs_get_str(h, f.chiave, reinterpret_cast<char*>(p), &n);
    }
    }
    return ESP_ERR_INVALID_ARG;
}

static esp_err_t scrivi(nvs_handle_t h, const Campo& f, const uint8_t* p) {
    if (f.tipo == Tipo::Testo) return nvs_set_str(h, f.chiave, reinterpret_cast<const char*>(p));
    if (f.tipo != Tipo::Numero16) return nvs_set_u8(h, f.chiave, *p);
    uint16_t v;
    memcpy(&v, p, sizeof v);
    return nvs_set_u16(h, f.chiave, v);
}

// 1 -> 2: il prodotto si chiama H-Buddy. Chi non ha scelto un nome prende quello nuovo; togliere la chiave vuol dire «predefinito»,
// così anche un ritorno al firmware vecchio trova il suo.
static esp_err_t rinomina(nvs_handle_t h, const uint8_t mac[6]) {
    for (const char* chiave : {"nome", "nome_host"}) {
        char valore[33];
        size_t n = sizeof valore;
        if (nvs_get_str(h, chiave, valore, &n) != ESP_OK || !nome_predefinito_vecchio(chiave, valore, mac)) continue;
        if (const esp_err_t e = nvs_erase_key(h, chiave); e != ESP_OK) return e;
    }
    return ESP_OK;
}

static esp_err_t migra(nvs_handle_t h, uint8_t da, const uint8_t mac[6]) {
    if (da == VERSIONE) return ESP_OK;
    // Un firmware più vecchio, dopo un ritorno automatico, legge i campi che conosce e lascia stare gli altri.
    if (da > VERSIONE) {
        ESP_LOGW(TAG, "configurazione scritta da un firmware più nuovo (%u)", da);
        return ESP_OK;
    }
    ESP_LOGI(TAG, "configurazione portata dalla versione %u alla %u", da, VERSIONE);
    esp_err_t e = da < 2 ? rinomina(h, mac) : ESP_OK;
    if (e == ESP_OK) e = nvs_set_u8(h, "versione", VERSIONE);
    return e == ESP_OK ? nvs_commit(h) : e;
}

esp_err_t config_carica() {
    g_blocco_config = xSemaphoreCreateMutex();
    uint8_t mac[6];
    esp_read_mac(mac, ESP_MAC_WIFI_STA);
    config_predefinita(g_config, mac);

    nvs_handle_t h;
    esp_err_t e = nvs_open(SPAZIO, NVS_READWRITE, &h);
    if (e != ESP_OK) return e;
    uint8_t versione = 0;
    nvs_get_u8(h, "versione", &versione);
    e = migra(h, versione, mac);
    for (size_t i = 0; i < CAMPI_QUANTI; i++) {
        const esp_err_t err = leggi(h, CAMPI[i], reinterpret_cast<uint8_t*>(&g_config) + CAMPI[i].posizione);
        if (err != ESP_OK && err != ESP_ERR_NVS_NOT_FOUND) ESP_LOGW(TAG, "%s: %s", CAMPI[i].chiave, esp_err_to_name(err));
    }
    nvs_close(h);
    return e;
}

esp_err_t config_salva(const Config& nuova) {
    {
        Blocco b(g_blocco_config);
        if (nuova == g_config) return ESP_OK;
        nvs_handle_t h;
        esp_err_t e = nvs_open(SPAZIO, NVS_READWRITE, &h);
        if (e != ESP_OK) return e;
        const auto* prima = reinterpret_cast<const uint8_t*>(&g_config);
        const auto* dopo = reinterpret_cast<const uint8_t*>(&nuova);
        for (size_t i = 0; i < CAMPI_QUANTI && e == ESP_OK; i++) {
            const Campo& f = CAMPI[i];
            const size_t n = f.tipo == Tipo::Testo ? f.massimo : f.tipo == Tipo::Numero16 ? 2 : 1;
            if (memcmp(prima + f.posizione, dopo + f.posizione, n)) e = scrivi(h, f, dopo + f.posizione);
        }
        if (e == ESP_OK) e = nvs_commit(h);
        nvs_close(h);
        if (e != ESP_OK) {
            ESP_LOGE(TAG, "salvataggio: %s", esp_err_to_name(e));
            return e;
        }
        g_config = nuova;
    }
    evento_manda(EventoAlto::Configurazione);
    return ESP_OK;
}

ConfigVoce config_voce() {
    return con_config([](const Config& c) {
        ConfigVoce v{};
        v.volume = c.volume;
        v.volume_massimo = c.volume_massimo;
        v.guadagno_db = c.guadagno_db;
        v.suoni = c.suoni;
        v.parola_attiva = c.parola_attiva;
        v.sensibilita = c.sensibilita;
        v.musica_durante_dialogo = c.musica_durante_dialogo;
        v.volume_musica = 100;
        v.interrompibile = c.interrompibile;
        v.muto = c.muto;
        v.microfoni_usati = c.microfoni_usati;
        v.clock_microfoni_ridotto = c.clock_microfoni_ridotto;
        v.elaborazione = c.elaborazione[0] == 'l' ? 1 : c.elaborazione[0] == 's' ? 2 : 0;
        strlcpy(v.modello, c.modello, sizeof v.modello);
        return v;
    });
}

esp_err_t config_cancella() {
    // Cancella tutto lo spazio: anche chiave dell'assistente e password della pagina stanno qui.
    nvs_handle_t h;
    esp_err_t e = nvs_open(SPAZIO, NVS_READWRITE, &h);
    if (e != ESP_OK) return e;
    e = nvs_erase_all(h);
    if (e == ESP_OK) e = nvs_commit(h);
    nvs_close(h);
    return e;
}
