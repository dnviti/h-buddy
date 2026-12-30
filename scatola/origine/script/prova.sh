#!/bin/bash
# prova un pezzo: ./prova.sh NOME [viste]
c=$(head -1 /home/claude/cadpath3); $c model.build /home/claude/cad-cb29/project "{\"only\":\"$1.part\"${2:+,\"picture\":$2}}" 2>&1 | head -${3:-40}
