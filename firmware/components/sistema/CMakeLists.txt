idf_component_register(
    SRCS "config.cpp" "config_nvs.cpp" "accesso.cpp" "rete.cpp" "portale.cpp" "reti_viste.cpp" "salute.cpp" "misure.cpp" "temperatura.cpp"
         "ota.cpp" "modelli.cpp" "registro.cpp" "diagnosi.cpp" "luce.cpp" "muto.cpp" "tasto.cpp" "tasto_premi.cpp" "tocco.cpp" "mqtt.cpp" "mqtt_scoperta.cpp" "sistema.cpp"
    INCLUDE_DIRS "include"
    REQUIRES comune nvs_flash esp_netif arduinojson
    PRIV_REQUIRES esp_wifi esp_event app_update esp_app_format espcoredump mbedtls esp_timer esp_driver_gpio esp_pm esp_hw_support
                  esp_driver_touch_sens esp_driver_tsens mdns mqtt led_strip bootloader_support esp_partition)
target_compile_options(${COMPONENT_LIB} PRIVATE -Wall -Wextra)
