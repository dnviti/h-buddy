#include "portal.h"

#include <atomic>
#include <cstring>

#include "esp_log.h"
#include "lwip/sockets.h"
#include "system.h"

static std::atomic<bool> s_active{false};
static std::atomic<bool> s_task{false};

// Turns the question into the answer in the same buffer. Returns the length, 0 if the packet is not good.
static size_t respond(uint8_t* p, size_t n, size_t capacity) {
    if (n < 17 || (p[2] & 0x80) || p[4] != 0 || p[5] != 1) return 0; // one question only
    size_t i = 12;
    while (i < n && p[i]) {
        if (p[i] > 63) return 0;
        i += p[i] + 1;
    }
    if (i + 5 > n) return 0;
    const bool type_a = p[i + 1] == 0 && p[i + 2] == 1;
    i += 5;
    p[2] = 0x84 | (p[2] & 0x01);
    p[3] = 0;
    memset(p + 6, 0, 6);
    if (!type_a) return i; // no IPv6: empty answer, the phone uses IPv4
    static constexpr uint8_t ANSWER[] = {0xc0, 12, 0, 1, 0, 1, 0, 0, 0, 30, 0, 4, 192, 168, 4, 1};
    if (i + sizeof ANSWER > capacity) return 0;
    p[7] = 1;
    memcpy(p + i, ANSWER, sizeof ANSWER);
    return i + sizeof ANSWER;
}

static void task(void*) {
    const int s = socket(AF_INET, SOCK_DGRAM, 0);
    sockaddr_in here{};
    here.sin_family = AF_INET;
    here.sin_port = htons(53);
    here.sin_addr.s_addr = inet_addr("192.168.4.1");
    const timeval timeout{1, 0};
    if (s >= 0) setsockopt(s, SOL_SOCKET, SO_RCVTIMEO, &timeout, sizeof timeout);
    if (s < 0 || bind(s, reinterpret_cast<sockaddr*>(&here), sizeof here) != 0) {
        ESP_LOGE("portal", "DNS not started: %d", errno);
        s_active = false;
    }
    uint8_t packet[300];
    while (s_active) {
        sockaddr_in sender;
        socklen_t length = sizeof sender;
        const int n = recvfrom(s, packet, sizeof packet, 0, reinterpret_cast<sockaddr*>(&sender), &length);
        if (n <= 0) continue;
        if (const size_t r = respond(packet, n, sizeof packet)) sendto(s, packet, r, 0, reinterpret_cast<sockaddr*>(&sender), length);
    }
    if (s >= 0) close(s);
    s_task = false;
    vTaskDelete(nullptr);
}

void portal_dns_start() {
    s_active = true;
    if (!s_task.exchange(true) && xTaskCreatePinnedToCore(task, "portal", 3072, nullptr, 3, nullptr, CORE_NETWORK) != pdPASS)
        s_task = false;
}

void portal_dns_stop() { s_active = false; }
