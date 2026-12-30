#include "esp_voce.h"

#include <algorithm>
#include <cstring>

#include "driver/gpio.h"
#include "esp_heap_caps.h"
#include "esp_log.h"
#include "modelli.h"

namespace voce {
namespace {

constexpr const char* TAG = "voce";
// Casse prima di tutto: lavorano poco e non possono tardare. Con il front-end ESP-SR un core solo non basta: lui resta sul core
// audio (priorità 13) e l'ascolto passa sull'altro, sotto Wi-Fi e Bluetooth ma sopra pagina e servizi.
constexpr UBaseType_t kPrioritaCasse = 14, kPrioritaAscolto = 11;
constexpr int kCoreAscolto = SCHEDA_ECO ? CORE_RETE : CORE_AUDIO;
constexpr uint32_t kPilaAscolto = 6144, kPilaCasse = 4608;
constexpr size_t kPrimaDellaParola = 16 * 250; // la parola è già finita quando scatta: si recupera da qui
constexpr size_t kPrimaDelTasto = 16 * 200;

// La musica prende ciò che trova: un secondo con la PSRAM, altrimenti da 146 a 62 ms.
#if CONFIG_VOCE_AFE
constexpr size_t kMemorieMusica[] = {192 * 1024};
constexpr uint32_t kDoveMusica = MALLOC_CAP_SPIRAM | MALLOC_CAP_8BIT;
#else
constexpr size_t kMemorieMusica[] = {28 * 1024, 20 * 1024, 12 * 1024};
constexpr uint32_t kDoveMusica = MALLOC_CAP_INTERNAL | MALLOC_CAP_8BIT;
#endif

} // namespace

// ------------------------------------------------------------------ avvio e comandi da fuori

esp_err_t Voce::avvia(const ConfigVoce& c) {
    if (compito_ascolto_ != nullptr) return ESP_ERR_INVALID_STATE;
    muto_voluto_ = c.muto;
    dialogo_.muto_all_avvio(c.muto);
    for (Serbatoio& u : ultimi_) {
        auto* m = static_cast<int16_t*>(heap_caps_malloc_prefer(kUltimi * sizeof(int16_t), 2, MALLOC_CAP_SPIRAM, MALLOC_CAP_INTERNAL));
        if (m == nullptr) return ESP_ERR_NO_MEM;
        u.collega(m, kUltimi);
    }
    // Con un riferimento solo per l'eco le due casse devono suonare la stessa cosa.
    miscelatore_.mono(SCHEDA_ECO);
    applica(c);
    coda_messaggi_ = xQueueCreate(12, sizeof(Messaggio));
    coda_tasto_ = xQueueCreate(1, sizeof(RispostaTasto));
    blocco_tasto_ = xSemaphoreCreateMutex();
    blocco_musica_ = xSemaphoreCreateMutex();
    if (coda_messaggi_ == nullptr || coda_tasto_ == nullptr || blocco_tasto_ == nullptr || blocco_musica_ == nullptr) return ESP_ERR_NO_MEM;
    const auto crea = [this](TaskFunction_t f, const char* nome, uint32_t pila, UBaseType_t p, TaskHandle_t* t, int core) {
        return xTaskCreatePinnedToCore(f, nome, pila, this, p, t, core) == pdPASS;
    };
    if (!crea([](void* v) { static_cast<Voce*>(v)->casse(); }, "voce_casse", kPilaCasse, kPrioritaCasse, &compito_casse_, CORE_AUDIO) ||
        !crea([](void* v) { static_cast<Voce*>(v)->ascolto(); }, "voce_ascolto", kPilaAscolto, kPrioritaAscolto, &compito_ascolto_, kCoreAscolto)) {
        return ESP_ERR_NO_MEM;
    }
#if CONFIG_VOCE_AFE && CONFIG_VOCE_PROVA
    prova_confronto_avvia();
#endif
    return ESP_OK;
}

void Voce::manda(Evento e) {
    if (coda_messaggi_ == nullptr) return;
    const Messaggio m{Tipo::Evento, e, false, 0, {}};
    // Se è piena il compito è fermo: i tempi massimi del dialogo rimettono tutto a posto.
    if (xQueueSend(coda_messaggi_, &m, 0) != pdTRUE) ESP_LOGW(TAG, "coda dei messaggi piena");
}

Pressione Voce::tasto(bool a_distanza) {
    if (coda_messaggi_ == nullptr || xSemaphoreTake(blocco_tasto_, pdMS_TO_TICKS(300)) != pdTRUE) return Pressione::Occupato;
    const Messaggio m{Tipo::Tasto, Evento::Ferma, a_distanza, ++pressioni_, {}};
    Pressione esito = Pressione::Occupato;
    attesa_ = m.numero;
    if (xQueueSend(coda_messaggi_, &m, 0) == pdTRUE) {
        const TickType_t inizio = xTaskGetTickCount();
        RispostaTasto r;
        for (TickType_t passati = 0; passati < pdMS_TO_TICKS(300); passati = xTaskGetTickCount() - inizio) {
            if (xQueueReceive(coda_tasto_, &r, pdMS_TO_TICKS(300) - passati) != pdTRUE) break;
            if (r.numero != m.numero) continue;
            esito = r.esito;
            break;
        }
    }
    attesa_ = 0; // una pressione rimasta in coda non deve far partire l'ascolto dopo aver risposto «occupato»
    xSemaphoreGive(blocco_tasto_);
    return esito;
}

void Voce::configura(const ConfigVoce& c) {
    if (coda_messaggi_ == nullptr) return;
    const Messaggio m{Tipo::Configurazione, Evento::Ferma, false, 0, c};
    if (xQueueSend(coda_messaggi_, &m, pdMS_TO_TICKS(100)) != pdTRUE) ESP_LOGW(TAG, "configurazione non applicata");
}

void Voce::volume(uint8_t percento) {
    volume_ = std::min<uint8_t>(percento, 100);
    miscelatore_.volume(static_cast<uint8_t>((volume_ * volume_massimo_ + 50) / 100), volume_musica_);
}

void Voce::prova_suono(const char* nome) {
    const auto e = [nome](const char* altro) { return std::strcmp(nome, altro) == 0; };
    const Suono tono = e("tono_sinistra") ? Suono::TonoSinistra : e("tono_destra") ? Suono::TonoDestra : e("tono_entrambe") ? Suono::TonoEntrambe : Suono::Nessuno;
    if (tono != Suono::Nessuno) {
        miscelatore_.suona_fisso(tono);
        sveglia_casse();
        return;
    }
    const Suono s = e("ascolto") ? Suono::Ascolto : e("fine") ? Suono::Fine : e("errore") ? Suono::Errore : Suono::Prova;
    suona(s, false);
}

void Voce::aggiornamento(bool in_corso) {
    if (compito_ascolto_ == nullptr) return;
    fermo_ = in_corso;
    if (!in_corso) return;
    sveglia_casse();
    for (int i = 0; i < 200 && !tutto_libero_; ++i) vTaskDelay(pdMS_TO_TICKS(10));
    if (!tutto_libero_) ESP_LOGW(TAG, "audio non liberato in tempo");
}

MisureVoce Voce::misure() const {
    portENTER_CRITICAL(&lucchetto_misure_);
    const MisureVoce m = misure_;
    portEXIT_CRITICAL(&lucchetto_misure_);
    return m;
}

void Voce::applica(const ConfigVoce& c) {
    if (std::strcmp(c.modello, config_.modello) != 0 || c.parola_attiva != config_.parola_attiva) {
        parole_.chiudi(); // si riapre da solo con il modello giusto
        modello_guasto_ = false;
    }
    config_ = c;
    config_.modello[sizeof config_.modello - 1] = '\0';
    volume_massimo_ = std::min<uint8_t>(c.volume_massimo, 100);
    volume_musica_ = std::min<uint8_t>(c.volume_musica, 100);
    volume(c.volume);
    miscelatore_.musica().livello_durante(float(std::min<uint8_t>(c.musica_durante_dialogo, 100)) / 100.0f);
    ingresso_.guadagno_db(c.guadagno_db);
#if CONFIG_VOCE_AFE
    da_riaprire_ |= ingresso_.scegli(static_cast<Elaborazione>(std::min<uint8_t>(c.elaborazione, 2)), c.microfoni_usati);
    audio_.clock_ridotto(c.clock_microfoni_ridotto);
#endif
    dialogo_.suoni(c.suoni);
    if (parole_.aperte()) parole_.soglia(soglia_da_sensibilita(modello(config_.modello).soglia, config_.sensibilita));
}

// ------------------------------------------------------------------ comandi del dialogo

bool Voce::inizia(const char* origine) {
    if (!assistente_inizia(origine)) return false;
    const bool dalla_parola = std::strcmp(origine, "parola") == 0, dal_tasto = std::strcmp(origine, "tasto") == 0;
    // Con il tasto non si sa ancora chi parla: si manda la via unica. Nel seguito resta chi parlava prima.
    if (dal_tasto) scelta_ = canali_;
    // Della memoria si tiene solo l'ultimo tratto: il resto è la parola di attivazione.
    const size_t voluti = dalla_parola ? kPrimaDellaParola : dal_tasto ? kPrimaDelTasto : 0;
    for (Serbatoio& u : ultimi_) {
        const size_t pieni = u.pieni();
        if (pieni > voluti) u.leggi(nullptr, pieni - voluti);
    }
    pezzo_pieno_ = false;
    return true;
}

void Voce::fine_audio() { assistente_fine_audio(); }
void Voce::annulla() { assistente_annulla(); }

void Voce::prepara_risposta() {
    coda_voluta_ = true;
    fine_attesa_ = false;
    coda_vecchia_ = coda_aperta_; // resto di un giro di prima: sfuma, poi si riapre
    if (coda_vecchia_) miscelatore_.voce().ferma();
}

void Voce::fine_risposta() { fine_attesa_ = true; }

void Voce::ferma_risposta() {
    coda_voluta_ = false;
    if (coda_aperta_) miscelatore_.voce().ferma();
}

void Voce::suona(Suono s, bool sempre) {
    if (fermo()) return; // resterebbe in attesa, per uscire a sproposito alla ripresa
    miscelatore_.suona(s, sempre);
    sveglia_casse();
}

void Voce::sveglia_casse() {
    if (compito_casse_ != nullptr) xTaskNotifyGive(compito_casse_);
}

// ------------------------------------------------------------------ musica, dal compito di rete

bool Voce::musica_inizio() {
    if (compito_casse_ == nullptr || fermo()) return false;
    Musica& m = miscelatore_.musica();
    xSemaphoreTake(blocco_musica_, portMAX_DELAY);
    if (musica_aperta_) { // brano nuovo sopra quello vecchio: prima sfuma
        m.ferma();
        for (int i = 0; i < 20 && !m.finita(); ++i) vTaskDelay(pdMS_TO_TICKS(10));
        if (!m.finita()) m.chiudi(); // nessuno la preleva: uscita esterna staccata
        musica_aperta_ = false;
    }
    m.chiudi();
    if (memoria_musica_ == nullptr) {
        for (const size_t byte : kMemorieMusica) {
            memoria_musica_ = static_cast<int16_t*>(heap_caps_malloc(byte, kDoveMusica));
            if (memoria_musica_ == nullptr) continue;
            campioni_musica_ = byte / sizeof(int16_t);
            break;
        }
    }
    ferma_da_ = 0;
    if (memoria_musica_ != nullptr) {
        m.apri(memoria_musica_, campioni_musica_);
        musica_aperta_ = true;
    }
    xSemaphoreGive(blocco_musica_);
    if (!musica_aperta_) ESP_LOGE(TAG, "manca la memoria per la musica");
    sveglia_casse();
    return musica_aperta_;
}

// Brano finito: la memoria torna libera. Se qualcuno ne sta aprendo un altro si riprova al giro dopo.
void Voce::lascia_musica() {
    if (memoria_musica_ == nullptr) return;
    // Chi suona sfuma da solo; se l'uscita esterna si è staccata nessuno lo fa, e dopo mezzo secondo si chiude lo stesso.
    const auto da_chiudere = [this] {
        const uint32_t da = ferma_da_;
        return fermo() || miscelatore_.musica().finita() || (da != 0 && xTaskGetTickCount() - da > pdMS_TO_TICKS(500));
    };
    if (!da_chiudere() || xSemaphoreTake(blocco_musica_, 0) != pdTRUE) return;
    if (da_chiudere()) {
        musica_aperta_ = false;
        miscelatore_.musica().chiudi();
        heap_caps_free(memoria_musica_);
        memoria_musica_ = nullptr;
    }
    xSemaphoreGive(blocco_musica_);
}

size_t Voce::musica_audio(const int16_t* pcm, size_t coppie) {
    return musica_viva() ? miscelatore_.musica().scrivi(pcm, coppie) : 0;
}

void Voce::musica_pausa(bool si) {
    miscelatore_.musica().pausa(si);
    sveglia_casse();
}

// Le casse possono dormire (musica in pausa): si svegliano per sfumare e chiudere.
void Voce::musica_fine() {
    miscelatore_.musica().fine();
    sveglia_casse();
}

void Voce::musica_ferma() {
    miscelatore_.musica().ferma();
    ferma_da_ = std::max<uint32_t>(xTaskGetTickCount(), 1);
    sveglia_casse();
}

void Voce::musica_uscita(bool esterna) {
    miscelatore_.musica_fuori(esterna);
    sveglia_casse();
}

size_t Voce::musica_preleva(int16_t* stereo, size_t coppie) {
    // Chi trasmette chiede quantità sue; qui si lavora a blocchi interi e il resto si tiene per dopo.
    size_t dati = 0;
    while (dati < coppie) {
        if (resto_ == 0) {
            if (!miscelatore_.preleva_musica(fuori_.data())) break;
            resto_ = kBloccoUscita;
        }
        const size_t k = std::min(coppie - dati, resto_);
        std::memcpy(stereo + 2 * dati, &fuori_[2 * (kBloccoUscita - resto_)], 2 * k * sizeof(int16_t));
        resto_ -= k;
        dati += k;
    }
    std::memset(stereo + 2 * dati, 0, 2 * (coppie - dati) * sizeof(int16_t));
    return dati;
}

MisureMusica Voce::musica_misure() const {
    const Musica& m = miscelatore_.musica();
    const bool attiva = musica_viva() && !m.finita();
    return {attiva, attiva && m.in_pausa(), attiva && m.abbassata(), m.posizione_ms(), m.vuoti()};
}

} // namespace voce
