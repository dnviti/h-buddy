#include "config.h"

#include <cctype>
#include <cstddef>
#include <cstdio>
#include <cstring>

#define POS(campo) offsetof(Config, campo)
#define TESTO(sez, nome, chiave, campo, regola) {sez, nome, chiave, Tipo::Testo, regola, false, POS(campo), 0, sizeof(Config::campo), nullptr}
#define SEGRETO(sez, nome, chiave, campo, regola) {sez, nome, chiave, Tipo::Testo, regola, true, POS(campo), 0, sizeof(Config::campo), nullptr}
#define SCELTA(sez, nome, chiave, campo, scelte) {sez, nome, chiave, Tipo::Testo, Regola::Scelta, false, POS(campo), 0, sizeof(Config::campo), scelte}
#define SINO(sez, nome, chiave, campo) {sez, nome, chiave, Tipo::SiNo, Regola::Nessuna, false, POS(campo), 0, 1, nullptr}
#define NUM8(sez, nome, chiave, campo, min, max) {sez, nome, chiave, Tipo::Numero8, Regola::Nessuna, false, POS(campo), min, max, nullptr}
#define NUM16(sez, nome, chiave, campo, min, max) {sez, nome, chiave, Tipo::Numero16, Regola::Nessuna, false, POS(campo), min, max, nullptr}

const Campo CAMPI[] = {
    TESTO("generale", "nome", "nome", nome, Regola::Obbligatorio),
    TESTO("rete", "ssid", "ssid", ssid, Regola::Obbligatorio),
    SEGRETO("rete", "password", "wifi_pw", wifi_password, Regola::WifiPassword),
    TESTO("rete", "nome_host", "nome_host", nome_host, Regola::Host),
    SINO("rete", "ip_fisso", "ip_fisso", ip_fisso),
    TESTO("rete", "ip", "ip", ip, Regola::Ip),
    TESTO("rete", "maschera", "maschera", maschera, Regola::Ip),
    TESTO("rete", "gateway", "gateway", gateway, Regola::Ip),
    TESTO("rete", "dns", "dns", dns, Regola::Ip),
    TESTO("assistente", "indirizzo", "ass_ind", assistente_indirizzo, Regola::Https),
    SINO("mqtt", "attivo", "mqtt_si", mqtt_attivo),
    TESTO("mqtt", "indirizzo", "mqtt_ind", mqtt_indirizzo, Regola::Nessuna),
    NUM16("mqtt", "porta", "mqtt_porta", mqtt_porta, 1, 65535),
    TESTO("mqtt", "utente", "mqtt_ut", mqtt_utente, Regola::Nessuna),
    SEGRETO("mqtt", "password", "mqtt_pw", mqtt_password, Regola::Nessuna),
    TESTO("mqtt", "prefisso", "mqtt_pre", mqtt_prefisso, Regola::Prefisso),
    NUM8("audio", "volume", "volume", volume, 0, 100),
    NUM8("audio", "volume_massimo", "vol_max", volume_massimo, 10, 100),
    NUM8("audio", "guadagno_db", "guadagno", guadagno_db, 0, 36),
    SINO("audio", "suoni", "suoni", suoni),
    NUM8("audio", "musica_durante_dialogo", "musica_giu", musica_durante_dialogo, 0, 100),
    SINO("audio", "muto", "muto", muto),
    SCELTA("audio", "elaborazione", "elaborazione", elaborazione, "automatica|lontana|separate"),
    SINO("audio", "interrompibile", "interrompi", interrompibile),
    NUM8("audio", "microfoni_usati", "mic_usati", microfoni_usati, 2, 4),
    SINO("audio", "clock_microfoni_ridotto", "mic_clock", clock_microfoni_ridotto),
    SCELTA("audio", "uscita_musica", "uscita_mus", uscita_musica, "casse|bluetooth"),
    SINO("parola", "attiva", "parola_si", parola_attiva),
    NUM8("parola", "sensibilita", "sensibilita", sensibilita, 0, 100),
    TESTO("parola", "modello", "modello", modello, Regola::Nessuna),
    SINO("luce", "attiva", "luce_si", luce_attiva),
    NUM8("luce", "luminosita", "luce_lum", luminosita, 1, 100),
    SINO("luce", "notte", "notte", notte),
    TESTO("luce", "notte_da", "notte_da", notte_da, Regola::Ora),
    TESTO("luce", "notte_a", "notte_a", notte_a, Regola::Ora),
    NUM8("luce", "notte_luminosita", "notte_lum", notte_luminosita, 0, 100),
    SCELTA("tasto", "corto", "tasto_corto", tasto_corto, "parla|ferma|niente"),
    SINO("tasto", "ripristino", "tasto_rip", tasto_ripristino),
    SINO("tasto", "tocco", "tocco", tocco),
    NUM8("tasto", "tocco_soglia", "tocco_soglia", tocco_soglia, 5, 90),
    NUM16("accesso", "durata_min", "durata_min", durata_min, 5, 43200),
};
const size_t CAMPI_QUANTI = sizeof CAMPI / sizeof *CAMPI;

