idf_component_register(SRCS "comune.cpp" INCLUDE_DIRS "include" "../../schede/${CONFIG_ALTO_SCHEDA}" REQUIRES esp_event)
target_compile_options(${COMPONENT_LIB} PRIVATE -Wall -Wextra)
