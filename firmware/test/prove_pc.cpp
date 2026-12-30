#include <cmath>
#include <cstdio>
#include <cstring>
#include <vector>

#include "config.h"
#include "logica.h"
#include "prova.h"
#include "ricampiona.h"

int s_errori = 0, s_prove = 0;
void prova_dialogo_rete();
void prova_tasto();

static const uint8_t MAC[6] = {0xfc, 0xe8, 0xc0, 0x7f, 0x1c, 0xe4};

// Applica un JSON e torna la chiave del primo errore ("" se va bene).
static std::string applica(Config& c, const char* json) {
    JsonDocument d, e;
    VERO(!deserializeJson(d, json));
    const bool ok = config_applica(c, d.as<JsonObjectConst>(), e.to<JsonObject>());
    VERO(ok == (e.size() == 0));
    return ok ? "" : e.as<JsonObject>().begin()->key().c_str();
}

static void prova_config() {
    Config base;
    config_predefinita(base, MAC);
    VERO(!strcmp(base.nome_host, "h-buddy-1ce4") && !strcmp(base.nome, "H-Buddy"));
    VERO(!base.assistente_indirizzo[0]); // nessun server predefinito: l'assistente nasce non configurato
    // Si rinomina solo chi ha ancora il nome vecchio dato dal firmware, per la sua scheda.
    VERO(nome_predefinito_vecchio("nome", "Altoparlante", MAC) && nome_predefinito_vecchio("nome_host", "altoparlante-1ce4", MAC));
    for (const char* n : {"Cucina", "altoparlante", "Altoparlante cucina", "H-Buddy", ""}) VERO(!nome_predefinito_vecchio("nome", n, MAC));
    for (const char* n : {"altoparlante-cucina", "altoparlante-1ce5", "h-buddy-1ce4", ""}) VERO(!nome_predefinito_vecchio("nome_host", n, MAC));
    VERO(!nome_predefinito_vecchio("ssid", "Altoparlante", MAC));
    // I valori predefiniti devono superare i loro stessi controlli, altrimenti salvare senza modifiche darebbe errore.
    JsonDocument tutto;
    config_in_json(base, tutto.to<JsonObject>());
    tutto["rete"]["ssid"] = "Casa";
    tutto["rete"].remove("password");
    tutto["mqtt"].remove("password");
    std::string t;
    serializeJson(tutto, t);
    Config c = base;
    VERO(applica(c, t.c_str()) == "");
    strcpy(base.ssid, "Casa");
    VERO(c == base);

    // Chiavi NVS: uniche e di 15 caratteri al massimo.
    for (size_t i = 0; i < CAMPI_QUANTI; i++) {
        VERO(strlen(CAMPI[i].chiave) <= 15);
        for (size_t j = 0; j < i; j++) VERO(strcmp(CAMPI[i].chiave, CAMPI[j].chiave));
    }
    const struct { const char *json, *errore; } CASI[] = {
        {R"({"generale":{"nome":"Cucina è"}})", ""},
        {R"({"generale":{"nome":""}})", "generale.nome"},
        {R"({"generale":{"nome":"0123456789012345678901234567890123"}})", "generale.nome"},
        {R"({"generale":{"nome":"a\u0000b"}})", "generale.nome"},
        {R"({"generale":{"nome":"a\nb"}})", "generale.nome"},
        {R"({"generale":{"nome":5}})", "generale.nome"},
        {R"({"generale":{"boh":1}})", "generale.boh"},
        {R"({"boh":{"nome":1}})", "boh.nome"},
        {R"({"rete":7})", "rete"},
        {R"({"rete":{"password":"corta"}})", "rete.password"},
        {R"({"rete":{"password":""}})", ""},
        {R"({"rete":{"nome_host":"Con-Maiuscole"}})", "rete.nome_host"},
        {R"({"rete":{"nome_host":"-a"}})", "rete.nome_host"},
        {R"({"rete":{"ip_fisso":true}})", "rete.ip"},
        {R"({"rete":{"ip_fisso":true,"ip":"192.168.1.60","gateway":"192.168.1.1"}})", ""},
        {R"({"rete":{"ip":"192.168.1.256"}})", "rete.ip"},
        {R"({"rete":{"ip":"1.2.3"}})", "rete.ip"},
        {R"({"assistente":{"indirizzo":""}})", ""},
        {R"({"assistente":{"indirizzo":"http://ha.casa"}})", "assistente.indirizzo"},
        {R"({"assistente":{"indirizzo":"https://ha.casa:8123"}})", ""},
        {R"({"assistente":{"indirizzo":"https://ha.casa/percorso"}})", "assistente.indirizzo"},
        {R"({"assistente":{"indirizzo":"https://u@male.it"}})", "assistente.indirizzo"},
        {R"({"mqtt":{"attivo":true}})", "mqtt.indirizzo"},
        {R"({"mqtt":{"porta":0}})", "mqtt.porta"},
        {R"({"mqtt":{"porta":70000}})", "mqtt.porta"},
        {R"({"mqtt":{"prefisso":"a/#"}})", "mqtt.prefisso"},
        {R"({"audio":{"volume":101}})", "audio.volume"},
        {R"({"audio":{"volume":-1}})", "audio.volume"},
        {R"({"audio":{"volume":"5"}})", "audio.volume"},
        {R"({"audio":{"volume":50.5}})", "audio.volume"},
        {R"({"luce":{"notte_da":"24:00"}})", "luce.notte_da"},
        {R"({"luce":{"notte_da":"7:00"}})", "luce.notte_da"},
        {R"({"tasto":{"corto":"ferma"}})", ""},
        {R"({"tasto":{"corto":"ferma|"}})", "tasto.corto"},
        {R"({"tasto":{"corto":""}})", "tasto.corto"},
        {R"({"accesso":{"password":"x","password_attuale":"y"}})", ""},
    };
    for (const auto& k : CASI) {
        Config x = base;
        const std::string e = applica(x, k.json);
        VERO(e == k.errore);
        if (e != k.errore) printf("   %s -> «%s»\n", k.json, e.c_str());
    }
    // I segreti non escono.
    strcpy(base.wifi_password, "segretissima");
    strcpy(base.mqtt_password, "nascosta");
    JsonDocument d;
    config_in_json(base, d.to<JsonObject>());
    t.clear();
    serializeJson(d, t);
    VERO(t.find("segretissima") == t.npos && t.find("nascosta") == t.npos);
    VERO(d["rete"]["password"]["impostata"] == true);

    VERO(nella_fascia(23 * 60, "22:30", "07:00") && nella_fascia(60, "22:30", "07:00") && !nella_fascia(7 * 60, "22:30", "07:00"));
    VERO(nella_fascia(600, "09:00", "18:00") && !nella_fascia(1200, "09:00", "18:00") && !nella_fascia(600, "10:00", "10:00"));
}

static void prova_collegamento() {
    // Home Assistant finto: manda al massimo ciò che gli è stato promesso; la memoria non deve mai traboccare.
    constexpr size_t CAPIENZA = 16001;
    Credito c;
    size_t pieni = 0, da_ha = 0, in_viaggio = 0, suonati = 0;
    for (int giro = 0; giro < 20000; giro++) {
        da_ha += c.da_mandare(CAPIENZA - pieni);
        const size_t manda = std::min<size_t>(da_ha, giro % 3 ? 1280 : 0);
        da_ha -= manda;
        in_viaggio += manda;
        const size_t arriva = std::min<size_t>(in_viaggio, (giro * 7919) % 3000 & ~1u);
        in_viaggio -= arriva;
        pieni += arriva;
        c.arrivati(arriva);
        VERO(pieni <= CAPIENZA);
        const size_t suona = std::min<size_t>(pieni, 640);
        pieni -= suona;
        suonati += suona;
    }
    VERO(suonati > 20000ul * 640 * 9 / 10); // il flusso non si inceppa

    for (int f = 0; f < 40; f++)
        for (uint32_t caso : {0u, 12345u, 0xffffffffu}) {
            const uint32_t ms = attesa_riconnessione_ms(f, caso);
            VERO(ms >= 1000 && ms <= 120000);
        }
    Indirizzo a;
    VERO(leggi_indirizzo("https://casa.example.org", a) && a.porta == 443 && !strcmp(a.host, "casa.example.org"));
    VERO(leggi_indirizzo("https://casa:8123", a) && a.porta == 8123 && !strcmp(a.host, "casa"));
    VERO(!leggi_indirizzo("", a) && !leggi_indirizzo("http://casa", a) && !leggi_indirizzo("https://", a) && !leggi_indirizzo("https://casa:0", a));
}

// Potenza del tono a `hz` e del resto, in dB rispetto al fondo scala.
static void misura(const std::vector<int16_t>& x, double hz, double& tono, double& resto) {
    const size_t salta = 200, n = 44100; // un secondo esatto: periodi interi, la misura non sporca sé stessa
    double a = 0, b = 0, tot = 0;
    for (size_t i = 0; i < n; i++) {
        const double v = x[2 * (i + salta)] / 32768.0, f = 2 * M_PI * hz * i / 44100;
        a += v * cos(f), b += v * sin(f), tot += v * v;
    }
    const double p = 2 * (a * a + b * b) / n / n;
    tono = 10 * log10(p + 1e-20);
    resto = 10 * log10(fabs(tot / n - p) + 1e-20);
}

static void prova_ricampiona() {
    for (double hz : {441.0, 1000.0, 10000.0, 15000.0, 23000.0}) {
        Ricampiona r;
        std::vector<int16_t> uscita;
        size_t i = 0;
        for (size_t pezzo = 1; uscita.size() < 2 * 44400; pezzo = pezzo % 256 + 37) {
            std::vector<int16_t> dentro(2 * r.servono(pezzo));
            for (size_t k = 0; k < dentro.size() / 2; k++, i++) {
                dentro[2 * k] = lround(16000 * sin(2 * M_PI * hz * i / 48000));
                dentro[2 * k + 1] = 0;
            }
            std::vector<int16_t> fuori(2 * pezzo);
            r.produci(dentro.data(), fuori.data(), pezzo);
            uscita.insert(uscita.end(), fuori.begin(), fuori.end());
        }
        VERO(std::abs(static_cast<double>(i) / (uscita.size() / 2) - 48000.0 / 44100) < 1e-4);
        double tono, resto;
        misura(uscita, hz, tono, resto);
        printf("  tono %5.0f Hz: %6.1f dB, resto %6.1f dB\n", hz, tono, resto);
        if (hz < 16000) VERO(fabs(tono - 20 * log10(16000 / 32768.0 / sqrt(2))) < 1.0 && resto < -75);
        else VERO(tono < -25 && resto < -45); // si ripiega a 21,1 kHz, attenuato e fuori dall'udibile
        bool destro_zitto = true;
        for (size_t k = 1; k < uscita.size(); k += 2) destro_zitto &= uscita[k] == 0;
        VERO(destro_zitto);
    }
}

int main() {
    prova_config();
    prova_collegamento();
    prova_dialogo_rete();
    prova_tasto();
    prova_ricampiona();
    printf("%d controlli, %d errori\n", s_prove, s_errori);
    return s_errori != 0;
}