void config_predefinita(Config& c, const uint8_t mac[6]) {
    c = Config{};
    strcpy(c.nome, "H-Buddy");
    snprintf(c.nome_host, sizeof c.nome_host, "h-buddy-%02x%02x", mac[4], mac[5]);
    strcpy(c.maschera, "255.255.255.0");
    c.mqtt_porta = 1883;
    strcpy(c.mqtt_prefisso, "homeassistant");
    c.volume = 60;
    c.volume_massimo = 85;
    c.guadagno_db = 12;
    c.suoni = true;
    c.musica_durante_dialogo = 10;
    strcpy(c.elaborazione, "automatica");
    c.interrompibile = true;
    c.microfoni_usati = 4;
    strcpy(c.uscita_musica, "casse");
    c.parola_attiva = true;
    c.sensibilita = 50;
    strcpy(c.modello, "okay_nabu");
    c.luce_attiva = true;
    c.luminosita = 60;
    strcpy(c.notte_da, "22:30");
    strcpy(c.notte_a, "07:00");
    c.notte_luminosita = 10;
    strcpy(c.tasto_corto, "parla");
    c.tasto_ripristino = true;
    c.tocco_soglia = 20;
    c.durata_min = 720;
}

bool nome_predefinito_vecchio(const char* chiave, const char* valore, const uint8_t mac[6]) {
    if (!strcmp(chiave, "nome")) return !strcmp(valore, "Altoparlante");
    char host[24];
    snprintf(host, sizeof host, "altoparlante-%02x%02x", mac[4], mac[5]);
    return !strcmp(chiave, "nome_host") && !strcmp(valore, host);
}

void config_in_json(const Config& c, JsonObject uscita) {
    const auto* base = reinterpret_cast<const uint8_t*>(&c);
    for (const Campo& f : CAMPI) {
        JsonObject sezione = uscita[f.sezione];
        if (sezione.isNull()) sezione = uscita[f.sezione].to<JsonObject>();
        const uint8_t* p = base + f.posizione;
        switch (f.tipo) {
        case Tipo::SiNo: sezione[f.nome] = *reinterpret_cast<const bool*>(p); break;
        case Tipo::Numero8: sezione[f.nome] = *p; break;
        case Tipo::Numero16: sezione[f.nome] = *reinterpret_cast<const uint16_t*>(p); break;
        case Tipo::Testo:
            if (f.segreto) sezione[f.nome]["impostata"] = *p != 0;
            else sezione[f.nome] = reinterpret_cast<const char*>(p);
        }
    }
}

static bool numero(const char*& t, int cifre_max, int massimo, int& n) {
    int cifre = 0;
    for (n = 0; isdigit(static_cast<unsigned char>(*t)) && cifre < cifre_max; t++, cifre++) n = n * 10 + (*t - '0');
    return cifre > 0 && n <= massimo;
}

bool testo_ip_valido(const char* t) {
    int n = 0;
    for (int i = 0; i < 4; i++) {
        if (i && *t++ != '.') return false;
        if (!numero(t, 3, 255, n)) return false;
    }
    return *t == 0;
}

static bool ora_in_minuti(const char* t, int& minuti) {
    int h = 0, m = 0;
    if (strlen(t) != 5 || t[2] != ':' || !numero(t, 2, 23, h)) return false;
    t++;
    if (!numero(t, 2, 59, m) || *t) return false;
    minuti = h * 60 + m;
    return true;
}

bool nella_fascia(int minuti, const char* da, const char* a) {
    int x = 0, y = 0;
    if (!ora_in_minuti(da, x) || !ora_in_minuti(a, y)) return false;
    return x <= y ? minuti >= x && minuti < y : minuti >= x || minuti < y;
}

static bool host_valido(const char* t) {
    const size_t n = strlen(t);
    if (n == 0 || t[0] == '-' || t[n - 1] == '-') return false;
    for (; *t; t++)
        if (!(islower(static_cast<unsigned char>(*t)) || isdigit(static_cast<unsigned char>(*t)) || *t == '-')) return false;
    return true;
}

static bool https_valido(const char* t) {
    if (strncmp(t, "https://", 8) != 0 || !isalnum(static_cast<unsigned char>(t[8]))) return false;
    for (t += 8; *t && *t != ':'; t++)
        if (!(isalnum(static_cast<unsigned char>(*t)) || *t == '.' || *t == '-')) return false;
    if (!*t) return true;
    int porta = 0;
    return numero(++t, 5, 65535, porta) && porta > 0 && *t == 0;
}

