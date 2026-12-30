// Circular log in the slow RTC memory: it takes no memory from the audio and stays after a crash or a restart.
// It is lost only by removing power.
#include <cstdarg>
#include <cstdio>
#include <cstring>

#include "esp_log.h"
#include "persist.h"
#include "system.h"

namespace {
constexpr size_t SIZE = 6144;
constexpr uint32_t SIGNATURE = 0x414c5432;
struct Ring {
    uint32_t signature;
    uint32_t head;    // next byte to write
    uint32_t wrapped; // 1 if it has already gone round once
    char data[SIZE];
};
KEPT_AFTER_RESTART Ring s_ring;
SemaphoreHandle_t s_lock;
char s_line[176]; // protected by s_lock
vprintf_like_t s_serial;

void put(const char* t, size_t n) {
    for (size_t i = 0; i < n; i++) {
        s_ring.data[s_ring.head] = t[i];
        if (++s_ring.head == SIZE) {
            s_ring.head = 0;
            s_ring.wrapped = 1;
        }
    }
}

int write_line(const char* format, va_list args) {
    if (!xPortInIsrContext() && xSemaphoreTake(s_lock, pdMS_TO_TICKS(20)) == pdTRUE) {
        va_list args_copy;
        va_copy(args_copy, args);
        int n = vsnprintf(s_line, sizeof s_line, format, args_copy);
        va_end(args_copy);
        if (n >= static_cast<int>(sizeof s_line)) {
            n = sizeof s_line - 1;
            s_line[n - 1] = '\n';
        }
        if (n > 0) put(s_line, n);
        xSemaphoreGive(s_lock);
    }
    return s_serial(format, args);
}
} // namespace

void log_start() {
    if (s_ring.signature != SIGNATURE || s_ring.head >= SIZE || s_ring.wrapped > 1) {
        s_ring.head = s_ring.wrapped = 0;
        s_ring.signature = SIGNATURE;
    }
    s_lock = xSemaphoreCreateMutex();
    static constexpr char BOOT_LINE[] = "I (0) boot: ---- restart ----\n";
    put(BOOT_LINE, sizeof BOOT_LINE - 1);
    s_serial = esp_log_set_vprintf(write_line);
}

void log_read(void (*line)(void*, const char*, size_t), void* arg) {
    char text[176];
    size_t n = 0;
    uint32_t p, remaining;
    {
        Lock b(s_lock);
        p = s_ring.wrapped ? s_ring.head : 0;
        remaining = s_ring.wrapped ? SIZE : s_ring.head;
    }
    // The first line after a full round is cut: it is skipped. Whoever writes meanwhile can only spoil the oldest lines.
    bool skip = remaining == SIZE;
    while (remaining--) {
        const char c = s_ring.data[p];
        p = p + 1 == SIZE ? 0 : p + 1;
        if (c == '\n') {
            if (!skip && n) line(arg, text, n);
            skip = false;
            n = 0;
        } else if (n < sizeof text) text[n++] = c;
    }
}
