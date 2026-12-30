#!/usr/bin/env bash
# Tests of the pure logic on the PC: configuration, link, 48 -> 44.1 kHz conversion. Needs g++ with C++20.
set -euo pipefail
cd "$(dirname "$0")/.."
json=$(find managed_components -name ArduinoJson.h -path '*src*' 2>/dev/null | head -1 || true)
[[ -n $json ]] || { echo "First build once: ./hb build hw394" >&2; exit 1; }
output=$(mktemp -d)
trap 'rm -rf "$output"' EXIT
g++ -std=c++20 -O1 -g -Wall -Wextra -Wno-maybe-uninitialized -fsanitize=undefined -fsanitize-trap=undefined -D_GLIBCXX_ASSERTIONS -isystem "$(dirname "$json")" \
    -Itest -Itest/fakes -Icomponents/common/include -Iboards/hw394 -Icomponents/system -Icomponents/system/include -Icomponents/assistant -Icomponents/assistant/include -Icomponents/bluetooth \
    test/tests_pc.cpp test/test_network_dialogue.cpp test/test_button.cpp components/system/button_press.cpp components/assistant/network_dialogue.cpp components/system/config.cpp components/assistant/logic.cpp components/bluetooth/resample.cpp -o "$output/tests"
"$output/tests"
python3 test/consistency.py
