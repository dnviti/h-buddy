#!/usr/bin/env bash
# Compila in una cartella a parte il firmware di prova della voce per la HW-394: audio dal firmware al posto dei
# microfoni e assistente finto. Non tocca la scheda: per caricarlo usare il comando stampato alla fine.
set -euo pipefail
QUI=$(cd "$(dirname "$0")/../.." && pwd)
DOVE=${1:-/tmp/alto-voce-scheda}
rsync -a --delete --exclude managed_components --exclude build --exclude test_voce "$QUI/" "$DOVE/"
echo 'CONFIG_VOCE_PROVA=y' >> "$DOVE/sdkconfig.defaults"
A=$DOVE/components/assistente
rm -f "$A"/*.cpp "$A"/*.h "$A/idf_component.yml"
cp "$QUI/test_voce/scheda/assistente_finto.cpp" "$A/"
echo 'idf_component_register(SRCS "assistente_finto.cpp" INCLUDE_DIRS "include" REQUIRES comune)' > "$A/CMakeLists.txt"
cd "$DOVE"
./alto compila hw394 voce
echo "Per caricarlo: cd $DOVE && ./alto carica hw394 voce"
