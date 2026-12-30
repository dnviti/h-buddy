#include <algorithm>
#include <cstring>

#include "comune.h"
#include "esp_log.h"
#include "esp_timer.h"
#include "interno.h"

static const char* TAG = "assistente";
static constexpr int64_t S = 1000000;
static constexpr int64_t ATTESA_RISPOSTA = 90 * S; // la ricerca nell'archivio e i modelli possono metterci molto
static constexpr int64_t ATTESA_ASCOLTO = 25 * S;

void Dialogo::libera() {
    fase_ = Fase::Libero;
    sospesi_n_ = 0;
    credito_.azzera();
    dialogo_libera(giro_);
}

void Dialogo::caduto() {
    if (fase_ != Fase::Libero && g_giro == giro_) voce_errore("rete");
    libera();
}

static JsonDocument busta(const char* tipo, uint32_t giro) {
    JsonDocument d;
    d["tipo"] = tipo;
    d["giro"] = giro;
    return d;
}

bool Dialogo::richiesta(const Richiesta& r) {
    const int64_t adesso = esp_timer_get_time();
    switch (r.tipo) {
    case Richiesta::Inizia:
    case Richiesta::Testo: {
        giro_ = r.giro;
        sospesi_n_ = 0;
        fine_mandata_ = false;
        credito_.azzera();
        const bool parlato = r.tipo == Richiesta::Inizia;
        JsonDocument d = busta(parlato ? "inizia" : "testo", giro_);
        if (parlato) d["origine"] = r.origine;
        else d["testo"] = static_cast<const char*>(r.testo);
        fase_ = parlato ? Fase::Ascolto : Fase::Attesa;
        scade_ = adesso + (parlato ? ATTESA_ASCOLTO : ATTESA_RISPOSTA);
        const bool ok = c_.manda_json(d);
        if (!parlato) {
            evento_testo(EventoAlto::TestoDomanda, r.testo);
            voce_pensa();
        }
        return ok;
    }
    case Richiesta::Annulla:
        if (fase_ == Fase::Libero || r.giro != giro_) return true;
        libera();
        return c_.manda_json(busta("annulla", r.giro));
    default: return true;
    }
}

void Dialogo::svuota_sospesi() {
    const size_t campioni = sospesi_n_ / 2;
    if (!campioni) return;
    const size_t presi = voce_risposta_audio(reinterpret_cast<const int16_t*>(sospesi_), campioni) * 2;
    sospesi_n_ -= presi;
    memmove(sospesi_, sospesi_ + presi, sospesi_n_);
}

void Dialogo::audio(const uint8_t* dati, size_t n) {
    if (fase_ != Fase::Risposta) return; // coda di un giro vecchio o annullato
    credito_.arrivati(n);
    scade_ = esp_timer_get_time() + ATTESA_RISPOSTA;
    // Il chiamante non legge altro finché trattiene(): qui c'è posto per un pezzo più il byte dispari.
    n = std::min(n, sizeof sospesi_ - sospesi_n_);
    memcpy(sospesi_ + sospesi_n_, dati, n);
    sospesi_n_ += n;
    svuota_sospesi();
}

bool Dialogo::messaggio(JsonDocument& d) {
    const char* tipo = d["tipo"] | "";
    const uint32_t giro = d["giro"] | 0u;
    if (fase_ == Fase::Libero || giro != giro_ || g_giro != giro_) return true; // roba vecchia
    const int64_t adesso = esp_timer_get_time();
    scade_ = adesso + ATTESA_RISPOSTA;
    if (!strcmp(tipo, "basta") || !strcmp(tipo, "pensa")) {
        if (fase_ == Fase::Risposta) return true;
        fase_ = Fase::Attesa;
        voce_pensa();
    } else if (!strcmp(tipo, "capito")) {
        fase_ = Fase::Attesa;
        evento_testo(EventoAlto::TestoDomanda, d["testo"] | "");
    } else if (!strcmp(tipo, "parla")) {
        const uint32_t frequenza = d["frequenza"] | 0u;
        if (frequenza != 16000) {
            ESP_LOGE(TAG, "frequenza %lu non prevista", frequenza);
            voce_errore("formato");
            libera();
            return c_.manda_json(busta("annulla", giro));
        }
        evento_testo(EventoAlto::TestoRisposta, d["testo"] | "");
        voce_risposta_inizio(frequenza);
        credito_.azzera();
        fase_ = Fase::Risposta;
    } else if (!strcmp(tipo, "finito")) {
        const bool riascolta = d["riascolta"] | false;
        voce_risposta_fine(riascolta);
        libera();
    } else if (!strcmp(tipo, "errore")) {
        const char* codice = d["codice"] | "errore";
        evento_errore(codice, d["messaggio"] | "Qualcosa non ha funzionato.");
        voce_errore(codice);
        libera();
    }
    return true;
}

bool Dialogo::giro(int64_t adesso) {
    if (fase_ == Fase::Libero) return true;
    if (fase_ == Fase::Ascolto && !fine_mandata_) {
        int16_t pcm[640]; // 40 ms
        for (int i = 0; i < 4; i++) {
            const size_t n = uscita_prendi(giro_, pcm, 640);
            if (!n) break;
            if (!c_.manda_audio(pcm, n)) return false;
        }
        if (uscita_finita(giro_)) {
            fine_mandata_ = true;
            scade_ = adesso + ATTESA_RISPOSTA;
            if (!c_.manda_json(busta("fine_audio", giro_))) return false;
        }
    }
    if (g_giro != giro_) return true; // annullato: la richiesta è in coda
    if (fase_ == Fase::Risposta) {
        svuota_sospesi();
        const size_t libero = voce_risposta_spazio() * 2;
        const size_t nuovi = sospesi_n_ < 2 ? credito_.da_mandare(libero) : 0;
        if (nuovi) {
            JsonDocument d = busta("credito", giro_);
            d["byte"] = nuovi;
            if (!c_.manda_json(d)) return false;
        }
    }
    if (adesso > scade_) {
        ESP_LOGW(TAG, "giro %lu senza risposta", giro_);
        evento_errore("tempo", "L'assistente non ha risposto in tempo.");
        voce_errore("tempo");
        libera();
        return c_.manda_json(busta("annulla", giro_));
    }
    return true;
}
