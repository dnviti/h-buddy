idf_component_register(
    SRCS "assistant.cpp" "link.cpp" "network_dialogue.cpp" "key.cpp" "logic.cpp" "music.cpp" "output.cpp"
    INCLUDE_DIRS "include"
    REQUIRES common
    PRIV_REQUIRES system arduinojson tcp_transport esp_http_client mbedtls esp_timer nvs_flash esp_hw_support)
target_compile_options(${COMPONENT_LIB} PRIVATE -Wall -Wextra)
