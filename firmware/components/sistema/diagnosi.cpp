#include <cstdio>
#include <memory>

#include "esp_app_desc.h"
#include "esp_core_dump.h"
#include "esp_heap_caps.h"
#include "esp_ota_ops.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "nvs.h"
#include "sistema.h"

static void metti_blocco(JsonObject d) {
    // Solo il riassunto: la copia completa contiene la memoria, quindi anche le password.
    if (esp_core_dump_image_check() != ESP_OK) return;
    auto s = std::unique_ptr<esp_core_dump_summary_t>(new (std::nothrow) esp_core_dump_summary_t);
    if (!s || esp_core_dump_get_summary(s.get()) != ESP_OK) return;
    JsonObject b = d["ultimo_blocco"].to<JsonObject>();
    char t[17];
    b["compito"] = s->exc_task;
    snprintf(t, sizeof t, "0x%08lx", s->exc_pc);
    b["indirizzo"] = t;
    b["firmware"] = reinterpret_cast<const char*>(s->app_elf_sha256);
    char motivo[120];
    if (esp_core_dump_get_panic_reason(motivo, sizeof motivo) == ESP_OK) b["motivo"] = motivo;
    JsonArray chiamate = b["chiamate"].to<JsonArray>();
#if CONFIG_IDF_TARGET_ARCH_XTENSA
    for (uint32_t i = 0; i < s->exc_bt_info.depth && i < 16; i++) {
        snprintf(t, sizeof t, "0x%08lx", s->exc_bt_info.bt[i]);
        chiamate.add(t);
    }
#else // su RISC-V il riassunto dà solo da dove si veniva
    snprintf(t, sizeof t, "0x%08lx", s->ex_info.ra);
    chiamate.add(t);
#endif
}

static void metti_compiti(JsonObject d) {
    const UBaseType_t quanti = uxTaskGetNumberOfTasks() + 2;
    auto lista = std::unique_ptr<TaskStatus_t[]>(new (std::nothrow) TaskStatus_t[quanti]);
    if (!lista) return;
    configRUN_TIME_COUNTER_TYPE totale;
    const UBaseType_t n = uxTaskGetSystemState(lista.get(), quanti, &totale);
    JsonArray compiti = d["compiti"].to<JsonArray>();
    for (UBaseType_t i = 0; i < n; i++) {
        JsonObject c = compiti.add<JsonObject>();
        c["nome"] = JsonString(lista[i].pcTaskName);
        const BaseType_t nucleo = xTaskGetCoreID(lista[i].xHandle);
        c["core"] = nucleo == tskNO_AFFINITY ? -1 : static_cast<int>(nucleo);
        c["priorita"] = lista[i].uxCurrentPriority;
        c["pila_libera"] = lista[i].usStackHighWaterMark;
        c["cpu_ms"] = lista[i].ulRunTimeCounter / 1000;
    }
}

static const char* nome_stato(const esp_partition_t* p) {
    esp_ota_img_states_t s;
    if (esp_ota_get_state_partition(p, &s) != ESP_OK) return "sconosciuta";
    switch (s) {
    case ESP_OTA_IMG_VALID: return "confermata";
    case ESP_OTA_IMG_PENDING_VERIFY: return "in prova";
    case ESP_OTA_IMG_NEW: return "nuova";
    case ESP_OTA_IMG_INVALID:
    case ESP_OTA_IMG_ABORTED: return "scartata";
    default: return "caricata dal cavo";
    }
}

void diagnosi_in_json(JsonObject d) {
    const esp_app_desc_t* a = esp_app_get_description();
    JsonObject f = d["firmware"].to<JsonObject>();
    f["versione"] = a->version;
    f["idf"] = a->idf_ver;
    char impronta[17];
    esp_app_get_elf_sha256(impronta, sizeof impronta);
    f["impronta"] = impronta;
    JsonArray partizioni = f["partizioni"].to<JsonArray>();
    for (esp_partition_subtype_t s : {ESP_PARTITION_SUBTYPE_APP_OTA_0, ESP_PARTITION_SUBTYPE_APP_OTA_1}) {
        const esp_partition_t* p = esp_partition_find_first(ESP_PARTITION_TYPE_APP, s, nullptr);
        if (!p) continue;
        JsonObject o = partizioni.add<JsonObject>();
        o["nome"] = p->label;
        o["in_uso"] = p == esp_ota_get_running_partition();
        o["stato"] = nome_stato(p);
        esp_app_desc_t altra;
        if (esp_ota_get_partition_description(p, &altra) == ESP_OK) o["versione"] = altra.version;
    }

    d["avvio"]["motivo"] = riavvio_motivo();
    d["avvio"]["numero"] = riavvio_numero();
    d["avvio"]["recupero"] = in_recupero();
    d["acceso_da_s"] = esp_timer_get_time() / 1000000;

    const Misure m = misure();
    JsonObject memoria = d["memoria"].to<JsonObject>();
    memoria["libera"] = m.libera;
    memoria["minima"] = m.minima;
    memoria["blocco"] = m.blocco;
#if CONFIG_SPIRAM
    memoria["psram_libera"] = heap_caps_get_free_size(MALLOC_CAP_SPIRAM);
#endif
    nvs_stats_t nvs;
    if (nvs_get_stats(nullptr, &nvs) == ESP_OK) {
        memoria["nvs_usate"] = nvs.used_entries;
        memoria["nvs_totali"] = nvs.total_entries;
    }
    const DatiRete r = rete_dati();
    d["rete"]["collegata"] = r.collegata;
    d["rete"]["segnale"] = r.rssi;
    d["rete"]["errore"] = r.errore;
    config_in_json(con_config([](const Config& c) { return c; }), d["configurazione"].to<JsonObject>());
    metti_compiti(d);
    metti_blocco(d);
}
