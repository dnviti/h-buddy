#include <cstring>

#include "esp_log.h"
#include "esp_timer.h"
#include "internal.h"
#include "system.h"
#include "ui/generated/page.h"
#include "web.h"

static const char* TAG = "web";

extern const uint8_t PAGE_BEGIN[] asm("_binary_page_html_gz_start");
extern const uint8_t PAGE_END[] asm("_binary_page_html_gz_end");

static bool same_host(const char* requested, const char* mine, bool with_local) {
    const size_t n = strlen(mine);
    if (!n || strncasecmp(requested, mine, n)) return false;
    requested += n;
    if (with_local && !strncasecmp(requested, ".local", 6)) requested += 6;
    if (*requested == '.') requested++;
    return !*requested || !strcmp(requested, ":80");
}

static bool is_my_host(const char* host) {
    const NetworkData d = network_data();
    return same_host(host, d.ip, false) || same_host(host, d.hostname, true) || (d.portal && same_host(host, "192.168.4.1", false));
}

bool host_valid(httpd_req_t* r) {
    char host[72];
    return httpd_req_get_hdr_value_str(r, "Host", host, sizeof host) == ESP_OK && is_my_host(host);
}

bool origin_valid(httpd_req_t* r) {
    char origin[80];
    return httpd_req_get_hdr_value_str(r, "Origin", origin, sizeof origin) == ESP_OK && !strncmp(origin, "http://", 7) && is_my_host(origin + 7);
}

static esp_err_t page(httpd_req_t* r) {
    char etag[40];
    httpd_resp_set_hdr(r, "ETag", PAGE_ETAG);
    httpd_resp_set_hdr(r, "Cache-Control", "no-cache");
    if (httpd_req_get_hdr_value_str(r, "If-None-Match", etag, sizeof etag) == ESP_OK && !strcmp(etag, PAGE_ETAG)) {
        httpd_resp_set_status(r, "304 Not Modified");
        return httpd_resp_send(r, nullptr, 0);
    }
    httpd_resp_set_type(r, PAGE_TYPE);
    httpd_resp_set_hdr(r, "Content-Encoding", PAGE_ENCODING);
    httpd_resp_set_hdr(r, "Content-Security-Policy", PAGE_CSP);
    return httpd_resp_send(r, reinterpret_cast<const char*>(PAGE_BEGIN), PAGE_END - PAGE_BEGIN);
}

static esp_err_t page_or_portal(httpd_req_t* r) {
    if (!strcmp(r->uri, "/") || !strncmp(r->uri, "/?", 2)) return page(r);
    if (strncmp(r->uri, "/api/", 5) && network_data().portal) return page(r);
    return respond_error(r, "404 Not Found", "not_found", "Page not found.");
}

esp_err_t handle_route(httpd_req_t* r) {
    const Route& route = *static_cast<const Route*>(r->user_ctx);
    httpd_resp_set_hdr(r, "X-Content-Type-Options", "nosniff");
    if (!host_valid(r)) {
        if (r->method == HTTP_GET && network_data().portal) { // the phone is checking whether there is internet
            httpd_resp_set_status(r, "302 Found");
            httpd_resp_set_hdr(r, "Location", "http://192.168.4.1/");
            httpd_resp_set_hdr(r, "Cache-Control", "no-store");
            return httpd_resp_send(r, nullptr, 0);
        }
        httpd_resp_set_hdr(r, "Connection", "close");
        respond_error(r, "421 Misdirected Request", "host", "Open the page with the address or the name of H-Buddy.");
        return ESP_FAIL;
    }
    if (!strncmp(r->uri, "/api/", 5)) httpd_resp_set_hdr(r, "Cache-Control", "no-store");
    if (route.access == Access::Free) return route.function(r);

    const bool is_open = route.access == Access::Setup && !access_is_set();
    const Session* s = session_of(r);
    if (!s && !is_open) {
        JsonDocument d;
        d["error"] = "session";
        d["message"] = "Login needed.";
        d["name"] = with_config([](const Config& c) { return JsonString(c.name); });
        respond_json(r, d, "401 Unauthorized");
        return r->content_len ? ESP_FAIL : ESP_OK; // ESP_FAIL closes the connection: the body has not been read
    }
    if (r->method != HTTP_GET && !csrf_valid(r, s)) {
        respond_error(r, "403 Forbidden", "csrf", "Page expired: reload it.");
        return r->content_len ? ESP_FAIL : ESP_OK;
    }
    return route.function(r);
}

