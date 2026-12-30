#include <cstring>

#include "esp_crt_bundle.h"
#include "esp_log.h"
#include "esp_transport_ssl.h"
#include "esp_transport_ws.h"
#include "interno.h"

static const char* TAG = "assistente";
static constexpr int ATTESA_SCRITTURA_MS = 4000;

bool Collegamento::apri(const Indirizzo& a, const char*& errore) {
    chiudi();
    n_ = parziale_ = frame_ = 0;
    codice_ = 0;
    tampone_ = static_cast<char*>(malloc(TAMPONE));
    ssl_ = esp_transport_ssl_init();
    ws_ = ssl_ ? esp_transport_ws_init(ssl_) : nullptr;
    if (!tampone_ || !ws_) {
        errore = "Memoria insufficiente.";
        chiudi();
        return false;
    }
    // Certificato sempre verificato, nome compreso: nessuna opzione per saltare il controllo.
    esp_transport_ssl_crt_bundle_attach(ssl_, esp_crt_bundle_attach);
    esp_transport_ws_config_t c{};
    c.ws_path = "/api/conoscenza_casa/altoparlante";
    c.user_agent = "h-buddy";
    c.propagate_control_frames = true;
    esp_transport_ws_set_config(ws_, &c);
    if (esp_transport_connect(ws_, a.host, a.porta, 10000) >= 0) return true;

    const int stato = esp_transport_ws_get_upgrade_request_status(ws_);
    const esp_tls_error_handle_t tls = esp_transport_get_error_handle(ssl_);
    if (stato == 404) errore = "Home Assistant risponde, ma manca l'integrazione aggiornata.";
    else if (stato >= 400) errore = "Home Assistant ha rifiutato il collegamento.";
    else if (tls && tls->esp_tls_flags) errore = "Certificato non valido: collegamento rifiutato.";
    else errore = "Home Assistant non raggiungibile.";
    ESP_LOGW(TAG, "%s (http %d, tls 0x%x)", errore, stato, tls ? tls->esp_tls_error_code : 0);
    chiudi();
    return false;
}

void Collegamento::chiudi() {
    if (ws_) {
        esp_transport_close(ws_);
        esp_transport_destroy(ws_);
    }
    if (ssl_) esp_transport_destroy(ssl_);
    free(tampone_);
    ws_ = ssl_ = nullptr;
    tampone_ = nullptr;
}

bool Collegamento::manda(int opcode, const char* dati, size_t n) {
    return ws_ && esp_transport_ws_send_raw(ws_, static_cast<ws_transport_opcodes_t>(opcode | WS_TRANSPORT_OPCODES_FIN), dati, n, ATTESA_SCRITTURA_MS) >= 0;
}

bool Collegamento::manda_json(const JsonDocument& d) {
    const size_t n = measureJson(d) + 1;
    auto* t = static_cast<char*>(malloc(n));
    if (!t) return false;
    serializeJson(d, t, n);
    const bool ok = manda(WS_TRANSPORT_OPCODES_TEXT, t, n - 1);
    free(t);
    return ok;
}

bool Collegamento::manda_audio(const int16_t* pcm, size_t campioni) {
    return manda(WS_TRANSPORT_OPCODES_BINARY, reinterpret_cast<const char*>(pcm), campioni * 2);
}

bool Collegamento::manda_ping() { return manda(WS_TRANSPORT_OPCODES_PING, nullptr, 0); }

Collegamento::Arrivo Collegamento::leggi(int attesa_ms) {
    const int pronto = esp_transport_poll_read(ws_, attesa_ms);
    if (pronto == 0) return Arrivo::Niente;
    if (pronto < 0) return Arrivo::Chiuso;
    const int letti = esp_transport_read(ws_, tampone_ + parziale_, TAMPONE - 1 - parziale_, 2000);
    if (letti < 0) return Arrivo::Chiuso;
    const ws_transport_opcodes_t tipo = esp_transport_ws_get_read_opcode(ws_);
    switch (tipo) {
    case WS_TRANSPORT_OPCODES_PING: return manda(WS_TRANSPORT_OPCODES_PONG, tampone_ + parziale_, letti) ? Arrivo::Niente : Arrivo::Chiuso;
    case WS_TRANSPORT_OPCODES_PONG: return Arrivo::Pong;
    case WS_TRANSPORT_OPCODES_CLOSE:
        if (letti >= 2) codice_ = static_cast<uint8_t>(tampone_[parziale_]) << 8 | static_cast<uint8_t>(tampone_[parziale_ + 1]);
        return Arrivo::Chiuso;
    case WS_TRANSPORT_OPCODES_BINARY:
        n_ = letti;
        return letti ? Arrivo::Audio : Arrivo::Niente;
    case WS_TRANSPORT_OPCODES_TEXT:
    case WS_TRANSPORT_OPCODES_CONT:
        parziale_ += letti;
        if (parziale_ >= TAMPONE - 1) { // oltre il limite concordato: qualcosa non va, meglio ripartire
            ESP_LOGE(TAG, "messaggio troppo lungo");
            return Arrivo::Chiuso;
        }
        frame_ += letti;
        if (frame_ < static_cast<size_t>(esp_transport_ws_get_read_payload_len(ws_))) return Arrivo::Niente;
        frame_ = 0;
        if (!esp_transport_ws_get_fin_flag(ws_)) return Arrivo::Niente;
        n_ = parziale_;
        tampone_[n_] = 0;
        parziale_ = 0;
        return Arrivo::Testo;
    default: return Arrivo::Niente;
    }
}
