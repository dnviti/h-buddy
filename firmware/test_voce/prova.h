// Controlli minimi per le prove su PC.
#pragma once
#include <cstdio>
#include <cstdlib>

inline int controlli = 0;

#define VERO(cond, ...)                                                   \
    do {                                                                  \
        ++controlli;                                                      \
        if (!(cond)) {                                                    \
            std::printf("%s:%d: falso: %s  ", __FILE__, __LINE__, #cond); \
            std::printf("" __VA_ARGS__);                                  \
            std::printf("\n");                                            \
            std::exit(1);                                                 \
        }                                                                 \
    } while (0)

inline int riuscito() {
    std::printf("   %d controlli riusciti\n", controlli);
    return 0;
}
