#pragma once
#define ESP_RETURN_ON_ERROR(x, tag, ...) do { if (const esp_err_t e_ = (x); e_ != ESP_OK) return e_; } while (0)
