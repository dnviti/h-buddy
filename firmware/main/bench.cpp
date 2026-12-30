// Test bench over serial, compiled only with CONFIG_HB_TESTS. One command per line:
//   http <request>     raw HTTP request to the local server (\r \n \\ and \xNN as in C)
//   press <ms>         presses the button artificially (internal resistor to ground)
//   fault error|hang
//   drop               disconnects the Wi-Fi
//   copy               fake update: copies this firmware into the other partition, as if it arrived from the network
//   status             memory and CPU use
#include <cstdlib>
#include <cstring>

#include "driver/gpio.h"
#if CONFIG_ESP_CONSOLE_USB_SERIAL_JTAG
#include "driver/usb_serial_jtag.h"
#else
#include "driver/uart.h"
#endif
#include "bench.h"
#include "esp_image_format.h"
#include "esp_ota_ops.h"
#include "esp_timer.h"
#include "esp_wifi.h"
#include "lwip/sockets.h"
#include "system.h"

namespace {
constexpr size_t LINE = 6000;

size_t unescape(char* t) {
    char* w = t;
    for (const char* p = t; *p; p++) {
        if (*p != '\\' || !p[1]) {
            *w++ = *p;
            continue;
        }
        switch (*++p) {
        case 'r': *w++ = '\r'; break;
        case 'n': *w++ = '\n'; break;
        case 'x': {
            const char hex[3] = {p[1], p[2], 0};
            *w++ = static_cast<char>(strtol(hex, nullptr, 16));
            p += 2;
            break;
        }
        default: *w++ = *p;
        }
    }
    return w - t;
}

void http(char* request) {
    const size_t n = unescape(request);
    const int64_t start = esp_timer_get_time();
    const int s = socket(AF_INET, SOCK_STREAM, 0);
    sockaddr_in a{};
    a.sin_family = AF_INET;
    a.sin_port = htons(80);
    a.sin_addr.s_addr = inet_addr("127.0.0.1");
    const timeval timeout{2, 0};
    setsockopt(s, SOL_SOCKET, SO_RCVTIMEO, &timeout, sizeof timeout);
    if (connect(s, reinterpret_cast<sockaddr*>(&a), sizeof a) != 0) {
        printf("\n<<< no connection\n>>>\n");
        close(s);
        return;
    }
    send(s, request, n, 0);
    char chunk[256];
    size_t total = 0;
    int64_t last = start;
    printf("\n<<<\n");
    for (int k; (k = recv(s, chunk, sizeof chunk, 0)) > 0; total += k) {
        last = esp_timer_get_time();
        if (total < 6000) fwrite(chunk, 1, k, stdout);
    }
    close(s);
    printf("\n>>> %u bytes, %d ms\n", static_cast<unsigned>(total), static_cast<int>((last - start) / 1000));
}

void copy() {
    const esp_partition_t* here = esp_ota_get_running_partition();
    const esp_partition_pos_t position{here->address, here->size};
    esp_image_metadata_t image;
    const char* message = "";
    static uint8_t chunk[1024];
    esp_err_t e = esp_image_get_metadata(&position, &image);
    if (e == ESP_OK) e = ota_begin(image.image_len, &message);
    for (size_t p = 0; e == ESP_OK && p < image.image_len; p += sizeof chunk) {
        const size_t n = image.image_len - p < sizeof chunk ? image.image_len - p : sizeof chunk;
        e = esp_partition_read(here, p, chunk, n);
        if (e == ESP_OK) e = ota_write(chunk, n, &message);
    }
    if (e == ESP_OK) e = ota_finish(&message);
    printf("\ncopy: %s %s\n", esp_err_to_name(e), message);
}

void run(char* line) {
    if (!strncmp(line, "http ", 5)) http(line + 5);
    else if (!strcmp(line, "copy")) copy();
    else if (!strncmp(line, "press ", 6)) {
        gpio_set_pull_mode(static_cast<gpio_num_t>(pins::BUTTON), GPIO_PULLDOWN_ONLY);
        vTaskDelay(pdMS_TO_TICKS(atoi(line + 6)));
        gpio_set_pull_mode(static_cast<gpio_num_t>(pins::BUTTON), GPIO_PULLUP_ONLY);
    } else if (!strcmp(line, "fault error")) *reinterpret_cast<volatile int*>(0) = 1;
    else if (!strcmp(line, "fault hang")) {
        vTaskPrioritySet(nullptr, 20);
        for (;;) {}
    } else if (!strcmp(line, "drop")) esp_wifi_disconnect();
    else if (!strcmp(line, "status")) {
        const Metrics m = metrics();
        printf("\nmemory %lu minimum %lu block %lu cpu %d %d temperature %.1f state %s\n", m.free, m.minimum, m.block, m.cpu[0], m.cpu[1],
               m.temperature_c, state_name(state_current()));
    } else if (!assembly_check_run(line)) printf("\nTEST error: unknown command\n");
}

// The commands arrive from where the log comes out.
#if CONFIG_ESP_CONSOLE_USB_SERIAL_JTAG
void prepare_serial() {
    usb_serial_jtag_driver_config_t c = USB_SERIAL_JTAG_DRIVER_CONFIG_DEFAULT();
    usb_serial_jtag_driver_install(&c);
}
bool read_char(char& c) { return usb_serial_jtag_read_bytes(&c, 1, portMAX_DELAY) == 1; }
#else
void prepare_serial() { uart_driver_install(UART_NUM_0, 1024, 0, 0, nullptr, 0); }
bool read_char(char& c) { return uart_read_bytes(UART_NUM_0, &c, 1, portMAX_DELAY) == 1; }
#endif

void task(void*) {
    prepare_serial();
    auto* line = static_cast<char*>(malloc(LINE));
    size_t n = 0;
    for (;;) {
        char c;
        if (!read_char(c)) continue;
        if (c == '\n') {
            line[n] = 0;
            if (n) run(line);
            n = 0;
        } else if (c != '\r' && n < LINE - 1) line[n++] = c;
    }
}
} // namespace

void bench_start() { xTaskCreatePinnedToCore(task, "bench", 4096, nullptr, 2, nullptr, CORE_AUDIO); }
