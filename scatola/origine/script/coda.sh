#!/bin/bash
cd /home/claude/cad-tools4
for t in ganci_fondo_p lingua_fondo linguetta_scheda; do ./forze.sh $t; done > /tmp/f1.txt 2>&1
for d in stampo asa caldo_petg caldo_asa; do echo $d; P=/home/claude/var_$d/project ./forze.sh ganci_fondo_p; done > /tmp/f2.txt 2>&1
P=/home/claude/var_stampo/project ./forze.sh gancio_stoffa > /tmp/f3.txt 2>&1
echo fatto > /tmp/fatto2
