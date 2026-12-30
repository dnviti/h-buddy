#!/usr/bin/env bash
# Prove della logica pura sul PC: configurazione, collegamento, conversione 48 -> 44,1 kHz. Serve g++ con C++20.
set -euo pipefail
cd "$(dirname "$0")/.."
json=$(find managed_components -name ArduinoJson.h -path '*src*' 2>/dev/null | head -1 || true)
[[ -n $json ]] || { echo "Prima compila una volta: ./alto compila hw394" >&2; exit 1; }
uscita=$(mktemp -d)
trap 'rm -rf "$uscita"' EXIT
g++ -std=c++20 -O1 -g -Wall -Wextra -Wno-maybe-uninitialized -fsanitize=undefined -fsanitize-trap=undefined -D_GLIBCXX_ASSERTIONS -isystem "$(dirname "$json")" \
    -Itest -Itest/finti -Icomponents/comune/include -Ischede/hw394 -Icomponents/sistema -Icomponents/sistema/include -Icomponents/assistente -Icomponents/assistente/include -Icomponents/bluetooth \
    test/prove_pc.cpp test/prova_dialogo_rete.cpp test/prova_tasto.cpp components/sistema/tasto_premi.cpp components/assistente/dialogo_rete.cpp components/sistema/config.cpp components/assistente/logica.cpp components/bluetooth/ricampiona.cpp -o "$uscita/prove"
"$uscita/prove"
python3 test/coerenza.py
