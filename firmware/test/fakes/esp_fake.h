// The minimum of ESP-IDF needed to compile the dialogue on the PC.
#pragma once
#include <cstddef>
#include <cstdint>
#include <cstdio>
using esp_err_t = int;
using esp_event_base_t = const char*;
using esp_transport_handle_t = void*;
using SemaphoreHandle_t = void*;
using QueueHandle_t = void*;
constexpr esp_err_t ESP_OK = 0;
#define ESP_EVENT_DECLARE_BASE(x) extern esp_event_base_t const x
#define ESP_LOGE(tag, ...) (void)tag
#define ESP_LOGW(tag, ...) (void)tag
#define ESP_LOGI(tag, ...) (void)tag
int64_t esp_timer_get_time();
