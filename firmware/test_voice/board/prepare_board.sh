#!/usr/bin/env bash
# Builds in a separate folder the voice test firmware for the HW-394: audio from the firmware in place of the
# microphones and a fake assistant. It does not touch the board: to flash it use the command printed at the end.
set -euo pipefail
HERE=$(cd "$(dirname "$0")/../.." && pwd)
DEST=${1:-/tmp/h-buddy-voice-board}
rsync -a --delete --exclude managed_components --exclude build --exclude test_voice "$HERE/" "$DEST/"
echo 'CONFIG_VOICE_TEST=y' >> "$DEST/sdkconfig.defaults"
A=$DEST/components/assistant
rm -f "$A"/*.cpp "$A"/*.h "$A/idf_component.yml"
cp "$HERE/test_voice/board/fake_assistant.cpp" "$A/"
echo 'idf_component_register(SRCS "fake_assistant.cpp" INCLUDE_DIRS "include" REQUIRES common)' > "$A/CMakeLists.txt"
cd "$DEST"
./hb build hw394 voice
echo "To flash it: cd $DEST && ./hb flash hw394 voice"
