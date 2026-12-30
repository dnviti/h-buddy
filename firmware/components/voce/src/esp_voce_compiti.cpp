// I due compiti audio: l'ascolto, che guida anche il dialogo, e le casse.
#include <algorithm>

#include "driver/gpio.h"
#include "esp_log.h"
#include "esp_timer.h"
#include "esp_voce.h"
#include "modelli.h"

namespace voce {
namespace {

constexpr const char* TAG = "voce";
constexpr int kBlocchiDiCoda = 300; // le casse restano accese 3 s dopo l'ultimo suono
constexpr uint32_t kGiudizio = 1000; // tempo per capire se i microfoni appena accesi funzionano

uint32_t adesso_ms() { return static_cast<uint32_t>(esp_timer_get_time() / 1000); }

// Nel modo prova si lavora anche senza Wi-Fi configurato.
bool occupato(Stato s) {
    return s == Stato::Aggiornamento || (!kProva && (s == Stato::Avvio || s == Stato::Configurazione));
}

Stato stato_da(Fase f) {
    switch (f) {
    case Fase::SenzaRete: return Stato::SenzaRete;
    case Fase::Muto: return Stato::Muto;
    case Fase::Ascolto: return Stato::Ascolto;
    case Fase::Pensa: return Stato::Pensa;
    case Fase::Parla:
    case Fase::Pausa: return Stato::Parla;
    case Fase::Errore: return Stato::Errore;
    case Fase::Ferma:
    case Fase::Riposo: break;
    }
    return Stato::Riposo;
}

} // namespace

// ------------------------------------------------------------------ ascolto

void Voce::messaggi(uint32_t adesso) {
    Messaggio m;
    while (xQueueReceive(coda_messaggi_, &m, 0) == pdTRUE) {
        switch (m.tipo) {
        case Tipo::Configurazione: applica(m.config); break;
        case Tipo::Evento: dialogo_.evento(m.evento, adesso); break;
        case Tipo::Tasto: {
            if (m.numero != attesa_) break; // chi ha premuto ha già avuto «occupato»
            const RispostaTasto r{m.numero, dialogo_.tasto(m.a_distanza, adesso)};
            xQueueOverwrite(coda_tasto_, &r);
            break;
        }
        }
    }
}

void Voce::passo_dialogo(uint32_t adesso) {
    const Fase prima = dialogo_.fase();
    messaggi(adesso);
    const Stato stato = stato_attuale();
    const Riproduttore& voce = miscelatore_.voce();
    Situazione s; // dopo i messaggi: possono avere aperto o chiuso la risposta
    s.bloccato = occupato(stato);
    s.pronto = kProva || assistente_pronto();
    s.microfoni = microfoni_vivi_;
    s.musica_fuori = miscelatore_.musica_fuori();
    s.toglie_eco = ingresso_.toglie_eco() && config_.interrompibile;
    s.coda_vuota = voce.in_coda() == 0;
    s.risposta_finita = coda_aperta_ && !coda_vecchia_ ? voce.finito() : !coda_voluta_;
    dialogo_.passo(s, adesso);
    miscelatore_.musica().abbassa(dialogo_.conversazione());
    miscelatore_.musica().zitta(dialogo_.musica_zitta());
    if (dialogo_.fase() != prima) ESP_LOGI(TAG, "%s -> %s", fase_nome(prima), fase_nome(dialogo_.fase()));
    if (dialogo_.fase() == Fase::Ferma || s.bloccato || stato == Stato::Configurazione) return;
    const Stato nuovo = stato_da(dialogo_.fase());
    if (nuovo != stato) stato_imposta(nuovo);
}

// Apre e chiude coda della risposta e modello. La memoria passa di mano solo quando le casse hanno finito.
void Voce::risorse() {
    const Fase f = dialogo_.fase();
    Riproduttore& voce = miscelatore_.voce();
    if (f != Fase::Pensa && f != Fase::Parla) coda_voluta_ = false;
    if (coda_aperta_ && voce.finito() && (!coda_voluta_ || coda_vecchia_)) {
        voce.chiudi();
        coda_aperta_ = coda_vecchia_ = false;
    }
    if (coda_voluta_ && !coda_aperta_) {
        if (kMemoriaUnica) parole_.chiudi();
        voce.apri(memoria_risposta_, campioni_risposta_);
        coda_aperta_ = true;
        sveglia_casse();
    }
    if (fine_attesa_ && coda_aperta_ && !coda_vecchia_) {
        voce.fine();
        fine_attesa_ = false;
    }
    lascia_musica();
    const bool posto = kMemoriaUnica ? f == Fase::Riposo && !coda_aperta_ : true;
    if (!posto || !config_.parola_attiva || modello_guasto_) return;
    if (parole_.aperte() && parole_.canali() == canali_) return; // cambiano con l'elaborazione
    const DatiModello& m = modello(config_.modello);
    if (!parole_.apri(m, modello_voce(), memoria_modello_, kPerModello, canali_)) {
        modello_guasto_ = true;
        ESP_LOGE(TAG, "modello %s non aperto: resta il tasto", m.id);
        return;
    }
    parole_.soglia(soglia_da_sensibilita(m.soglia, config_.sensibilita));
}

void Voce::parola(const BloccoIngresso& b, uint32_t adesso) {
    if (!dialogo_.aspetta_parola() || !microfoni_vivi_ || !parole_.aperte() || parole_.canali() > b.canali) {
        fiducia_ = 0;
        return;
    }
    const Parole::Esito e = parole_.elabora(b.parola);
    if (!parole_.aperte()) {
        modello_guasto_ = true;
        ESP_LOGE(TAG, "il modello si è fermato: resta il tasto");
        return;
    }
    if (!e.calcolato) return;
    fiducia_ = float(e.punteggio.parola) / 255.0f;
    if (!e.scatta) return;
    ESP_LOGI(TAG, "parola riconosciuta nella voce %u: %u, voce umana %u", unsigned(e.canale), e.punteggio.parola, e.punteggio.voce);
    prova_scattata();
    parole_.azzera();
    scelta_ = e.canale;
    dialogo_.evento(Evento::Parola, adesso);
}

// Tiene gli ultimi istanti di ogni via finché si aspetta la parola; poi, durante l'ascolto, solo la via scelta.
void Voce::ricorda(const BloccoIngresso& b) {
    const bool ascolta = dialogo_.fase() == Fase::Ascolto;
    if (!ascolta && !dialogo_.aspetta_parola()) {
        for (Serbatoio& u : ultimi_)
            if (u.pieni() > 0) u.svuota();
        return;
    }
    for (size_t v = 0; v < kViePiene && v <= b.canali; ++v) {
        if (ascolta && v != std::min(scelta_, kViePiene - 1)) continue;
        Serbatoio& u = ultimi_[v];
        if (!ascolta && u.liberi() < kBlocco) u.leggi(nullptr, kBlocco);
        scartati_ += kBlocco - u.scrivi(b.invio[v], kBlocco);
    }
}

void Voce::spedisci() {
    Serbatoio& u = ultimi_[std::min(scelta_, kViePiene - 1)];
    while (true) {
        if (!pezzo_pieno_) {
            if (u.pieni() < kPezzo) return;
            u.leggi(pezzo_.data(), kPezzo);
            pezzo_pieno_ = true;
        }
        if (!assistente_audio(pezzo_.data(), kPezzo)) return; // rete lenta: si riprova al prossimo giro
        pezzo_pieno_ = false;
    }
}

void Voce::pubblica_misure() {
    if (++giri_misure_ < 5) return; // ogni 50 ms: la pagina guarda ogni 100
    giri_misure_ = 0;
    const MisureIngresso& i = ingresso_misure_;
    MisureVoce m{};
    m.quanti_microfoni = i.microfoni;
    for (size_t c = 0; c < i.microfoni; ++c) {
        m.microfoni[c] = i.vivi[c] || !giudicati_; // da spenti resta l'ultimo giudizio
        m.usati[c] = i.usati[c];
        m.livello_db[c] = i.livello_db[c];
    }
    m.direzione_gradi = i.gradi;
    m.direzione_valida = i.direzione;
    m.muto = dialogo_.muto() && !audio_.microfoni_accesi();
    m.fiducia_parola = fiducia_;
    m.scartati = scartati_ + i.persi;
    m.carico[0] = finestra_.core[0];
    m.carico[1] = finestra_.core[1];
    m.tempo_reale = static_cast<uint8_t>(tempo_reale_.ritmo());
    portENTER_CRITICAL(&lucchetto_misure_);
    misure_ = m;
    portEXIT_CRITICAL(&lucchetto_misure_);
}

void Voce::ascolto() {
    if constexpr (kProva) prova_misura_modello();
    for (;;) {
        const uint32_t adesso = adesso_ms();
        if (const bool voluto = muto_voluto_; voluto != dialogo_.muto()) dialogo_.muto(voluto, adesso);
        if (fermo() || memoria_modello_ == nullptr) {
            if (memoria_modello_ != nullptr) {
                dialogo_.passo(Situazione{true}, adesso);
                libera_tutto();
            } else if (fermo()) {
                lascia_musica();
                tutto_libero_ = memoria_musica_ == nullptr;
                if (tutto_libero_) riavvio_ = false;
            } else if (!riprendi()) {
                vTaskDelay(pdMS_TO_TICKS(5000));
            }
            messaggi(adesso);
            vTaskDelay(pdMS_TO_TICKS(20));
            continue;
        }
        BloccoIngresso b;
        const bool arrivato = ingresso_aperto_ && ingresso_.leggi(b);
        if (!ingresso_aperto_) vTaskDelay(pdMS_TO_TICKS(10));
        const int64_t inizio = esp_timer_get_time();
        if (arrivato && !muto_voluto_) {
            const MisureIngresso& m = ingresso_misure_ = ingresso_.misure();
            giudicati_ = giudicati_ || adesso - accesi_da_ > kGiudizio;
            microfoni_vivi_ = !giudicati_ || std::any_of(m.vivi.begin(), m.vivi.end(), [](bool v) { return v; });
            canali_ = b.canali;
            parola(b, adesso);
            ricorda(b);
        } else if (!ingresso_aperto_ && !da_accendere_) {
            microfoni_vivi_ = false;
        }
        const int64_t finito = esp_timer_get_time();
        passo_dialogo(adesso);
        risorse();
        if (dialogo_.fase() == Fase::Ascolto && !muto_voluto_) spedisci();
#if CONFIG_VOCE_AFE
        if (audio_.da_riaprire() && !dialogo_.conversazione()) {
            riavvio_ = true; // si chiude tutto, musica compresa, e si riparte
            sveglia_casse();
        }
#endif
        if (da_accendere_ || (da_riaprire_ && !dialogo_.conversazione())) riapri_ingresso();
        guarda_tempo(adesso);
        pubblica_misure();
        prova_tempi(static_cast<uint32_t>(finito - inizio), audio_.persi());
    }
}

// ------------------------------------------------------------------ casse

void Voce::casse() {
    bool riposa = true; // niente da suonare: si aspetta un avviso
    int silenzio = 0;
    uint32_t prima = 0;
    bool attaccato = false; // il blocco di prima è uscito subito prima di questo
    for (;;) {
        if (fermo()) {
            // Qualche pezzo per sfumare, poi via.
            for (int i = 0; i < 5 && !riposa; ++i) {
                miscelatore_.genera(uscita_.data(), nullptr);
                audio_.scrivi(uscita_.data());
            }
            audio_.spegni();
            riposa = true;
            casse_libere_ = true;
            while (fermo()) ulTaskNotifyTake(pdTRUE, pdMS_TO_TICKS(100));
            continue;
        }
        if (riposa) {
            ulTaskNotifyTake(pdTRUE, portMAX_DELAY);
            if (fermo() || !audio_.aperto()) continue;
            audio_.accendi();
            if (!audio_.accese()) {
                ESP_LOGE(TAG, "casse non avviate");
                continue;
            }
            // L'amplificatore ci mette qualche millisecondo ad agganciare i clock: prima un po' di silenzio.
            uscita_.fill(0);
            for (int i = 0; i < 3; ++i) audio_.scrivi(uscita_.data());
            riposa = false;
            attaccato = false;
            silenzio = 0;
        }
        const int64_t inizio = esp_timer_get_time();
        const bool suona = miscelatore_.genera(uscita_.data(), SCHEDA_ECO ? riferimento_.data() : nullptr);
        prova_casse(static_cast<uint32_t>(esp_timer_get_time() - inizio));
        if (!audio_.scrivi(uscita_.data())) {
            vTaskDelay(pdMS_TO_TICKS(10));
        } else if (SCHEDA_ECO) {
            const uint32_t quando = audio_.suonera();
            allineatore_.suona(quando, riferimento_.data());
            if (attaccato) buchi_ += quando - prima - 1;
            prima = quando;
            attaccato = true;
        }
        silenzio = suona ? 0 : silenzio + 1;
        if (silenzio > kBlocchiDiCoda) {
            audio_.spegni();
            riposa = true;
        }
    }
}

} // namespace voce
