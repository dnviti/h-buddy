#!/bin/bash
cd /home/claude/cad-tools4
for t in hooks_bottom_p tongue_bottom tab_board; do ./forces.sh $t; done > /tmp/f1.txt 2>&1
for d in mould asa heat_petg heat_asa; do echo $d; P=/home/claude/var_$d/project ./forces.sh hooks_bottom_p; done > /tmp/f2.txt 2>&1
P=/home/claude/var_mould/project ./forces.sh hook_fabric > /tmp/f3.txt 2>&1
echo done > /tmp/done2
