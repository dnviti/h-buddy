idf_component_register(SRCS "voice_lite.cpp" REQUIRES common PRIV_REQUIRES esp_timer)
target_compile_options(${COMPONENT_LIB} PRIVATE -Wall -Wextra)
