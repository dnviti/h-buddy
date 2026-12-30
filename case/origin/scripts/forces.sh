#!/bin/bash
# stress tests, in the background within the limit
c=$(cat /home/claude/cadpath3); cd ${P:-/home/claude/cad-cb29/project}; T=$(printf '"%s",' "$@"); (timeout 1500 $c sim.stress . "{\"minutes\":9,\"tests\":[${T%,}]}" > /tmp/s_$1.txt 2>&1)
grep -E '^TESTS|^ERROR' /tmp/s_$1.txt | cut -c1-330
