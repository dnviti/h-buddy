#!/bin/bash
c=$(head -1 /home/claude/cadpath3); cd /home/claude/cad-cb29/project
for n in "$@"; do b=; case $n in chamber_left) b=prototype.chamber_left;; lid_left) b=prototype.lid_left;; chamber_front_p) b=chamber_front_left;; chamber_rear_p) b=chamber_rear_left;; duct_p) b=duct_left;; esac; echo "$n $($c model.check . "{\"rules\":[\"min_wall >= 0.8 mm\"],\"only\":\"$n.part\"${b:+,\"body\":\"$b\"}}" 2>&1 | grep '^RULES' | cut -c1-230)"; done