static bool scelta_valida(const char* scelte, const char* t) {
    const size_t n = strlen(t);
    for (const char* p = scelte; p; p = strchr(p, '|')) {
        if (*p == '|') p++;
        if (n && strncmp(p, t, n) == 0 && (p[n] == '|' || p[n] == 0)) return true;
    }
    return false;
}

static const char* controlla_testo(const Campo& f, const char* t) {
    const size_t n = strlen(t);
    if (n >= f.massimo) return "Testo troppo lungo.";
    for (const char* p = t; *p; p++)
        if (static_cast<unsigned char>(*p) < 0x20 || *p == 0x7f) return "Contiene caratteri non ammessi.";
    switch (f.regola) {
    case Regola::Nessuna: break;
    case Regola::Obbligatorio: return n ? nullptr : "Non può essere vuoto.";
    case Regola::Host: return host_valido(t) ? nullptr : "Usa solo lettere minuscole, numeri e trattini.";
    case Regola::Ip: return !n || testo_ip_valido(t) ? nullptr : "Indirizzo non valido.";
    case Regola::Https: return !n || https_valido(t) ? nullptr : "Scrivi un indirizzo come https://casa.esempio.it, senza altro dopo."; // vuoto: non configurato
    case Regola::Ora: {
        int m;
        return ora_in_minuti(t, m) ? nullptr : "Scrivi un'ora come 22:30.";
    }
    case Regola::Scelta: return scelta_valida(f.scelte, t) ? nullptr : "Valore non previsto.";
    case Regola::WifiPassword: return n == 0 || n >= 8 ? nullptr : "La password Wi-Fi ha almeno 8 caratteri.";
    case Regola::Prefisso:
        if (!n || strpbrk(t, "#+ ") || t[0] == '/' || t[n - 1] == '/') return "Prefisso non valido.";
        break;
    }
    return nullptr;
}

static const char* imposta(const Campo& f, uint8_t* p, JsonVariantConst v) {
    if (f.tipo == Tipo::SiNo) {
        if (!v.is<bool>()) return "Serve sì o no.";
        *reinterpret_cast<bool*>(p) = v.as<bool>();
        return nullptr;
    }
    if (f.tipo == Tipo::Testo) {
        if (!v.is<const char*>()) return "Serve un testo.";
        const char* t = v.as<const char*>();
        if (strlen(t) != v.as<JsonString>().size()) return "Contiene caratteri non ammessi.";
        if (const char* e = controlla_testo(f, t)) return e;
        memset(p, 0, f.massimo);
        memcpy(p, t, strlen(t));
        return nullptr;
    }
    if (!v.is<long>()) return "Serve un numero intero.";
    const long n = v.as<long>();
    if (n < f.minimo || n > f.massimo) return "Numero fuori dai limiti.";
    if (f.tipo == Tipo::Numero8) *p = static_cast<uint8_t>(n);
    else *reinterpret_cast<uint16_t*>(p) = static_cast<uint16_t>(n);
    return nullptr;
}

static void controlla_insieme(const Config& c, JsonObject errori) {
    if (c.ip_fisso) {
        if (!c.ip[0]) errori["rete.ip"] = "Con l'indirizzo fisso serve l'IP.";
        if (!c.maschera[0]) errori["rete.maschera"] = "Con l'indirizzo fisso serve la maschera.";
        if (!c.gateway[0]) errori["rete.gateway"] = "Con l'indirizzo fisso serve il gateway.";
    }
    if (c.mqtt_attivo && !c.mqtt_indirizzo[0]) errori["mqtt.indirizzo"] = "Scrivi l'indirizzo del server.";
}

bool config_applica(Config& c, JsonObjectConst modifiche, JsonObject errori) {
    char chiave[48];
    auto* base = reinterpret_cast<uint8_t*>(&c);
    for (JsonPairConst sezione : modifiche) {
        const char* s = sezione.key().c_str();
        if (!sezione.value().is<JsonObjectConst>()) {
            errori[s] = "Sezione non valida.";
            continue;
        }
        for (JsonPairConst v : sezione.value().as<JsonObjectConst>()) {
            const char* nome = v.key().c_str();
            if (!strcmp(s, "accesso") && (!strcmp(nome, "password") || !strcmp(nome, "password_attuale"))) continue;
            const Campo* trovato = nullptr;
            for (const Campo& f : CAMPI)
                if (!strcmp(f.sezione, s) && !strcmp(f.nome, nome)) trovato = &f;
            const char* errore = trovato ? imposta(*trovato, base + trovato->posizione, v.value()) : "Campo sconosciuto.";
            if (errore) {
                snprintf(chiave, sizeof chiave, "%.20s.%.24s", s, nome);
                errori[chiave] = errore;
            }
        }
    }
    controlla_insieme(c, errori);
    return errori.size() == 0;
}
