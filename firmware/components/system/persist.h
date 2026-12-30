#pragma once
#include "esp_attr.h"
#include "soc/soc_caps.h"
// Variables that stay after a restart without removing power: in RTC memory if there is any, otherwise in normal memory.
#if SOC_RTC_SLOW_MEM_SUPPORTED
#define KEPT_AFTER_RESTART RTC_NOINIT_ATTR
#else
#define KEPT_AFTER_RESTART __NOINIT_ATTR
#endif
