idf_component_register(SRCS "common.cpp" INCLUDE_DIRS "include" "../../boards/${CONFIG_HB_BOARD}" REQUIRES esp_event)
target_compile_options(${COMPONENT_LIB} PRIVATE -Wall -Wextra)
