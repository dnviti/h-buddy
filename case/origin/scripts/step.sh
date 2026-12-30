#!/bin/bash
# STEP: one file per part, left and right separate, plus the assembly
c=$(head -1 /home/claude/cadpath3); cd /home/claude/cad-cb29/project; D=/home/claude/h2/final/step; rm -f $D/*.step
x(){ $c model.export . "$1" > /tmp/ex_$2.txt 2>&1 || echo error $2; }
for n in ${ONLY:-dome lower_ring upper_ring disc light_ring button cap base bottom}; do x "{\"file\":\"$D/$n.step\",\"only\":\"${n}_p.part\"}" $n & while [ $(jobs -r|wc -l) -ge 2 ]; do sleep .2; done; done; wait
for s in left right; do for n in chamber_front chamber_rear duct; do x "{\"file\":\"$D/${n}_$s.step\",\"only\":\"${n}_p.part\",\"body\":\"${n}_$s\"}" ${n}_$s & while [ $(jobs -r|wc -l) -ge 2 ]; do sleep .2; done; done; done; wait
x "{\"file\":\"$D/assembly.step\"}" ass
ls $D | wc -l; ls -la $D
