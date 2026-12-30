#include "portale.h"

#include <atomic>
#include <cstring>

#include "esp_log.h"
#include "lwip/sockets.h"
#include "sistema.h"

static std::atomic<bool> s_attivo{false};
static std::atomic<bool> s_compito{false};

// Trasforma la domanda in risposta nello stesso buffer. Torna la lunghezza, 0 se il pacchetto non va bene.
static size_t rispondi(uint8_t* p, size_t n, size_t capienza) {
    if (n < 17 || (p[2] & 0x80) || p[4] != 0 || p[5] != 1) return 0; // una sola domanda
    size_t i = 12;
    while (i < n && p[i]) {
        if (p[i] > 63) return 0;
        i += p[i] + 1;
    }
    if (i + 5 > n) return 0;
    const bool tipo_a = p[i + 1] == 0 && p[i + 2] == 1;
    i += 5;
    p[2] = 0x84 | (p[2] & 0x01);
    p[3] = 0;
    memset(p + 6, 0, 6);
    if (!tipo_a) return i; // nessun IPv6: risposta vuota, il telefono usa IPv4
    static constexpr uint8_t RISPOSTA[] = {0xc0, 12, 0, 1, 0, 1, 0, 0, 0, 30, 0, 4, 192, 168, 4, 1};
    if (i + sizeof RISPOSTA > capienza) return 0;
    p[7] = 1;
    memcpy(p + i, RISPOSTA, sizeof RISPOSTA);
    return i + sizeof RISPOSTA;
}

static void compito(void*) {
    const int s = socket(AF_INET, SOCK_DGRAM, 0);
    sockaddr_in qui{};
    qui.sin_family = AF_INET;
    qui.sin_port = htons(53);
    qui.sin_addr.s_addr = inet_addr("192.168.4.1");
    const timeval attesa{1, 0};
    if (s >= 0) setsockopt(s, SOL_SOCKET, SO_RCVTIMEO, &attesa, sizeof attesa);
    if (s < 0 || bind(s, reinterpret_cast<sockaddr*>(&qui), sizeof qui) != 0) {
        ESP_LOGE("portale", "DNS non avviato: %d", errno);
        s_attivo = false;
    }
    uint8_t pacchetto[300];
    while (s_attivo) {
        sockaddr_in chi;
        socklen_t lungo = sizeof chi;
        const int n = recvfrom(s, pacchetto, sizeof pacchetto, 0, reinterpret_cast<sockaddr*>(&chi), &lungo);
        if (n <= 0) continue;
        if (const size_t r = rispondi(pacchetto, n, sizeof pacchetto)) sendto(s, pacchetto, r, 0, reinterpret_cast<sockaddr*>(&chi), lungo);
    }
    if (s >= 0) close(s);
    s_compito = false;
    vTaskDelete(nullptr);
}

void portale_dns_avvia() {
    s_attivo = true;
    if (!s_compito.exchange(true) && xTaskCreatePinnedToCore(compito, "portale", 3072, nullptr, 3, nullptr, CORE_RETE) != pdPASS)
        s_compito = false;
}

void portale_dns_ferma() { s_attivo = false; }
