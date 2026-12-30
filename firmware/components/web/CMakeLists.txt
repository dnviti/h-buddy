set(bluetooth "")
if(CONFIG_HB_BLUETOOTH)
    set(bluetooth "api_bluetooth.cpp")
endif()
idf_component_register(
    SRCS ${bluetooth} "server.cpp" "responses.cpp" "sessions.cpp" "api_access.cpp" "api_config.cpp" "api_status.cpp" "api_commands.cpp" "api_update.cpp" "live.cpp"
    INCLUDE_DIRS "include"
    REQUIRES common system assistant bluetooth arduinojson
    PRIV_REQUIRES esp_http_server esp_timer lwip
    EMBED_FILES "ui/generated/page.html.gz")
target_compile_options(${COMPONENT_LIB} PRIVATE -Wall -Wextra)
