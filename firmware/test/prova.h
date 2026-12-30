#pragma once
#include <cstdio>
#include <string>
extern int s_errori, s_prove;
#define VERO(x) (s_prove++, (x) ? void() : (s_errori++, void(printf("ERRORE %s:%d: %s\n", __FILE__, __LINE__, #x))))
