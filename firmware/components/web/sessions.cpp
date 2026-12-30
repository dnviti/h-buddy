#include <cstdio>
#include <cstring>

#include "esp_random.h"
#include "esp_timer.h"
#include "internal.h"
#include "lwip/sockets.h"
#include "system.h"

namespace {
constexpr int SESSIONS = 6;
constexpr int ADDRESSES = 8;
constexpr int ATTEMPTS = 5;
Session s_sessions[SESSIONS];
char s_csrf_setup[33];
struct Attempts {
    uint32_t ip;
    uint8_t wrong;
    uint8_t lockouts; // lockouts in a row: each one doubles the wait
    int64_t free_from;
    int64_t last;
} s_attempts[ADDRESSES];

void random_text(char text[33]) {
    uint8_t b[16];
    esp_fill_random(b, sizeof b);
    for (int i = 0; i < 16; i++) snprintf(text + 2 * i, 3, "%02x", b[i]);
}

bool equal(const char* a, const char* b) { // constant time
    if (strlen(a) != 32 || strlen(b) != 32) return false;
    uint8_t d = 0;
    for (int i = 0; i < 32; i++) d |= a[i] ^ b[i];
    return d == 0;
}

int64_t session_us() {
    return with_config([](const Config& c) { return c.session_min; }) * 60000000LL;
}

Attempts& attempts_of(httpd_req_t* r) {
    sockaddr_in peer{};
    socklen_t n = sizeof peer;
    getpeername(httpd_req_to_sockfd(r), reinterpret_cast<sockaddr*>(&peer), &n);
    const uint32_t ip = peer.sin_addr.s_addr;
    Attempts* oldest = &s_attempts[0];
    for (Attempts& p : s_attempts) {
        if (p.ip == ip) return p;
        if (p.last < oldest->last) oldest = &p;
    }
    *oldest = Attempts{ip, 0, 0, 0, 0};
    return *oldest;
}
} // namespace

Session* session_of(httpd_req_t* r) {
    char cookie[40];
    size_t n = sizeof cookie;
    if (httpd_req_get_cookie_val(r, "hb", cookie, &n) != ESP_OK) return nullptr;
    const int64_t now = esp_timer_get_time();
    for (Session& s : s_sessions)
        if (s.expires_us > now && equal(s.cookie, cookie)) {
            s.expires_us = now + session_us();
            return &s;
        }
    return nullptr;
}

const Session* session_open(httpd_req_t* r) {
    Session* s = &s_sessions[0];
    for (Session& x : s_sessions)
        if (x.expires_us < s->expires_us) s = &x;
    random_text(s->cookie);
    random_text(s->csrf);
    s->expires_us = esp_timer_get_time() + session_us();
    static char line[96]; // must live until the response is sent; the server has a single task
    snprintf(line, sizeof line, "hb=%s; Path=/; HttpOnly; SameSite=Strict", s->cookie);
    httpd_resp_set_hdr(r, "Set-Cookie", line);
    return s;
}

void session_close(httpd_req_t* r) {
    if (Session* s = session_of(r)) *s = Session{};
}

void sessions_close_all() {
    for (Session& s : s_sessions) s = Session{};
}

bool session_active(const char* cookie) {
    for (const Session& s : s_sessions)
        if (s.expires_us > esp_timer_get_time() && equal(s.cookie, cookie)) return true;
    return false;
}

const char* csrf_setup() {
    if (!s_csrf_setup[0]) random_text(s_csrf_setup);
    return s_csrf_setup;
}

bool csrf_valid(httpd_req_t* r, const Session* s) {
    char token[40];
    if (httpd_req_get_hdr_value_str(r, "X-CSRF", token, sizeof token) != ESP_OK) return false;
    return equal(token, s ? s->csrf : csrf_setup());
}

int attempts_wait_s(httpd_req_t* r) {
    const int64_t left = attempts_of(r).free_from - esp_timer_get_time();
    return left > 0 ? static_cast<int>(left / 1000000) + 1 : 0;
}

int attempts_wrong(httpd_req_t* r) {
    Attempts& p = attempts_of(r);
    p.last = esp_timer_get_time();
    if (++p.wrong < ATTEMPTS) return ATTEMPTS - p.wrong;
    p.wrong = 0;
    const int64_t wait_s = 60LL << (p.lockouts < 5 ? p.lockouts++ : 5); // from 1 to 32 minutes
    p.free_from = p.last + wait_s * 1000000;
    return 0;
}

void attempts_reset(httpd_req_t* r) { attempts_of(r) = Attempts{}; }
