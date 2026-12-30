// Aggiornamento A/B: si scrive nella partizione libera, si controlla, si riparte. La conferma è in salute.cpp.
#include <atomic>
#include <cstring>

#include "esp_app_desc.h"
#include "esp_app_format.h"
#include "esp_log.h"
#include "esp_ota_ops.h"
#include "salute.h"
#include "sistema.h"

static const char* TAG = "ota";

namespace {
constexpr size_t TESTA = sizeof(esp_image_header_t) + sizeof(esp_image_segment_header_t) + sizeof(esp_app_desc_t);
std::atomic<bool> s_occupato{false};
esp_ota_handle_t s_scrittura;
const esp_partition_t* s_dove;
uint8_t s_testa[TESTA]; // serve solo per controllare l'inizio del file
size_t s_testa_n, s_scritti, s_totale;
Stato s_stato_prima;

// Il nome del progetto dice per quale scheda è il file. La HW-394 è nata come «altoparlante»: accetta quello e il nome nuovo.
bool progetto_giusto(const char* nome) {
    if (!strncmp(nome, esp_app_get_description()->project_name, sizeof esp_app_desc_t::project_name)) return true;
#if CONFIG_IDF_TARGET_ESP32
    return !strcmp(nome, "altoparlante") || !strcmp(nome, "h-buddy-hw394");
#else
    return false;
#endif
}

const char* controlla_testa() {
    const auto* immagine = reinterpret_cast<const esp_image_header_t*>(s_testa);
    esp_app_desc_t d;
    memcpy(&d, s_testa + TESTA - sizeof d, sizeof d);
    if (immagine->magic != ESP_IMAGE_HEADER_MAGIC || d.magic_word != ESP_APP_DESC_MAGIC_WORD) return "Questo file non è un firmware.";
    if (immagine->chip_id != CONFIG_IDF_FIRMWARE_CHIP_ID) return "Firmware per un altro tipo di scheda.";
    d.project_name[sizeof d.project_name - 1] = 0;
    if (!progetto_giusto(d.project_name)) return "Firmware di un altro apparecchio.";
    d.version[sizeof d.version - 1] = 0;
    ESP_LOGI(TAG, "ricevo la versione %s (%u byte) in %s", d.version, static_cast<unsigned>(s_totale), s_dove->label);
    return nullptr;
}
} // namespace

esp_err_t ota_inizia(size_t grandezza, const char** messaggio) {
    if (s_occupato.exchange(true)) {
        *messaggio = "Un aggiornamento è già in corso.";
        return ESP_ERR_INVALID_STATE;
    }
    s_dove = esp_ota_get_next_update_partition(nullptr);
    *messaggio = nullptr;
    if (ota_in_prova()) *messaggio = "Il firmware appena caricato è ancora in prova: riprova tra poco.";
    else if (!s_dove || grandezza > s_dove->size) *messaggio = "Il file è troppo grande.";
    else if (grandezza <= TESTA) *messaggio = "Questo file non è un firmware.";
    if (*messaggio) {
        s_occupato = false;
        return ESP_ERR_INVALID_ARG;
    }
    s_testa_n = s_scritti = 0;
    s_totale = grandezza;
    s_scrittura = 0;
    s_stato_prima = stato_attuale();
    return ESP_OK;
}

esp_err_t ota_scrivi(const uint8_t* dati, size_t n, const char** messaggio) {
    if (s_testa_n < TESTA) {
        const size_t k = n < TESTA - s_testa_n ? n : TESTA - s_testa_n;
        memcpy(s_testa + s_testa_n, dati, k);
        s_testa_n += k;
        dati += k;
        n -= k;
        if (s_testa_n < TESTA) return ESP_OK;
        if ((*messaggio = controlla_testa())) return ESP_ERR_INVALID_ARG;
        stato_imposta(Stato::Aggiornamento);
        voce_aggiornamento(true);
        // Cancella un settore alla volta mentre scrive: rete e watchdog non restano fermi.
        esp_err_t e = esp_ota_begin(s_dove, OTA_WITH_SEQUENTIAL_WRITES, &s_scrittura);
        if (e == ESP_OK) e = esp_ota_write(s_scrittura, s_testa, TESTA);
        if (e != ESP_OK) {
            *messaggio = "Memoria della scheda non scrivibile.";
            return e;
        }
        s_scritti = TESTA;
    }
    if (!n) return ESP_OK;
    const esp_err_t e = esp_ota_write(s_scrittura, dati, n);
    if (e != ESP_OK) *messaggio = "Scrittura non riuscita.";
    s_scritti += n;
    return e;
}

esp_err_t ota_finisci(const char** messaggio) {
    esp_err_t e = s_scritti == s_totale ? ESP_OK : ESP_ERR_INVALID_SIZE;
    if (e == ESP_OK) {
        e = esp_ota_end(s_scrittura); // controlla somma e SHA-256 di tutta l'immagine
        s_scrittura = 0;
    }
    if (e == ESP_OK) {
        salute_segna_ota(s_dove->address);
        e = esp_ota_set_boot_partition(s_dove);
    }
    if (e != ESP_OK) {
        *messaggio = "Il file è rovinato o incompleto.";
        return e;
    }
    ESP_LOGI(TAG, "firmware scritto e controllato, riparto");
    riavvia_tra(1500, "aggiornamento");
    return ESP_OK;
}

void ota_annulla() {
    if (s_scrittura) esp_ota_abort(s_scrittura);
    s_scrittura = 0;
    if (stato_attuale() == Stato::Aggiornamento) {
        voce_aggiornamento(false);
        stato_imposta(s_stato_prima == Stato::Configurazione ? Stato::Configurazione : Stato::SenzaRete);
    }
    s_occupato = false;
}
