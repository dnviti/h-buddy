#pragma once
#include "esp_attr.h"
#include "soc/soc_caps.h"
// Variabili che restano dopo un riavvio senza togliere corrente: nella memoria RTC se c'è, altrimenti in quella normale.
#if SOC_RTC_SLOW_MEM_SUPPORTED
#define RESTA_DOPO_RIAVVIO RTC_NOINIT_ATTR
#else
#define RESTA_DOPO_RIAVVIO __NOINIT_ATTR
#endif
