cmake_minimum_required(VERSION 3.22)
# La scheda arriva da ./alto; schede/<scheda>/ contiene piedini, partizioni e sdkconfig.
if(NOT SCHEDA)
    message(FATAL_ERROR "Usa ./alto compila <scheda>: vedi README.md")
endif()
set(SDKCONFIG_DEFAULTS "sdkconfig.defaults")
if(SCHEDA STREQUAL "s31_smd")
    list(APPEND SDKCONFIG_DEFAULTS "schede/s31/sdkconfig") # la SMD è una S31 con poche differenze
endif()
list(APPEND SDKCONFIG_DEFAULTS "schede/${SCHEDA}/sdkconfig")
if(BANCO)
    list(APPEND SDKCONFIG_DEFAULTS "schede/banco/sdkconfig")
endif()
# Variabile d'ambiente perché ESP-IDF legge main/CMakeLists.txt anche in un processo a parte, che non vede le altre.
if(VOCE STREQUAL "ridotta")
    set(ENV{ALTO_VOCE} voce_ridotta)
    set(EXCLUDE_COMPONENTS voce)
else()
    set(ENV{ALTO_VOCE} voce)
    set(EXCLUDE_COMPONENTS voce_ridotta)
endif()
file(STRINGS versione.txt PROJECT_VER LIMIT_COUNT 1)
include($ENV{IDF_PATH}/tools/cmake/project.cmake)
idf_build_set_property(DEPENDENCIES_LOCK "${CMAKE_SOURCE_DIR}/schede/${SCHEDA}/dipendenze.lock")
# Il nome sta nel firmware: l'aggiornamento dalla pagina rifiuta quello di un'altra scheda, anche con lo stesso chip.
if(SCHEDA STREQUAL "hw394")
    # Ancora il nome vecchio: i firmware fino alla 0.3 rifiutano ogni altro. Dalla 0.4 si accetta anche «h-buddy-hw394»: si può
    # cambiare quando nessuna scheda ha più un firmware precedente.
    project(altoparlante)
else()
    project(h-buddy-${SCHEDA})
endif()
