#!/bin/bash
# pull-off on the bottom at 55 C, PETG and ASA
for m in petg asa; do V=/home/claude/var_heat_$m/project; mkdir -p $V; rm -f $V/*; [ $m = asa ] && S=/home/claude/var_asa/project || S=/home/claude/cad-cb29/project; cp $S/*.txt $S/*.json $V; rm -f $V/*.stress.txt $V/*.tab.txt
python3 -c "
import json;f='$V/hooks_bottom_p.test.txt';j=json.load(open(f));j['temperature']='55 degC';json.dump(j,open(f,'w'))"
echo $m; P=$V ./forces.sh hooks_bottom_p; done > /tmp/heat.txt 2>&1
