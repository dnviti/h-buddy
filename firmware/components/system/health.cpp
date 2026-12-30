// Boots: reason, count, recovery mode; a new firmware is confirmed only once its health is verified.
#include <atomic>
#include <cstring>

#include "esp_heap_caps.h"
#include "esp_log.h"
#include "esp_ota_ops.h"
#include "esp_system.h"
#include "esp_timer.h"
#include "health.h"
#include "nvs.h"
#include "persist.h"
#include "system.h"

static const char* TAG = "health";

namespace {
constexpr uint32_t SIGNATURE = 0x53414c55;
constexpr int CRASHES_FOR_RECOVERY = 4;
constexpr int64_t S = 1000000;
constexpr int64_t STABLE = 90 * S;     // beyond this the boot counts as successful
constexpr int64_t TRIAL_MIN = 30 * S;  // a new firmware is not confirmed earlier
constexpr int64_t TRIAL_MAX = 300 * S; // and if it is not healthy by then, the previous one comes back
constexpr int64_t WEB_STUCK = 180 * S;
constexpr int64_t RECOVERY_MAX = 3600 * S; // then it tries the normal start again
constexpr uint32_t HEALTHY_MEMORY = 20 * 1024;

struct Trace {
    uint32_t signature;
    uint32_t crashes; // unwanted restarts in a row
    char requested[16];
};
KEPT_AFTER_RESTART Trace s_trace;

bool s_recovery = false, s_on_trial = false, s_rolled_back = false, s_stable = false;
const char* s_reason = "other";
char s_requested[16];
uint32_t s_number = 0;
std::atomic<int64_t> s_web{0}, s_restart_at{0};
std::atomic<bool> s_modules{false};

const char* reason_from_chip(bool& unwanted) {
    unwanted = true;
    switch (esp_reset_reason()) {
    case ESP_RST_PANIC: return "error";
    case ESP_RST_INT_WDT:
    case ESP_RST_TASK_WDT:
    case ESP_RST_WDT: return "watchdog";
    case ESP_RST_BROWNOUT: return "brownout";
    default: break;
    }
    unwanted = false;
    if (esp_reset_reason() == ESP_RST_POWERON) return "power_on";
    if (esp_reset_reason() == ESP_RST_SW && s_requested[0]) return s_requested;
    return "other";
}

void load_memory() {
    nvs_handle_t h;
    if (nvs_open("health", NVS_READWRITE, &h) != ESP_OK) return;
    nvs_get_u32(h, "boots", &s_number);
    nvs_set_u32(h, "boots", ++s_number);
    // Discarded = the firmware that loaded the update is still running, and not from the partition just written.
    // Both are needed: the same file can be loaded again, or the board can be written over the cable after an update.
    uint8_t before[32];
    size_t n = sizeof before;
    uint32_t address = 0;
    s_rolled_back = nvs_get_blob(h, "ota_from", before, &n) == ESP_OK && !memcmp(before, esp_app_get_description()->app_elf_sha256, 32) &&
                  nvs_get_u32(h, "ota_to", &address) == ESP_OK && address != esp_ota_get_running_partition()->address;
    nvs_commit(h);
    nvs_close(h);
}

void follow_trial(int64_t now) {
    const NetworkData r = network_data();
    const bool network = r.connected || (r.portal && !access_is_set());
    const bool healthy = now > TRIAL_MIN && s_modules && s_web && now - s_web < 30 * S && network &&
                      heap_caps_get_free_size(MALLOC_CAP_INTERNAL | MALLOC_CAP_8BIT) > HEALTHY_MEMORY;
    if (healthy) {
        esp_ota_mark_app_valid_cancel_rollback();
        s_on_trial = false;
        ESP_LOGI(TAG, "new firmware confirmed");
    } else if (now > TRIAL_MAX) {
        ESP_LOGE(TAG, "new firmware not healthy (modules %d, web %d, network %d): going back to the previous one", s_modules.load(), s_web > 0, network);
        vTaskDelay(pdMS_TO_TICKS(200));
        esp_ota_mark_app_invalid_rollback_and_reboot();
    }
}
} // namespace

void health_start() {
    const bool valid = s_trace.signature == SIGNATURE && esp_reset_reason() != ESP_RST_POWERON;
    if (!valid) s_trace = Trace{SIGNATURE, 0, {}};
    strlcpy(s_requested, s_trace.requested, sizeof s_requested);
    s_trace.requested[0] = 0;
    bool unwanted;
    s_reason = reason_from_chip(unwanted);
    s_trace.crashes = unwanted ? s_trace.crashes + 1 : 0;
    s_recovery = s_trace.crashes >= CRASHES_FOR_RECOVERY;
    esp_ota_img_states_t state;
    s_on_trial = esp_ota_get_state_partition(esp_ota_get_running_partition(), &state) == ESP_OK && state == ESP_OTA_IMG_PENDING_VERIFY;
    load_memory();
    ESP_LOGI(TAG, "H-Buddy %s, boot %lu, reason: %s%s%s", system_version(), s_number, s_reason, s_on_trial ? ", on trial" : "",
             s_rolled_back ? ", the last update was rolled back" : "");
    if (s_recovery) ESP_LOGE(TAG, "%lu crashes in a row: recovery mode, only network, page and update", s_trace.crashes);
}

void health_mark_ota(uint32_t address) {
    nvs_handle_t h;
    if (nvs_open("health", NVS_READWRITE, &h) != ESP_OK) return;
    nvs_set_blob(h, "ota_from", esp_app_get_description()->app_elf_sha256, 32);
    nvs_set_u32(h, "ota_to", address);
    nvs_commit(h);
    nvs_close(h);
}

void health_loop() {
    const int64_t now = esp_timer_get_time();
    if (s_restart_at && now > s_restart_at) esp_restart();
    if (!s_stable && now > STABLE && !s_recovery) {
        s_stable = true;
        s_trace.crashes = 0;
    }
    if (s_recovery && now > RECOVERY_MAX) {
        s_trace.crashes = 0;
        restart_in(0, "requested");
    }
    if (s_on_trial) follow_trial(now);
    if (s_web && now - s_web > WEB_STUCK) {
        ESP_LOGE(TAG, "web server stuck for too long");
        esp_system_abort("web server stuck");
    }
}

void health_web_ready() { s_web = esp_timer_get_time(); }
void health_modules_ready() { s_modules = true; }
bool in_recovery() { return s_recovery; }
const char* restart_reason() { return s_reason; }
uint32_t restart_count() { return s_number; }
bool ota_on_trial() { return s_on_trial; }
bool ota_rolled_back() { return s_rolled_back; }

void restart_in(uint32_t ms, const char* reason) {
    strlcpy(s_trace.requested, reason, sizeof s_trace.requested);
    s_restart_at = esp_timer_get_time() + ms * 1000LL + 1;
}