static const Route ROUTES[] = {
    {"/api/login", HTTP_POST, Access::Free, api_login},
    {"/api/logout", HTTP_POST, Access::Session, api_logout},
    {"/api/status", HTTP_GET, Access::Setup, api_status},
    {"/api/config", HTTP_GET, Access::Setup, api_config_read},
    {"/api/config", HTTP_PATCH, Access::Setup, api_config_change},
    {"/api/networks", HTTP_GET, Access::Setup, api_networks},
    {"/api/assistant/pair", HTTP_POST, Access::Session, api_pair},
    {"/api/assistant/pair", HTTP_DELETE, Access::Session, api_forget},
    {"/api/ask", HTTP_POST, Access::Session, api_ask},
    {"/api/command", HTTP_POST, Access::Session, api_command},
    {"/api/update", HTTP_POST, Access::Session, api_update},
    {"/api/update/models", HTTP_POST, Access::Session, api_update_models},
    {"/api/log", HTTP_GET, Access::Session, api_log},
    {"/api/diagnostics", HTTP_GET, Access::Session, api_diagnostics},
#if CONFIG_HB_BLUETOOTH
    {"/api/bluetooth", HTTP_GET, Access::Session, api_bluetooth_scan},
    {"/api/bluetooth", HTTP_POST, Access::Session, api_bluetooth_pair},
    {"/api/bluetooth", HTTP_DELETE, Access::Session, api_bluetooth_forget},
#endif
    {"/*", HTTP_GET, Access::Free, page_or_portal},
};

esp_err_t web_start() {
    httpd_config_t c = HTTPD_DEFAULT_CONFIG();
    c.core_id = CORE_NETWORK;
    c.stack_size = 7168;
    c.max_uri_handlers = sizeof ROUTES / sizeof *ROUTES + 1;
    c.max_resp_headers = 10;
    c.lru_purge_enable = true;
    c.uri_match_fn = httpd_uri_match_wildcard;
    httpd_handle_t server;
    esp_err_t e = httpd_start(&server, &c);
    if (e != ESP_OK) {
        ESP_LOGE(TAG, "server not started: %s", esp_err_to_name(e));
        return e;
    }
    httpd_uri_t live{};
    live.uri = "/api/live";
    live.method = HTTP_GET;
    live.handler = live_message;
    live.is_websocket = true;
    live.ws_pre_handshake_cb = live_before;
    ESP_ERROR_CHECK(httpd_register_uri_handler(server, &live));
    for (const Route& route : ROUTES) {
        httpd_uri_t u{};
        u.uri = route.path;
        u.method = route.method;
        u.handler = handle_route;
        u.user_ctx = const_cast<Route*>(&route);
        ESP_ERROR_CHECK(httpd_register_uri_handler(server, &u));
    }
    live_start(server);

    // Heartbeat: if the server task really stops, "health" restarts the board.
    static esp_timer_handle_t heartbeat;
    esp_timer_create_args_t t{};
    t.name = "heartbeat";
    t.arg = server;
    t.callback = [](void* s) { httpd_queue_work(s, [](void*) { health_web_ready(); }, nullptr); };
    ESP_ERROR_CHECK(esp_timer_create(&t, &heartbeat));
    return esp_timer_start_periodic(heartbeat, 5000000);
}
