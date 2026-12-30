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
#include "system.h"

static void put_crash(JsonObject d) {
    // Only the summary: the full copy contains the memory, so the passwords too.
    if (esp_core_dump_image_check() != ESP_OK) return;
    auto s = std::unique_ptr<esp_core_dump_summary_t>(new (std::nothrow) esp_core_dump_summary_t);
    if (!s || esp_core_dump_get_summary(s.get()) != ESP_OK) return;
    JsonObject b = d["last_crash"].to<JsonObject>();
    char t[17];
    b["task"] = s->exc_task;
    snprintf(t, sizeof t, "0x%08lx", s->exc_pc);
    b["address"] = t;
    b["firmware"] = reinterpret_cast<const char*>(s->app_elf_sha256);
    char reason[120];
    if (esp_core_dump_get_panic_reason(reason, sizeof reason) == ESP_OK) b["reason"] = reason;
    JsonArray calls = b["calls"].to<JsonArray>();
#if CONFIG_IDF_TARGET_ARCH_XTENSA
    for (uint32_t i = 0; i < s->exc_bt_info.depth && i < 16; i++) {
        snprintf(t, sizeof t, "0x%08lx", s->exc_bt_info.bt[i]);
        calls.add(t);
    }
#else // on RISC-V the summary only gives where it came from
    snprintf(t, sizeof t, "0x%08lx", s->ex_info.ra);
    calls.add(t);
#endif
}

static void put_tasks(JsonObject d) {
    const UBaseType_t capacity = uxTaskGetNumberOfTasks() + 2;
    auto list = std::unique_ptr<TaskStatus_t[]>(new (std::nothrow) TaskStatus_t[capacity]);
    if (!list) return;
    configRUN_TIME_COUNTER_TYPE total;
    const UBaseType_t n = uxTaskGetSystemState(list.get(), capacity, &total);
    JsonArray tasks = d["tasks"].to<JsonArray>();
    for (UBaseType_t i = 0; i < n; i++) {
        JsonObject c = tasks.add<JsonObject>();
        c["name"] = JsonString(list[i].pcTaskName);
        const BaseType_t core = xTaskGetCoreID(list[i].xHandle);
        c["core"] = core == tskNO_AFFINITY ? -1 : static_cast<int>(core);
        c["priority"] = list[i].uxCurrentPriority;
        c["stack_free"] = list[i].usStackHighWaterMark;
        c["cpu_ms"] = list[i].ulRunTimeCounter / 1000;
    }
}

static const char* state_label(const esp_partition_t* p) {
    esp_ota_img_states_t s;
    if (esp_ota_get_state_partition(p, &s) != ESP_OK) return "unknown";
    switch (s) {
    case ESP_OTA_IMG_VALID: return "confirmed";
    case ESP_OTA_IMG_PENDING_VERIFY: return "on trial";
    case ESP_OTA_IMG_NEW: return "new";
    case ESP_OTA_IMG_INVALID:
    case ESP_OTA_IMG_ABORTED: return "discarded";
    default: return "loaded over the cable";
    }
}

void diagnostics_to_json(JsonObject d) {
    const esp_app_desc_t* a = esp_app_get_description();
    JsonObject f = d["firmware"].to<JsonObject>();
    f["version"] = a->version;
    f["idf"] = a->idf_ver;
    char fingerprint[17];
    esp_app_get_elf_sha256(fingerprint, sizeof fingerprint);
    f["fingerprint"] = fingerprint;
    JsonArray partitions = f["partitions"].to<JsonArray>();
    for (esp_partition_subtype_t s : {ESP_PARTITION_SUBTYPE_APP_OTA_0, ESP_PARTITION_SUBTYPE_APP_OTA_1}) {
        const esp_partition_t* p = esp_partition_find_first(ESP_PARTITION_TYPE_APP, s, nullptr);
        if (!p) continue;
        JsonObject o = partitions.add<JsonObject>();
        o["name"] = p->label;
        o["in_use"] = p == esp_ota_get_running_partition();
        o["state"] = state_label(p);
        esp_app_desc_t other;
        if (esp_ota_get_partition_description(p, &other) == ESP_OK) o["version"] = other.version;
    }

    d["boot"]["reason"] = restart_reason();
    d["boot"]["count"] = restart_count();
    d["boot"]["recovery"] = in_recovery();
    d["uptime_s"] = esp_timer_get_time() / 1000000;

    const Metrics m = metrics();
    JsonObject memory = d["memory"].to<JsonObject>();
    memory["free"] = m.free;
    memory["minimum"] = m.minimum;
    memory["block"] = m.block;
#if CONFIG_SPIRAM
    memory["psram_free"] = heap_caps_get_free_size(MALLOC_CAP_SPIRAM);
#endif
    nvs_stats_t nvs;
    if (nvs_get_stats(nullptr, &nvs) == ESP_OK) {
        memory["nvs_used"] = nvs.used_entries;
        memory["nvs_total"] = nvs.total_entries;
    }
    const NetworkData r = network_data();
    d["network"]["connected"] = r.connected;
    d["network"]["signal"] = r.rssi;
    d["network"]["error"] = r.error;
    config_to_json(with_config([](const Config& c) { return c; }), d["config"].to<JsonObject>());
    put_tasks(d);
    put_crash(d);
}
