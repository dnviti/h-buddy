set(bluetooth "")
if(CONFIG_ALTO_BLUETOOTH)
    set(bluetooth "api_bluetooth.cpp")
endif()
idf_component_register(
    SRCS ${bluetooth} "server.cpp" "risposte.cpp" "sessioni.cpp" "api_accesso.cpp" "api_config.cpp" "api_stato.cpp" "api_comandi.cpp" "api_aggiorna.cpp" "vivo.cpp"
    INCLUDE_DIRS "include"
    REQUIRES comune sistema assistente bluetooth arduinojson
    PRIV_REQUIRES esp_http_server esp_timer lwip
    EMBED_FILES "interfaccia/generati/pagina.html.gz")
target_compile_options(${COMPONENT_LIB} PRIVATE -Wall -Wextra)
