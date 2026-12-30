#include <cstring>
#include <memory>
#include <tuple>

#include "interno.h"
#include "sistema.h"
#include "soc/soc_caps.h"

#if CONFIG_ALTO_BLUETOOTH
static constexpr bool CON_BLUETOOTH = true;
#else
static constexpr bool CON_BLUETOOTH = false;
#endif

esp_err_t api_config_leggi(httpd_req_t* r) {
    JsonDocument d;
    config_in_json(con_config([](const Config& c) { return c; }), d.to<JsonObject>());
    // La pagina nasconde i campi che non riceve: si mostra solo ciò che questa scheda sa fare.
    d["audio"].remove("muto"); // non è un'impostazione: ha il suo comando
    if (!SCHEDA_ECO) {
        d["audio"].remove("elaborazione");
        d["audio"].remove("interrompibile");
        d["audio"].remove("microfoni_usati");
        d["audio"].remove("clock_microfoni_ridotto");
    }
    if (!CON_BLUETOOTH) d["audio"].remove("uscita_musica");
#if SOC_TOUCH_SENSOR_VERSION != 1
    d["tasto"].remove("tocco");
    d["tasto"].remove("tocco_soglia");
#endif
    d["accesso"]["password"]["impostata"] = accesso_impostato();
    size_t quanti = 0;
    const ModelloParola* m = voce_modelli(&quanti);
    JsonArray modelli = d["parola"]["modelli"].to<JsonArray>();
    for (size_t i = 0; i < quanti; i++) {
        JsonObject o = modelli.add<JsonObject>();
        o["id"] = m[i].id;
        o["nome"] = m[i].nome;
    }
    return rispondi_json(r, d);
}

// Controlla la password nuova della pagina. Torna nullptr se non c'è o non va bene (in quel caso scrive l'errore).
static const char* password_nuova(httpd_req_t* r, JsonObjectConst accesso, bool prima_volta, JsonObject errori) {
    const char* nuova = accesso["password"] | static_cast<const char*>(nullptr);
    if (!nuova) {
        if (prima_volta || !accesso["password"].isNull()) errori["accesso.password"] = "Scegli una password per questa pagina.";
        return nullptr;
    }
    const size_t n = strlen(nuova);
    if (n < 8 || n > 64) {
        errori["accesso.password"] = "Usa da 8 a 64 caratteri.";
        return nullptr;
    }
    if (prima_volta) return nuova;
    const char* attuale = accesso["password_attuale"] | "";
    if (tentativi_attesa_s(r)) errori["accesso.password_attuale"] = "Troppi tentativi: aspetta un po'.";
    else if (!accesso_verifica(attuale)) {
        tentativi_sbagliato(r);
        errori["accesso.password_attuale"] = "La password attuale non è giusta.";
    } else return nuova;
    return nullptr;
}

static bool modello_noto(const char* id) {
    size_t quanti = 0;
    const ModelloParola* m = voce_modelli(&quanti);
    for (size_t i = 0; i < quanti; i++)
        if (!strcmp(m[i].id, id)) return true;
    return false;
}

esp_err_t api_config_cambia(httpd_req_t* r) {
    JsonDocument richiesta, d;
    if (!leggi_corpo(r, richiesta)) return ESP_OK;
    const bool prima_volta = !accesso_impostato();
    auto nuova = std::unique_ptr<Config>(new (std::nothrow) Config(con_config([](const Config& c) { return c; })));
    if (!nuova) return rispondi_errore(r, "503 Service Unavailable", "memoria", "Memoria insufficiente: riprova.");
    const auto dal_riavvio = [](const Config& c) { // ciò che si legge solo all'avvio; il resto si applica subito
        return std::tuple(c.tocco, c.tocco ? c.tocco_soglia : 0);
    };
    const auto prima = dal_riavvio(*nuova);

    JsonObject errori = d["errori"].to<JsonObject>();
    richiesta["audio"].remove("muto");
    config_applica(*nuova, richiesta.as<JsonObjectConst>(), errori);
    if (richiesta["parola"]["modello"].is<const char*>() && !modello_noto(nuova->modello)) errori["parola.modello"] = "Parola non disponibile.";
    if (prima_volta && !nuova->ssid[0]) errori["rete.ssid"] = "Scegli la rete di casa.";
    const char* password = password_nuova(r, richiesta["accesso"], prima_volta, errori);
    d["riavvio_necessario"] = dal_riavvio(*nuova) != prima;
    if (!CON_BLUETOOTH && strcmp(nuova->uscita_musica, "casse")) errori["audio.uscita_musica"] = "Questa scheda non ha l'uscita Bluetooth.";
    if (errori.size()) {
        d["errore"] = "campi";
        d["messaggio"] = "Alcuni campi non vanno bene.";
        return rispondi_json(r, d, "400 Bad Request");
    }

    // Prima la configurazione, poi la password: se la prima non si salva, la scheda resta nella configurazione iniziale.
    esp_err_t e = config_salva(*nuova);
    if (e == ESP_OK && password) {
        e = accesso_imposta(password);
        if (e == ESP_OK) {
            sessioni_chiudi_tutte();
            d["csrf"] = sessione_apri(r)->csrf;
        }
    }
    if (e != ESP_OK) return rispondi_errore(r, "500 Internal Server Error", "salvataggio", "Non sono riuscito a salvare.");
    return rispondi_json(r, d);
}

esp_err_t api_reti(httpd_req_t* r) {
    JsonDocument d;
    rete_metti_json_reti(d.to<JsonObject>());
    return rispondi_json(r, d);
}
