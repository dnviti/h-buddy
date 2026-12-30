#!/usr/bin/env bash
# Scarica in una cartella temporanea le librerie e il riferimento Python per le prove su PC.
set -euo pipefail
LAVORO=${LAVORO:-/tmp/alto-voce-prove}
mkdir -p "$LAVORO"
cd "$LAVORO"

prendi() { # nome, percorso nel registro Espressif, impronta
    [ -d "$1" ] && return
    curl -fsSL -o "$1.zip" "https://components-file.espressif.com/components/$2"
    echo "$3  $1.zip" | sha256sum -c --quiet
    mkdir "$1.nuovo" && python3 -m zipfile -e "$1.zip" "$1.nuovo" && mv "$1.nuovo" "$1" && rm "$1.zip"
}
prendi tflm espressif/esp-tflite-micro/1.4.4/espressif__esp-tflite-micro-v1.4.4.zip ffe90fa9cabceb1143d5b5759dca5e4af376978030700bb0c0232fea9fa5abc2
prendi caratteristiche esphome/esp-micro-speech-features/1.2.3/esphome__esp-micro-speech-features-v1.2.3.zip 052a8f32e7a82f49593bfdc067638a8cee6542443726d1a7e5b01b3bd9d67eac

if [ ! -d riferimento ]; then
    git init -q riferimento
    git -C riferimento fetch -q --depth 1 https://github.com/OHF-Voice/pymicro-wakeword 84d474726fff2cf3fc9a1b36a61fbeaaf9d0b4d9
    git -C riferimento checkout -q FETCH_HEAD
fi
[ -d ven ] || { python3 -m venv ven && ven/bin/pip -q install numpy==2.6.0 pymicro-features==2.0.2; }
echo "Pronto in $LAVORO"
