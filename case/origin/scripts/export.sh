#!/bin/bash
# STL in the assembly position (or STEP with EXT=step)
c=$(head -1 /home/claude/cadpath3); cd /home/claude/cad-cb29/project; EXT=${EXT:-stl}; DD=${DD:-/home/claude/h2/final/stl_model}
declare -A B=([chamber_front_p]=chamber_front_left [chamber_rear_p]=chamber_rear_left [duct_p]=duct_left [gasket_grille_p]=gasket_grille_left [grommet_p]=grommet_left)
for n in "$@"; do b=${B[$n]}; $c model.export . "{\"file\":\"$DD/$n.$EXT\",\"only\":\"$n.part\"${b:+,\"body\":\"$b\"}}" >/tmp/e_$n.txt 2>&1 & while [ $(jobs -r|wc -l) -ge 3 ]; do sleep .2; done; done; wait
