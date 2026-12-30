// Page password: only the PBKDF2-HMAC-SHA256 fingerprint with a random salt is kept.
#include <atomic>
#include <cstring>

#include "esp_random.h"
#include "nvs.h"
#include "psa/crypto.h"
#include "system.h"

namespace {
struct Fingerprint {
    uint32_t iterations;
    uint8_t salt[16];
    uint8_t value[32];
};
constexpr uint32_t ITERATIONS = 3000; // about half a second of computing: see README
constexpr const char* KEY = "access";
std::atomic<int> s_is_set{-1};

esp_err_t derive(const char* password, const Fingerprint& i, uint8_t output[32]) {
    psa_key_derivation_operation_t op = PSA_KEY_DERIVATION_OPERATION_INIT;
    psa_status_t s = psa_key_derivation_setup(&op, PSA_ALG_PBKDF2_HMAC(PSA_ALG_SHA_256));
    if (s == PSA_SUCCESS) s = psa_key_derivation_input_integer(&op, PSA_KEY_DERIVATION_INPUT_COST, i.iterations);
    if (s == PSA_SUCCESS) s = psa_key_derivation_input_bytes(&op, PSA_KEY_DERIVATION_INPUT_SALT, i.salt, sizeof i.salt);
    if (s == PSA_SUCCESS)
        s = psa_key_derivation_input_bytes(&op, PSA_KEY_DERIVATION_INPUT_PASSWORD, reinterpret_cast<const uint8_t*>(password),
                                           strlen(password));
    if (s == PSA_SUCCESS) s = psa_key_derivation_output_bytes(&op, output, 32);
    psa_key_derivation_abort(&op);
    return s == PSA_SUCCESS ? ESP_OK : ESP_FAIL;
}

bool load(Fingerprint& i) {
    nvs_handle_t h;
    if (nvs_open("hb", NVS_READONLY, &h) != ESP_OK) return false;
    size_t n = sizeof i;
    const bool ok = nvs_get_blob(h, KEY, &i, &n) == ESP_OK && n == sizeof i;
    nvs_close(h);
    return ok;
}
} // namespace

bool access_is_set() {
    if (s_is_set < 0) {
        Fingerprint i;
        s_is_set = load(i) ? 1 : 0;
    }
    return s_is_set == 1;
}

bool access_verify(const char* password) {
    Fingerprint i;
    uint8_t computed[32];
    if (!load(i) || derive(password, i, computed) != ESP_OK) return false;
    uint8_t difference = 0;
    for (int k = 0; k < 32; k++) difference |= computed[k] ^ i.value[k];
    return difference == 0;
}

esp_err_t access_set(const char* password) {
    Fingerprint i;
    i.iterations = ITERATIONS;
    esp_fill_random(i.salt, sizeof i.salt);
    esp_err_t e = derive(password, i, i.value);
    if (e != ESP_OK) return e;
    nvs_handle_t h;
    e = nvs_open("hb", NVS_READWRITE, &h);
    if (e != ESP_OK) return e;
    e = nvs_set_blob(h, KEY, &i, sizeof i);
    if (e == ESP_OK) e = nvs_commit(h);
    nvs_close(h);
    if (e == ESP_OK) s_is_set = 1;
    return e;
}
