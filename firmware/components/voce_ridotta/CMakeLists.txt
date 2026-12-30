idf_component_register(SRCS "voce_ridotta.cpp" REQUIRES comune PRIV_REQUIRES esp_timer)
target_compile_options(${COMPONENT_LIB} PRIVATE -Wall -Wextra)
