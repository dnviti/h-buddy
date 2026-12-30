#!/bin/bash
c=$(head -1 /home/claude/cadpath3); cd /home/claude/cad-cb29/project
for n in "$@"; do b=; case $n in camera_sx) b=prototipo.camera_sx;; coperchio_sx) b=prototipo.coperchio_sx;; camera_davanti_p) b=camera_davanti_sx;; camera_dietro_p) b=camera_dietro_sx;; condotto_p) b=condotto_sx;; esac; echo "$n $($c model.check . "{\"rules\":[\"min_wall >= 0.8 mm\"],\"only\":\"$n.part\"${b:+,\"body\":\"$b\"}}" 2>&1 | grep '^RULES' | cut -c1-230)"; done
