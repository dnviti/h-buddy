// Voce ridotta, per il banco di prova senza microfoni né casse: niente ascolto e niente suono.
// Tiene gli stati del dialogo e consuma l'audio alla velocità giusta, così rete e controllo di flusso lavorano come dal vero.
#include <algorithm>
#include <atomic>

#include "comune.h"
#include "esp_log.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/semphr.h"
#include "freertos/task.h"

static const char* TAG = "voce";

namespace {
// Un serbatoio che si svuota da solo con il passare del tempo.
class Cassa {
public:
    Cassa(uint32_t frequenza, size_t capienza) : frequenza_(frequenza), capienza_(capienza) {}
    void apri() { *this = Cassa(frequenza_, capienza_), attiva_ = true, prima_ = esp_timer_get_time(); }
    void chiudi() { attiva_ = false; }
    void pausa(bool p) { suona(), ferma_ = p; }
    void ultimo() { finisce_ = true; }
    size_t metti(size_t n) {
        suona();
        n = attiva_ ? std::min(n, capienza_ - pieni_) : 0;
        pieni_ += n;
        partita_ = partita_ || n;
        return n;
    }
    size_t spazio() { return suona(), attiva_ ? capienza_ - pieni_ : 0; }
    bool attiva() { return suona(), attiva_; }
    bool ferma() const { return ferma_; }
    uint32_t suonati_ms() const { return static_cast<uint32_t>(suonati_ * 1000 / frequenza_); }
    uint32_t vuoti() const { return vuoti_; }

private:
    void suona() {
        const int64_t adesso = esp_timer_get_time();
        const uint64_t passati = (adesso - prima_) * frequenza_ / 1000000;
        prima_ += passati * 1000000 / frequenza_;
        if (!attiva_ || ferma_ || !partita_) return;
        if (passati > pieni_ && !finisce_ && pieni_) vuoti_++;
        const size_t n = std::min<uint64_t>(passati, pieni_);
        pieni_ -= n;
        suonati_ += n;
        if (finisce_ && !pieni_) attiva_ = false;
    }
    uint32_t frequenza_;
    size_t capienza_, pieni_ = 0;
    uint64_t suonati_ = 0;
    int64_t prima_ = 0;
    uint32_t vuoti_ = 0;
    bool attiva_ = false, ferma_ = false, finisce_ = false, partita_ = false;
};

Cassa s_voce(16000, 8000), s_musica(48000, 7200);
std::atomic<int64_t> s_errore_fino{0};
std::atomic<bool> s_pensa{false}, s_muto{false};

template <class F> auto con_blocco(F f) {
    // Nato alla prima chiamata: in modalità di recupero voce_avvia() non c'è, ma tasto e pagina chiamano lo stesso.
    static SemaphoreHandle_t blocco = xSemaphoreCreateMutex();
    xSemaphoreTake(blocco, portMAX_DELAY);
    auto r = f();
    xSemaphoreGive(blocco);
    return r;
}

void compito(void*) {
    for (;; vTaskDelay(pdMS_TO_TICKS(50))) {
        const Stato s = stato_attuale();
        if (s == Stato::Avvio || s == Stato::Configurazione || s == Stato::Aggiornamento) continue;
        const bool parla = con_blocco([] { return s_voce.attiva(); });
        if (s_errore_fino > esp_timer_get_time()) stato_imposta(Stato::Errore);
        else if (parla) stato_imposta(Stato::Parla);
        else if (s_pensa) stato_imposta(Stato::Pensa);
        else stato_imposta(!assistente_pronto() ? Stato::SenzaRete : s_muto ? Stato::Muto : Stato::Riposo);
    }
}
} // namespace

esp_err_t voce_avvia(const ConfigVoce& c) {
    s_muto = c.muto;
    ESP_LOGW(TAG, "voce ridotta: niente microfoni, casse e parola di attivazione");
    return xTaskCreatePinnedToCore(compito, "voce", 2560, nullptr, 3, nullptr, CORE_AUDIO) == pdPASS ? ESP_OK : ESP_ERR_NO_MEM;
}
void voce_configura(const ConfigVoce&) {}
void voce_aggiornamento(bool in_corso) {
    if (in_corso) voce_musica_ferma();
}
void voce_volume(uint8_t) {}
void voce_prova_suono(const char*) {}
bool voce_prova_eco(MisuraEco&) { return false; }
void voce_muto(bool attivo) { s_muto = attivo; } // non ci sono microfoni: conta solo lo stato
MisureVoce voce_misure() {
    MisureVoce m{};
    m.muto = s_muto;
    return m;
}
const ModelloParola* voce_modelli(size_t* quanti) {
    *quanti = 0;
    return nullptr;
}

EsitoTasto voce_tasto(bool) { // qui non si può ascoltare: resta solo fermare una risposta
    if (!s_pensa && !con_blocco([] { return s_voce.attiva(); })) return s_muto ? EsitoTasto::Muto : EsitoTasto::SenzaMicrofoni;
    voce_ferma();
    return EsitoTasto::Fermato;
}
void voce_ferma() {
    if (s_pensa.exchange(false) || con_blocco([] { return s_voce.attiva(); })) assistente_annulla();
    con_blocco([] { return s_voce.chiudi(), 0; });
}
void voce_pensa() { s_pensa = true; }
void voce_errore(const char* codice) {
    ESP_LOGW(TAG, "errore: %s", codice);
    s_pensa = false;
    con_blocco([] { return s_voce.chiudi(), 0; });
    s_errore_fino = esp_timer_get_time() + 2000000;
}
void voce_risposta_inizio(uint32_t) {
    s_pensa = false;
    con_blocco([] { return s_voce.apri(), 0; });
}
size_t voce_risposta_audio(const int16_t*, size_t n) {
    return con_blocco([&] { return s_voce.metti(n); });
}
size_t voce_risposta_spazio() {
    return con_blocco([] { return s_voce.spazio(); });
}
void voce_risposta_fine(bool) {
    const uint32_t ms = con_blocco([] { return s_voce.ultimo(), s_voce.suonati_ms(); });
    ESP_LOGI(TAG, "risposta ricevuta tutta, %lu ms già suonati, %lu vuoti", static_cast<unsigned long>(ms), static_cast<unsigned long>(s_voce.vuoti()));
}

bool voce_musica_inizio(uint32_t frequenza, uint8_t canali) {
    if (frequenza != 48000 || canali != 2) return false;
    return con_blocco([] { return s_musica.apri(), true; });
}
size_t voce_musica_audio(const int16_t*, size_t coppie) {
    return con_blocco([&] { return s_musica.metti(coppie); });
}
size_t voce_musica_spazio() {
    return con_blocco([] { return s_musica.spazio(); });
}
void voce_musica_fine() {
    con_blocco([] { return s_musica.ultimo(), 0; });
}
void voce_musica_pausa(bool in_pausa) {
    con_blocco([&] { return s_musica.pausa(in_pausa), 0; });
}
void voce_musica_ferma() {
    con_blocco([] { return s_musica.chiudi(), 0; });
}
MisureMusica voce_musica_misure() {
    return con_blocco([] { return MisureMusica{s_musica.attiva(), s_musica.ferma(), false, s_musica.suonati_ms(), s_musica.vuoti()}; });
}
void voce_musica_uscita(bool) {}
size_t voce_musica_preleva(int16_t*, size_t) { return 0; }
