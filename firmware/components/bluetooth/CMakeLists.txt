set(sorgenti "")
if(CONFIG_ALTO_BLUETOOTH)
    set(sorgenti "bluetooth.cpp" "ricampiona.cpp")
endif()
idf_component_register(SRCS ${sorgenti} INCLUDE_DIRS "include" REQUIRES comune PRIV_REQUIRES bt sistema esp_timer nvs_flash)
if(sorgenti)
    # La configurazione predefinita del Bluetooth di ESP-IDF lascia campi vuoti: in C++ sarebbe un avviso per ognuno.
    target_compile_options(${COMPONENT_LIB} PRIVATE -Wall -Wextra -Wno-missing-field-initializers)
endif()
