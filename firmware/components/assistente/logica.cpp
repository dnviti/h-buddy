#include "logica.h"

#include <cstdlib>
#include <cstring>

bool leggi_indirizzo(const char* t, Indirizzo& u) {
    if (strncmp(t, "https://", 8)) return false;
    t += 8;
    const size_t n = strcspn(t, ":/");
    if (!n || n >= sizeof u.host) return false;
    memcpy(u.host, t, n);
    u.host[n] = 0;
    u.porta = 443;
    if (t[n] == ':') u.porta = atoi(t + n + 1);
    return u.porta > 0 && u.porta < 65536;
}
