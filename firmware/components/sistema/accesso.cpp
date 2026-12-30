// Password della pagina: si conserva solo l'impronta PBKDF2-HMAC-SHA256 con sale casuale.
#include <atomic>
#include <cstring>

#include "esp_random.h"
#include "nvs.h"
#include "psa/crypto.h"
#include "sistema.h"

namespace {
struct Impronta {
    uint32_t giri;
    uint8_t sale[16];
    uint8_t valore[32];
};
constexpr uint32_t GIRI = 3000; // circa mezzo secondo di calcolo: vedi README
constexpr const char* CHIAVE = "accesso";
std::atomic<int> s_impostata{-1};

esp_err_t deriva(const char* password, const Impronta& i, uint8_t uscita[32]) {
    psa_key_derivation_operation_t op = PSA_KEY_DERIVATION_OPERATION_INIT;
    psa_status_t s = psa_key_derivation_setup(&op, PSA_ALG_PBKDF2_HMAC(PSA_ALG_SHA_256));
    if (s == PSA_SUCCESS) s = psa_key_derivation_input_integer(&op, PSA_KEY_DERIVATION_INPUT_COST, i.giri);
    if (s == PSA_SUCCESS) s = psa_key_derivation_input_bytes(&op, PSA_KEY_DERIVATION_INPUT_SALT, i.sale, sizeof i.sale);
    if (s == PSA_SUCCESS)
        s = psa_key_derivation_input_bytes(&op, PSA_KEY_DERIVATION_INPUT_PASSWORD, reinterpret_cast<const uint8_t*>(password),
                                           strlen(password));
    if (s == PSA_SUCCESS) s = psa_key_derivation_output_bytes(&op, uscita, 32);
    psa_key_derivation_abort(&op);
    return s == PSA_SUCCESS ? ESP_OK : ESP_FAIL;
}

bool leggi(Impronta& i) {
    nvs_handle_t h;
    if (nvs_open("alto", NVS_READONLY, &h) != ESP_OK) return false;
    size_t n = sizeof i;
    const bool ok = nvs_get_blob(h, CHIAVE, &i, &n) == ESP_OK && n == sizeof i;
    nvs_close(h);
    return ok;
}
} // namespace

bool accesso_impostato() {
    if (s_impostata < 0) {
        Impronta i;
        s_impostata = leggi(i) ? 1 : 0;
    }
    return s_impostata == 1;
}

bool accesso_verifica(const char* password) {
    Impronta i;
    uint8_t calcolata[32];
    if (!leggi(i) || deriva(password, i, calcolata) != ESP_OK) return false;
    uint8_t diversi = 0;
    for (int k = 0; k < 32; k++) diversi |= calcolata[k] ^ i.valore[k];
    return diversi == 0;
}

esp_err_t accesso_imposta(const char* password) {
    Impronta i;
    i.giri = GIRI;
    esp_fill_random(i.sale, sizeof i.sale);
    esp_err_t e = deriva(password, i, i.valore);
    if (e != ESP_OK) return e;
    nvs_handle_t h;
    e = nvs_open("alto", NVS_READWRITE, &h);
    if (e != ESP_OK) return e;
    e = nvs_set_blob(h, CHIAVE, &i, sizeof i);
    if (e == ESP_OK) e = nvs_commit(h);
    nvs_close(h);
    if (e == ESP_OK) s_impostata = 1;
    return e;
}
