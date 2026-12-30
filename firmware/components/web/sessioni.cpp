#include <cstdio>
#include <cstring>

#include "esp_random.h"
#include "esp_timer.h"
#include "interno.h"
#include "lwip/sockets.h"
#include "sistema.h"

namespace {
constexpr int SESSIONI = 6;
constexpr int INDIRIZZI = 8;
constexpr int TENTATIVI = 5;
Sessione s_sessioni[SESSIONI];
char s_csrf_configurazione[33];
struct Prove {
    uint32_t ip;
    uint8_t sbagliate;
    uint8_t blocchi; // blocchi di fila: ognuno raddoppia l'attesa
    int64_t libero_da;
    int64_t ultima;
} s_prove[INDIRIZZI];

void casuale(char testo[33]) {
    uint8_t b[16];
    esp_fill_random(b, sizeof b);
    for (int i = 0; i < 16; i++) snprintf(testo + 2 * i, 3, "%02x", b[i]);
}

bool uguali(const char* a, const char* b) { // tempo costante
    if (strlen(a) != 32 || strlen(b) != 32) return false;
    uint8_t d = 0;
    for (int i = 0; i < 32; i++) d |= a[i] ^ b[i];
    return d == 0;
}

int64_t durata_us() {
    return con_config([](const Config& c) { return c.durata_min; }) * 60000000LL;
}

Prove& prove_di(httpd_req_t* r) {
    sockaddr_in chi{};
    socklen_t n = sizeof chi;
    getpeername(httpd_req_to_sockfd(r), reinterpret_cast<sockaddr*>(&chi), &n);
    const uint32_t ip = chi.sin_addr.s_addr;
    Prove* vecchia = &s_prove[0];
    for (Prove& p : s_prove) {
        if (p.ip == ip) return p;
        if (p.ultima < vecchia->ultima) vecchia = &p;
    }
    *vecchia = Prove{ip, 0, 0, 0, 0};
    return *vecchia;
}
} // namespace

Sessione* sessione_di(httpd_req_t* r) {
    char cookie[40];
    size_t n = sizeof cookie;
    if (httpd_req_get_cookie_val(r, "alto", cookie, &n) != ESP_OK) return nullptr;
    const int64_t adesso = esp_timer_get_time();
    for (Sessione& s : s_sessioni)
        if (s.scade_us > adesso && uguali(s.cookie, cookie)) {
            s.scade_us = adesso + durata_us();
            return &s;
        }
    return nullptr;
}

const Sessione* sessione_apri(httpd_req_t* r) {
    Sessione* s = &s_sessioni[0];
    for (Sessione& x : s_sessioni)
        if (x.scade_us < s->scade_us) s = &x;
    casuale(s->cookie);
    casuale(s->csrf);
    s->scade_us = esp_timer_get_time() + durata_us();
    static char riga[96]; // deve vivere fino all'invio della risposta; il server ha un solo compito
    snprintf(riga, sizeof riga, "alto=%s; Path=/; HttpOnly; SameSite=Strict", s->cookie);
    httpd_resp_set_hdr(r, "Set-Cookie", riga);
    return s;
}

void sessione_chiudi(httpd_req_t* r) {
    if (Sessione* s = sessione_di(r)) *s = Sessione{};
}

void sessioni_chiudi_tutte() {
    for (Sessione& s : s_sessioni) s = Sessione{};
}

bool sessione_attiva(const char* cookie) {
    for (const Sessione& s : s_sessioni)
        if (s.scade_us > esp_timer_get_time() && uguali(s.cookie, cookie)) return true;
    return false;
}

const char* csrf_configurazione() {
    if (!s_csrf_configurazione[0]) casuale(s_csrf_configurazione);
    return s_csrf_configurazione;
}

bool csrf_giusto(httpd_req_t* r, const Sessione* s) {
    char token[40];
    if (httpd_req_get_hdr_value_str(r, "X-CSRF", token, sizeof token) != ESP_OK) return false;
    return uguali(token, s ? s->csrf : csrf_configurazione());
}

int tentativi_attesa_s(httpd_req_t* r) {
    const int64_t manca = prove_di(r).libero_da - esp_timer_get_time();
    return manca > 0 ? static_cast<int>(manca / 1000000) + 1 : 0;
}

int tentativi_sbagliato(httpd_req_t* r) {
    Prove& p = prove_di(r);
    p.ultima = esp_timer_get_time();
    if (++p.sbagliate < TENTATIVI) return TENTATIVI - p.sbagliate;
    p.sbagliate = 0;
    const int64_t attesa_s = 60LL << (p.blocchi < 5 ? p.blocchi++ : 5); // da 1 a 32 minuti
    p.libero_da = p.ultima + attesa_s * 1000000;
    return 0;
}

void tentativi_azzera(httpd_req_t* r) { prove_di(r) = Prove{}; }
