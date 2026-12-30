#!/usr/bin/env bash
# Downloads into a temporary folder the libraries and the Python reference for the PC tests.
set -euo pipefail
WORK=${WORK:-/tmp/h-buddy-voice-tests}
mkdir -p "$WORK"
cd "$WORK"

fetch() { # name, path in the Espressif registry, checksum
    [ -d "$1" ] && return
    curl -fsSL -o "$1.zip" "https://components-file.espressif.com/components/$2"
    echo "$3  $1.zip" | sha256sum -c --quiet
    mkdir "$1.new" && python3 -m zipfile -e "$1.zip" "$1.new" && mv "$1.new" "$1" && rm "$1.zip"
}
fetch tflm espressif/esp-tflite-micro/1.4.4/espressif__esp-tflite-micro-v1.4.4.zip ffe90fa9cabceb1143d5b5759dca5e4af376978030700bb0c0232fea9fa5abc2
fetch features esphome/esp-micro-speech-features/1.2.3/esphome__esp-micro-speech-features-v1.2.3.zip 052a8f32e7a82f49593bfdc067638a8cee6542443726d1a7e5b01b3bd9d67eac

if [ ! -d reference ]; then
    git init -q reference
    git -C reference fetch -q --depth 1 https://github.com/OHF-Voice/pymicro-wakeword 84d474726fff2cf3fc9a1b36a61fbeaaf9d0b4d9
    git -C reference checkout -q FETCH_HEAD
fi
[ -d venv ] || { python3 -m venv venv && venv/bin/pip -q install numpy==2.6.0 pymicro-features==2.0.2; }
echo "Ready in $WORK"
