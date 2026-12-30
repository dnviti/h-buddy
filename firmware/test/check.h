#pragma once
#include <cstdio>
#include <string>
extern int s_errors, s_checks;
#define CHECK(x) (s_checks++, (x) ? void() : (s_errors++, void(printf("ERROR %s:%d: %s\n", __FILE__, __LINE__, #x))))
