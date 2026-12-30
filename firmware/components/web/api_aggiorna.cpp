#include <algorithm>
#include <memory>

#include "esp_log.h"
#include "interno.h"
#include "sistema.h"

namespace {
struct Destinazione {
    esp_err_t (*inizia)(size_t, const char**);
    esp_err_t (*scrivi)(const uint8_t*, size_t, const char**);
    esp_err_t (*finisci)(const char**);
    void (*annulla)();
};
constexpr Destinazione FIRMWARE{ota_inizia, ota_scrivi, ota_finisci, ota_annulla};
constexpr Destinazione MODELLI{modelli_inizia, modelli_scrivi, modelli_finisci, modelli_annulla};

// Il file arriva in un compito a parte: intanto la pagina continua a rispondere.
void ricevi(void* arg) {
    auto* r = static_cast<httpd_req_t*>(arg);
    const auto& dove = *static_cast<const Destinazione*>(r->user_ctx);
    constexpr size_t PEZZO = 2048;
    std::unique_ptr<uint8_t[]> pezzo(new (std::nothrow) uint8_t[PEZZO]);
    const char* messaggio = "Memoria insufficiente: riprova.";
    esp_err_t e = pezzo ? ESP_OK : ESP_ERR_NO_MEM;
    size_t mancano = r->content_len, pieni = 0;
    int attese = 0;
    while (e == ESP_OK && mancano) {
        const int n = httpd_req_recv(r, reinterpret_cast<char*>(pezzo.get()) + pieni, std::min(mancano, PEZZO - pieni));
        if (n == HTTPD_SOCK_ERR_TIMEOUT && ++attese < 4) continue;
        if (n <= 0) {
            messaggio = "Invio interrotto.";
            e = ESP_FAIL;
            break;
        }
        attese = 0;
        mancano -= n;
        pieni += n;
        if (mancano && pieni < PEZZO) continue; // pezzi interi: meno scritture, e l'inizio del file si controlla tutto insieme
        e = dove.scrivi(pezzo.get(), pieni, &messaggio);
        pieni = 0;
    }
    if (e == ESP_OK) e = dove.finisci(&messaggio);
    if (e == ESP_OK) {
        JsonDocument d;
        d.to<JsonObject>();
        rispondi_json(r, d);
    } else {
        ESP_LOGW("web", "aggiornamento rifiutato: %s", messaggio);
        dove.annulla();
        httpd_resp_set_hdr(r, "Connection", "close");
        rispondi_errore(r, "400 Bad Request", "aggiornamento", messaggio);
        if (mancano) httpd_sess_trigger_close(r->handle, httpd_req_to_sockfd(r));
    }
    pezzo.reset();
    httpd_req_async_handler_complete(r);
    vTaskDelete(nullptr);
}

esp_err_t aggiorna(httpd_req_t* r, const Destinazione& dove) {
    const char* messaggio;
    if (dove.inizia(r->content_len, &messaggio) != ESP_OK) {
        rispondi_errore(r, "400 Bad Request", "aggiornamento", messaggio);
        return ESP_FAIL;
    }
    httpd_req_t* copia;
    if (httpd_req_async_handler_begin(r, &copia) == ESP_OK) {
        copia->user_ctx = const_cast<Destinazione*>(&dove);
        if (xTaskCreatePinnedToCore(ricevi, "aggiorna", 4608, copia, 4, nullptr, CORE_RETE) == pdPASS) return ESP_OK;
        httpd_req_async_handler_complete(copia);
    }
    dove.annulla();
    rispondi_errore(r, "503 Service Unavailable", "memoria", "Memoria insufficiente: riprova.");
    return ESP_FAIL;
}
} // namespace

esp_err_t api_aggiorna(httpd_req_t* r) { return aggiorna(r, FIRMWARE); }
esp_err_t api_aggiorna_modelli(httpd_req_t* r) { return aggiorna(r, MODELLI); }
