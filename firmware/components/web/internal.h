// Common parts of the web server. All functions run in the server task, except where written.
#pragma once

#include <ArduinoJson.h>

#include "esp_http_server.h"

// ---- access required by a route
enum class Access : uint8_t {
    Free,
    Session, // needs a session; for writes the token too
    Setup    // like Session, but until there is a password it answers everyone
};
struct Route {
    const char* path;
    httpd_method_t method;
    Access access;
    esp_err_t (*function)(httpd_req_t* r);
};
esp_err_t handle_route(httpd_req_t* r); // user_ctx = Route

// ---- sessions (sessions.cpp)
struct Session {
    char cookie[33];
    char csrf[33];
    int64_t expires_us; // 0 = free
};
Session* session_of(httpd_req_t* r); // nullptr if missing or expired; otherwise extends it
const Session* session_open(httpd_req_t* r); // also adds the cookie to the response
void session_close(httpd_req_t* r);
void sessions_close_all();
bool session_active(const char* cookie);
const char* csrf_setup();
bool csrf_valid(httpd_req_t* r, const Session* s);
// Password attempts, counted by the address of the caller.
int attempts_wait_s(httpd_req_t* r); // 0 = may try
int attempts_wrong(httpd_req_t* r); // how many are left before the lockout
void attempts_reset(httpd_req_t* r);

// ---- responses (responses.cpp)
esp_err_t respond_json(httpd_req_t* r, const JsonDocument& d, const char* status = "200 OK");
esp_err_t respond_error(httpd_req_t* r, const char* status, const char* code, const char* message);
// Reads the body as a JSON object. If it returns false it has already responded.
bool read_body(httpd_req_t* r, JsonDocument& d);
class ChunkedWriter { // suitable for serializeJson: sends in chunks, without keeping the whole response in memory
public:
    explicit ChunkedWriter(httpd_req_t* r) : r_(r) {}
    size_t write(uint8_t c) { return write(&c, 1); }
    size_t write(const uint8_t* data, size_t n);
    esp_err_t finish();

private:
    httpd_req_t* r_;
    size_t n_ = 0;
    esp_err_t result_ = ESP_OK;
    char chunk_[512];
};

// ---- routes
esp_err_t api_login(httpd_req_t* r);
esp_err_t api_logout(httpd_req_t* r);
esp_err_t api_status(httpd_req_t* r);
esp_err_t api_log(httpd_req_t* r);
esp_err_t api_diagnostics(httpd_req_t* r);
esp_err_t api_config_read(httpd_req_t* r);
esp_err_t api_config_change(httpd_req_t* r);
esp_err_t api_networks(httpd_req_t* r);
esp_err_t api_pair(httpd_req_t* r);
esp_err_t api_forget(httpd_req_t* r);
esp_err_t api_ask(httpd_req_t* r);
esp_err_t api_command(httpd_req_t* r);
esp_err_t api_update(httpd_req_t* r);        // firmware
esp_err_t api_update_models(httpd_req_t* r); // voice models
esp_err_t api_bluetooth_scan(httpd_req_t* r); // only with CONFIG_HB_BLUETOOTH
esp_err_t api_bluetooth_pair(httpd_req_t* r);
esp_err_t api_bluetooth_forget(httpd_req_t* r);

// ---- live (live.cpp)
esp_err_t live_before(httpd_req_t* r); // check before accepting the WebSocket
esp_err_t live_message(httpd_req_t* r);
void live_start(httpd_handle_t server);

// ---- check of the requested name (server.cpp): stops DNS rebinding
bool host_valid(httpd_req_t* r);
bool origin_valid(httpd_req_t* r);
