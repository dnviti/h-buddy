// Minimal checks for the PC tests.
#pragma once
#include <cstdio>
#include <cstdlib>

inline int checks = 0;

#define CHECK(cond, ...)                                                   \
    do {                                                                  \
        ++checks;                                                      \
        if (!(cond)) {                                                    \
            std::printf("%s:%d: false: %s  ", __FILE__, __LINE__, #cond); \
            std::printf("" __VA_ARGS__);                                  \
            std::printf("\n");                                            \
            std::exit(1);                                                 \
        }                                                                 \
    } while (0)

inline int passed() {
    std::printf("   %d checks passed\n", checks);
    return 0;
}
