idf_component_register(
    SRCS "assistente.cpp" "collegamento.cpp" "dialogo_rete.cpp" "chiave.cpp" "logica.cpp" "musica.cpp" "uscita.cpp"
    INCLUDE_DIRS "include"
    REQUIRES comune
    PRIV_REQUIRES sistema arduinojson tcp_transport esp_http_client mbedtls esp_timer nvs_flash esp_hw_support)
target_compile_options(${COMPONENT_LIB} PRIVATE -Wall -Wextra)
