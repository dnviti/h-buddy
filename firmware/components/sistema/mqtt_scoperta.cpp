#include "mqtt_scoperta.h"

#include <cstdio>
#include <cstring>

#include "sistema.h"

namespace {
struct Voce {
    const char* tipo;
    const char* chiave; // anche il nome del valore nel messaggio di stato
    const char* nome;
    const char* icona;
    const char* classe;
    const char* unita;
    bool diagnosi;
    bool comando; // si può scrivere su <base>/<chiave>/imposta
};
constexpr Voce VOCI[] = {
    {"sensor", "stato", "Stato", "mdi:speaker-message", nullptr, nullptr, false, false},
    {"number", "volume", "Volume", "mdi:volume-high", nullptr, "%", false, true},
    {"switch", "luce", "Luce", "mdi:led-on", nullptr, nullptr, false, true},
    {"switch", "microfoni", "Microfoni", "mdi:microphone", nullptr, nullptr, false, true}, // acceso = ascolta
    {"button", "riavvia", "Riavvia", nullptr, "restart", nullptr, true, true},
    {"sensor", "segnale", "Segnale Wi-Fi", nullptr, "signal_strength", "dBm", true, false},
    {"sensor", "memoria", "Memoria libera", "mdi:memory", nullptr, "kB", true, false},
    {"sensor", "temperatura", "Temperatura del chip", nullptr, "temperature", "°C", true, false},
    {"sensor", "versione", "Versione", "mdi:tag", nullptr, nullptr, true, false},
    {"sensor", "aggiornamento", "Ultimo aggiornamento", "mdi:update", nullptr, nullptr, true, false},
};
} // namespace

void mqtt_annuncio(JsonObject d, const char* id, const char* base) {
    char t[96];
    JsonObject apparecchio = d["dev"].to<JsonObject>();
    apparecchio["ids"] = id;
    // Lo stesso MAC dell'integrazione: Home Assistant ne fa un dispositivo solo.
    apparecchio["cns"][0][0] = "mac";
    apparecchio["cns"][0][1] = sistema_mac().testo;
    apparecchio["name"] = con_config([](const Config& c) { return JsonString(c.nome); });
    apparecchio["mdl"] = SCHEDA_NOME;
    apparecchio["mf"] = "Fatto in casa";
    apparecchio["sw"] = sistema_versione();
    const DatiRete r = rete_dati();
    snprintf(t, sizeof t, "http://%s/", r.ip);
    apparecchio["cu"] = t;
    d["o"]["name"] = "h-buddy";
    snprintf(t, sizeof t, "%s/disponibile", base);
    d["avty_t"] = t;
    snprintf(t, sizeof t, "%s/stato", base);
    d["stat_t"] = t;

    JsonObject parti = d["cmps"].to<JsonObject>();
    for (const Voce& v : VOCI) {
        JsonObject o = parti[v.chiave].to<JsonObject>();
        o["p"] = v.tipo;
        o["name"] = v.nome;
        snprintf(t, sizeof t, "%s_%s", id, v.chiave);
        o["uniq_id"] = t;
        if (v.icona) o["ic"] = v.icona;
        if (v.classe) o["dev_cla"] = v.classe;
        if (v.unita) o["unit_of_meas"] = v.unita;
        if (v.diagnosi) o["ent_cat"] = "diagnostic";
        if (strcmp(v.tipo, "button")) {
            snprintf(t, sizeof t, "{{ value_json.%s }}", v.chiave);
            o["val_tpl"] = t;
        }
        if (v.comando) {
            snprintf(t, sizeof t, "%s/%s/imposta", base, v.chiave);
            o["cmd_t"] = t;
        }
    }
    JsonObject tasto = parti["tasto"].to<JsonObject>();
    tasto["p"] = "button";
    tasto["name"] = "Parla";
    tasto["ic"] = "mdi:gesture-tap-button";
    snprintf(t, sizeof t, "%s_tasto", id);
    tasto["uniq_id"] = t;
    snprintf(t, sizeof t, "%s/tasto/comando", base);
    tasto["cmd_t"] = t;
    tasto["pl_prs"] = "PRESS";
    parti["volume"]["min"] = 0;
    parti["volume"]["max"] = 100;
}
