#!/bin/bash
c=$(head -1 /home/claude/cadpath3); cd /home/claude/cad-cb29/project
$c model.build . "${1:-{\}}" > /tmp/b1.txt 2>&1; grep -E '^(TOTAL|OVERLAPS|ERROR|NOTE Fitted)|separate pieces|Fault' /tmp/b1.txt | grep -v tab | cut -c1-300
