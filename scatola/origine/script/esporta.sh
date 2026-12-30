#!/bin/bash
# STL in posizione d'assieme (o STEP con EXT=step)
c=$(head -1 /home/claude/cadpath3); cd /home/claude/cad-cb29/project; EXT=${EXT:-stl}; DD=${DD:-/home/claude/h2/finale/stl_modello}
declare -A B=([camera_davanti_p]=camera_davanti_sx [camera_dietro_p]=camera_dietro_sx [condotto_p]=condotto_sx [guarnizione_griglia_p]=guarnizione_griglia_sx [passafilo_p]=passafilo_sx)
for n in "$@"; do b=${B[$n]}; $c model.export . "{\"file\":\"$DD/$n.$EXT\",\"only\":\"$n.part\"${b:+,\"body\":\"$b\"}}" >/tmp/e_$n.txt 2>&1 & while [ $(jobs -r|wc -l) -ge 3 ]; do sleep .2; done; done; wait
