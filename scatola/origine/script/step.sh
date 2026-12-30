#!/bin/bash
# STEP: un file per pezzo, sinistri e destri separati, più l'assieme
c=$(head -1 /home/claude/cadpath3); cd /home/claude/cad-cb29/project; D=/home/claude/h2/finale/step; rm -f $D/*.step
x(){ $c model.export . "$1" > /tmp/ex_$2.txt 2>&1 || echo errore $2; }
for n in ${SOLO:-cupola anello_basso anello_alto disco anello_luce tasto cappuccio base fondo}; do x "{\"file\":\"$D/$n.step\",\"only\":\"${n}_p.part\"}" $n & while [ $(jobs -r|wc -l) -ge 2 ]; do sleep .2; done; done; wait
for s in sx dx; do for n in camera_davanti camera_dietro condotto; do x "{\"file\":\"$D/${n}_$s.step\",\"only\":\"${n}_p.part\",\"body\":\"${n}_$s\"}" ${n}_$s & while [ $(jobs -r|wc -l) -ge 2 ]; do sleep .2; done; done; done; wait
x "{\"file\":\"$D/assieme.step\"}" ass
ls $D | wc -l; ls -la $D
