#include "internal.h"
#include "system.h"

static esp_err_t locked_out(httpd_req_t* r, int wait_s) {
    JsonDocument d;
    d["error"] = "wait";
    d["message"] = "Too many attempts: wait a little.";
    d["wait_s"] = wait_s;
    return respond_json(r, d, "429 Too Many Requests");
}

esp_err_t api_login(httpd_req_t* r) {
    JsonDocument request, d;
    if (!read_body(r, request)) return ESP_OK;
    if (!access_is_set()) return respond_error(r, "409 Conflict", "setup", "First choose a password in the first setup.");
    if (const int wait = attempts_wait_s(r)) return locked_out(r, wait);
    const char* password = request["password"] | "";
    if (strlen(password) > 64 || !access_verify(password)) {
        const int left = attempts_wrong(r);
        if (!left) return locked_out(r, attempts_wait_s(r));
        d["error"] = "password";
        d["message"] = "Wrong password.";
        d["attempts_left"] = left;
        return respond_json(r, d, "401 Unauthorized");
    }
    attempts_reset(r);
    d["csrf"] = session_open(r)->csrf;
    return respond_json(r, d);
}

esp_err_t api_logout(httpd_req_t* r) {
    session_close(r);
    httpd_resp_set_hdr(r, "Set-Cookie", "hb=; Path=/; HttpOnly; SameSite=Strict; Max-Age=0");
    JsonDocument d;
    d.to<JsonObject>();
    return respond_json(r, d);
}
