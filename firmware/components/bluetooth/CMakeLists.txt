set(sources "")
if(CONFIG_HB_BLUETOOTH)
    set(sources "bluetooth.cpp" "resample.cpp")
endif()
idf_component_register(SRCS ${sources} INCLUDE_DIRS "include" REQUIRES common PRIV_REQUIRES bt system esp_timer nvs_flash)
if(sources)
    # The default Bluetooth configuration of ESP-IDF leaves empty fields: in C++ it would be one warning for each.
    target_compile_options(${COMPONENT_LIB} PRIVATE -Wall -Wextra -Wno-missing-field-initializers)
endif()
