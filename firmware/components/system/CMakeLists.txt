idf_component_register(
    SRCS "config.cpp" "config_nvs.cpp" "access.cpp" "network.cpp" "portal.cpp" "networks_seen.cpp" "health.cpp" "metrics.cpp" "temperature.cpp"
         "ota.cpp" "models.cpp" "log.cpp" "diagnostics.cpp" "light.cpp" "mute.cpp" "button.cpp" "button_press.cpp" "touch.cpp" "mqtt.cpp" "mqtt_discovery.cpp" "system.cpp"
    INCLUDE_DIRS "include"
    REQUIRES common nvs_flash esp_netif arduinojson
    PRIV_REQUIRES esp_wifi esp_event app_update esp_app_format espcoredump mbedtls esp_timer esp_driver_gpio esp_pm esp_hw_support
                  esp_driver_touch_sens esp_driver_tsens mdns mqtt led_strip bootloader_support esp_partition)
target_compile_options(${COMPONENT_LIB} PRIVATE -Wall -Wextra)
