// Avvii: motivo, conteggio, modalità di recupero; conferma del firmware nuovo solo a salute verificata.
#include <atomic>
#include <cstring>

#include "resta.h"
#include "esp_heap_caps.h"
#include "esp_log.h"
#include "esp_ota_ops.h"
#include "esp_system.h"
#include "esp_timer.h"
#include "nvs.h"
#include "salute.h"
#include "sistema.h"

static const char* TAG = "salute";

namespace {
constexpr uint32_t FIRMA = 0x53414c55;
constexpr int BLOCCHI_PER_RECUPERO = 4;
constexpr int64_t S = 1000000;
constexpr int64_t STABILE = 90 * S;          // oltre, l'avvio conta come riuscito
constexpr int64_t PROVA_MINIMA = 30 * S;     // un firmware nuovo si conferma non prima
constexpr int64_t PROVA_MASSIMA = 300 * S;   // e se entro qui non è sano si torna indietro
constexpr int64_t WEB_FERMO = 180 * S;
constexpr int64_t RECUPERO_MASSIMO = 3600 * S; // poi riprova l'avvio normale
constexpr uint32_t MEMORIA_SANA = 20 * 1024;

struct Traccia {
    uint32_t firma;
    uint32_t blocchi; // riavvii non voluti di fila
    char chiesto[16];
};
RESTA_DOPO_RIAVVIO Traccia s_traccia;

bool s_recupero = false, s_in_prova = false, s_annullato = false, s_stabile = false;
const char* s_motivo = "altro";
char s_chiesto[16];
uint32_t s_numero = 0;
std::atomic<int64_t> s_web{0}, s_riavvia_a{0};
std::atomic<bool> s_moduli{false};

const char* motivo_da_chip(bool& non_voluto) {
    non_voluto = true;
    switch (esp_reset_reason()) {
    case ESP_RST_PANIC: return "errore";
    case ESP_RST_INT_WDT:
    case ESP_RST_TASK_WDT:
    case ESP_RST_WDT: return "blocco";
    case ESP_RST_BROWNOUT: return "tensione";
    default: break;
    }
    non_voluto = false;
    if (esp_reset_reason() == ESP_RST_POWERON) return "accensione";
    if (esp_reset_reason() == ESP_RST_SW && s_chiesto[0]) return s_chiesto;
    return "altro";
}

void leggi_memoria() {
    nvs_handle_t h;
    if (nvs_open("salute", NVS_READWRITE, &h) != ESP_OK) return;
    nvs_get_u32(h, "avvii", &s_numero);
    nvs_set_u32(h, "avvii", ++s_numero);
    // Scartato = gira ancora il firmware che ha caricato l'aggiornamento, e non dalla partizione appena scritta.
    // Servono tutti e due: si può ricaricare lo stesso file, oppure scrivere dal cavo dopo un aggiornamento.
    uint8_t prima[32];
    size_t n = sizeof prima;
    uint32_t dove = 0;
    s_annullato = nvs_get_blob(h, "ota_da", prima, &n) == ESP_OK && !memcmp(prima, esp_app_get_description()->app_elf_sha256, 32) &&
                  nvs_get_u32(h, "ota_a", &dove) == ESP_OK && dove != esp_ota_get_running_partition()->address;
    nvs_commit(h);
    nvs_close(h);
}

void segui_prova(int64_t adesso) {
    const DatiRete r = rete_dati();
    const bool rete = r.collegata || (r.portale && !accesso_impostato());
    const bool sano = adesso > PROVA_MINIMA && s_moduli && s_web && adesso - s_web < 30 * S && rete &&
                      heap_caps_get_free_size(MALLOC_CAP_INTERNAL | MALLOC_CAP_8BIT) > MEMORIA_SANA;
    if (sano) {
        esp_ota_mark_app_valid_cancel_rollback();
        s_in_prova = false;
        ESP_LOGI(TAG, "firmware nuovo confermato");
    } else if (adesso > PROVA_MASSIMA) {
        ESP_LOGE(TAG, "firmware nuovo non sano (moduli %d, web %d, rete %d): torno al precedente", s_moduli.load(), s_web > 0, rete);
        vTaskDelay(pdMS_TO_TICKS(200));
        esp_ota_mark_app_invalid_rollback_and_reboot();
    }
}
} // namespace

void salute_avvio() {
    const bool valida = s_traccia.firma == FIRMA && esp_reset_reason() != ESP_RST_POWERON;
    if (!valida) s_traccia = Traccia{FIRMA, 0, {}};
    strlcpy(s_chiesto, s_traccia.chiesto, sizeof s_chiesto);
    s_traccia.chiesto[0] = 0;
    bool non_voluto;
    s_motivo = motivo_da_chip(non_voluto);
    s_traccia.blocchi = non_voluto ? s_traccia.blocchi + 1 : 0;
    s_recupero = s_traccia.blocchi >= BLOCCHI_PER_RECUPERO;
    esp_ota_img_states_t stato;
    s_in_prova = esp_ota_get_state_partition(esp_ota_get_running_partition(), &stato) == ESP_OK && stato == ESP_OTA_IMG_PENDING_VERIFY;
    leggi_memoria();
    ESP_LOGI(TAG, "H-Buddy %s, avvio %lu, motivo: %s%s%s", sistema_versione(), s_numero, s_motivo, s_in_prova ? ", in prova" : "",
             s_annullato ? ", l'ultimo aggiornamento è stato annullato" : "");
    if (s_recupero) ESP_LOGE(TAG, "%lu blocchi di fila: modalità di recupero, solo rete, pagina e aggiornamento", s_traccia.blocchi);
}

void salute_segna_ota(uint32_t dove) {
    nvs_handle_t h;
    if (nvs_open("salute", NVS_READWRITE, &h) != ESP_OK) return;
    nvs_set_blob(h, "ota_da", esp_app_get_description()->app_elf_sha256, 32);
    nvs_set_u32(h, "ota_a", dove);
    nvs_commit(h);
    nvs_close(h);
}

void salute_ciclo() {
    const int64_t adesso = esp_timer_get_time();
    if (s_riavvia_a && adesso > s_riavvia_a) esp_restart();
    if (!s_stabile && adesso > STABILE && !s_recupero) {
        s_stabile = true;
        s_traccia.blocchi = 0;
    }
    if (s_recupero && adesso > RECUPERO_MASSIMO) {
        s_traccia.blocchi = 0;
        riavvia_tra(0, "richiesta");
    }
    if (s_in_prova) segui_prova(adesso);
    if (s_web && adesso - s_web > WEB_FERMO) {
        ESP_LOGE(TAG, "server web fermo da troppo tempo");
        esp_system_abort("server web fermo");
    }
}

void salute_web_pronto() { s_web = esp_timer_get_time(); }
void salute_moduli_pronti() { s_moduli = true; }
bool in_recupero() { return s_recupero; }
const char* riavvio_motivo() { return s_motivo; }
uint32_t riavvio_numero() { return s_numero; }
bool ota_in_prova() { return s_in_prova; }
bool ota_annullato() { return s_annullato; }

void riavvia_tra(uint32_t ms, const char* motivo) {
    strlcpy(s_traccia.chiesto, motivo, sizeof s_traccia.chiesto);
    s_riavvia_a = esp_timer_get_time() + ms * 1000LL + 1;
}
