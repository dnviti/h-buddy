#!/bin/bash
# strappo sul fondo a 55 C, PETG e ASA
for m in petg asa; do V=/home/claude/var_caldo_$m/project; mkdir -p $V; rm -f $V/*; [ $m = asa ] && S=/home/claude/var_asa/project || S=/home/claude/cad-cb29/project; cp $S/*.txt $S/*.json $V; rm -f $V/*.stress.txt $V/*.tab.txt
python3 -c "
import json;f='$V/ganci_fondo_p.test.txt';j=json.load(open(f));j['temperature']='55 degC';json.dump(j,open(f,'w'))"
echo $m; P=$V ./forze.sh ganci_fondo_p; done > /tmp/caldo.txt 2>&1
