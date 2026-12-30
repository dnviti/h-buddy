// Banco di prova dal seriale, compilato solo con CONFIG_ALTO_PROVE. Un comando per riga:
//   http <richiesta>   richiesta HTTP grezza al server locale (\r \n \\ e \xNN come in C)
//   tasto <ms>         preme il tasto per finta (resistenza interna verso massa)
//   guasto errore|blocco
//   cade               stacca il Wi-Fi
//   copia              aggiornamento finto: copia questo firmware nell'altra partizione, come se arrivasse dalla rete
//   stato              memoria e uso della CPU
#include <cstdlib>
#include <cstring>

#include "driver/gpio.h"
#if CONFIG_ESP_CONSOLE_USB_SERIAL_JTAG
#include "driver/usb_serial_jtag.h"
#else
#include "driver/uart.h"
#endif
#include "esp_image_format.h"
#include "esp_ota_ops.h"
#include "esp_timer.h"
#include "esp_wifi.h"
#include "lwip/sockets.h"
#include "prove.h"
#include "sistema.h"

namespace {
constexpr size_t RIGA = 6000;

size_t togli_barre(char* t) {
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
            const char esa[3] = {p[1], p[2], 0};
            *w++ = static_cast<char>(strtol(esa, nullptr, 16));
            p += 2;
            break;
        }
        default: *w++ = *p;
        }
    }
    return w - t;
}

void http(char* richiesta) {
    const size_t n = togli_barre(richiesta);
    const int64_t inizio = esp_timer_get_time();
    const int s = socket(AF_INET, SOCK_STREAM, 0);
    sockaddr_in a{};
    a.sin_family = AF_INET;
    a.sin_port = htons(80);
    a.sin_addr.s_addr = inet_addr("127.0.0.1");
    const timeval attesa{2, 0};
    setsockopt(s, SOL_SOCKET, SO_RCVTIMEO, &attesa, sizeof attesa);
    if (connect(s, reinterpret_cast<sockaddr*>(&a), sizeof a) != 0) {
        printf("\n<<< niente collegamento\n>>>\n");
        close(s);
        return;
    }
    send(s, richiesta, n, 0);
    char pezzo[256];
    size_t totale = 0;
    int64_t ultimo = inizio;
    printf("\n<<<\n");
    for (int k; (k = recv(s, pezzo, sizeof pezzo, 0)) > 0; totale += k) {
        ultimo = esp_timer_get_time();
        if (totale < 6000) fwrite(pezzo, 1, k, stdout);
    }
    close(s);
    printf("\n>>> %u byte, %d ms\n", static_cast<unsigned>(totale), static_cast<int>((ultimo - inizio) / 1000));
}

void copia() {
    const esp_partition_t* qui = esp_ota_get_running_partition();
    const esp_partition_pos_t dove{qui->address, qui->size};
    esp_image_metadata_t immagine;
    const char* messaggio = "";
    static uint8_t pezzo[1024];
    esp_err_t e = esp_image_get_metadata(&dove, &immagine);
    if (e == ESP_OK) e = ota_inizia(immagine.image_len, &messaggio);
    for (size_t p = 0; e == ESP_OK && p < immagine.image_len; p += sizeof pezzo) {
        const size_t n = immagine.image_len - p < sizeof pezzo ? immagine.image_len - p : sizeof pezzo;
        e = esp_partition_read(qui, p, pezzo, n);
        if (e == ESP_OK) e = ota_scrivi(pezzo, n, &messaggio);
    }
    if (e == ESP_OK) e = ota_finisci(&messaggio);
    printf("\ncopia: %s %s\n", esp_err_to_name(e), messaggio);
}

void esegui(char* riga) {
    if (!strncmp(riga, "http ", 5)) http(riga + 5);
    else if (!strcmp(riga, "copia")) copia();
    else if (!strncmp(riga, "tasto ", 6)) {
        gpio_set_pull_mode(static_cast<gpio_num_t>(piedini::TASTO), GPIO_PULLDOWN_ONLY);
        vTaskDelay(pdMS_TO_TICKS(atoi(riga + 6)));
        gpio_set_pull_mode(static_cast<gpio_num_t>(piedini::TASTO), GPIO_PULLUP_ONLY);
    } else if (!strcmp(riga, "guasto errore")) *reinterpret_cast<volatile int*>(0) = 1;
    else if (!strcmp(riga, "guasto blocco")) {
        vTaskPrioritySet(nullptr, 20);
        for (;;) {}
    } else if (!strcmp(riga, "cade")) esp_wifi_disconnect();
    else if (!strcmp(riga, "stato")) {
        const Misure m = misure();
        printf("\nmemoria %lu minima %lu blocco %lu cpu %d %d temperatura %.1f stato %s\n", m.libera, m.minima, m.blocco, m.cpu[0], m.cpu[1],
               m.temperatura_c, stato_nome(stato_attuale()));
    } else if (!montaggio_esegui(riga)) printf("\nPROVA errore: comando sconosciuto\n");
}

// I comandi arrivano da dove esce il registro.
#if CONFIG_ESP_CONSOLE_USB_SERIAL_JTAG
void prepara_seriale() {
    usb_serial_jtag_driver_config_t c = USB_SERIAL_JTAG_DRIVER_CONFIG_DEFAULT();
    usb_serial_jtag_driver_install(&c);
}
bool leggi(char& c) { return usb_serial_jtag_read_bytes(&c, 1, portMAX_DELAY) == 1; }
#else
void prepara_seriale() { uart_driver_install(UART_NUM_0, 1024, 0, 0, nullptr, 0); }
bool leggi(char& c) { return uart_read_bytes(UART_NUM_0, &c, 1, portMAX_DELAY) == 1; }
#endif

void compito(void*) {
    prepara_seriale();
    auto* riga = static_cast<char*>(malloc(RIGA));
    size_t n = 0;
    for (;;) {
        char c;
        if (!leggi(c)) continue;
        if (c == '\n') {
            riga[n] = 0;
            if (n) esegui(riga);
            n = 0;
        } else if (c != '\r' && n < RIGA - 1) riga[n++] = c;
    }
}
} // namespace

void prove_avvia() { xTaskCreatePinnedToCore(compito, "prove", 4096, nullptr, 2, nullptr, CORE_AUDIO); }
