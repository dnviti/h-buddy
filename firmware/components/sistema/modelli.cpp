// Modelli vocali in una partizione loro («model», solo sulle schede che ce l'hanno): si aggiornano senza cambiare il firmware.
// Ce n'è una copia sola: se il file è sbagliato la voce non parte, ma pagina e aggiornamenti restano e si ricarica.
#include <atomic>
#include <cctype>
#include <cstring>

#include "esp_log.h"
#include "esp_partition.h"
#include "sistema.h"

namespace {
constexpr size_t SETTORE = 4096;
std::atomic<bool> s_occupato{false};
const esp_partition_t* s_dove;
size_t s_scritti, s_totale;

// Inizio di un file ESP-SR: quanti modelli (intero a 32 bit), poi il nome del primo in 32 caratteri.
bool sembra_giusto(const uint8_t* t, size_t n) {
    uint32_t quanti;
    if (n < 40) return false;
    memcpy(&quanti, t, 4);
    if (quanti < 1 || quanti > 32 || !t[4]) return false;
    for (size_t i = 4; i < 36 && t[i]; i++)
        if (!isalnum(t[i]) && t[i] != '_' && t[i] != '-') return false;
    return true;
}
} // namespace

bool modelli_aggiornabili() {
    return esp_partition_find_first(ESP_PARTITION_TYPE_DATA, ESP_PARTITION_SUBTYPE_DATA_SPIFFS, "model") != nullptr;
}

esp_err_t modelli_inizia(size_t grandezza, const char** messaggio) {
    s_dove = esp_partition_find_first(ESP_PARTITION_TYPE_DATA, ESP_PARTITION_SUBTYPE_DATA_SPIFFS, "model");
    *messaggio = nullptr;
    if (!s_dove) *messaggio = "Questa scheda non ha modelli da aggiornare.";
    else if (grandezza < 40 || grandezza > s_dove->size) *messaggio = "Il file dei modelli ha una grandezza sbagliata.";
    if (*messaggio) return ESP_ERR_INVALID_ARG;
    if (s_occupato.exchange(true) || stato_attuale() == Stato::Aggiornamento) {
        *messaggio = "Un aggiornamento è già in corso.";
        return ESP_ERR_INVALID_STATE;
    }
    s_scritti = 0;
    s_totale = grandezza;
    return ESP_OK;
}

esp_err_t modelli_scrivi(const uint8_t* dati, size_t n, const char** messaggio) {
    if (s_scritti == 0) {
        if (!sembra_giusto(dati, n)) {
            *messaggio = "Questo file non contiene modelli vocali.";
            return ESP_ERR_INVALID_ARG;
        }
        stato_imposta(Stato::Aggiornamento);
        voce_aggiornamento(true); // smette di leggere dalla partizione
    }
    esp_err_t e = ESP_OK;
    // Cancella solo quando ci arriva: la rete non resta ferma.
    for (size_t s = (s_scritti + SETTORE - 1) / SETTORE * SETTORE; e == ESP_OK && s < s_scritti + n; s += SETTORE)
        e = esp_partition_erase_range(s_dove, s, SETTORE);
    if (e == ESP_OK) e = esp_partition_write(s_dove, s_scritti, dati, n);
    if (e != ESP_OK) *messaggio = "Scrittura non riuscita.";
    s_scritti += n;
    return e;
}

esp_err_t modelli_finisci(const char** messaggio) {
    if (s_scritti != s_totale) {
        *messaggio = "Il file è incompleto.";
        return ESP_ERR_INVALID_SIZE;
    }
    ESP_LOGI("modelli", "scritti %u byte, riparto", static_cast<unsigned>(s_totale));
    riavvia_tra(1500, "aggiornamento");
    return ESP_OK;
}

void modelli_annulla() {
    if (s_scritti) riavvia_tra(1500, "richiesta"); // la voce riparte da capo con ciò che c'è
    s_occupato = false;
}
