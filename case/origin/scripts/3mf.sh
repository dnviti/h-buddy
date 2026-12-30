#!/bin/bash
c=$(cat /home/claude/cadpath3); cd /home/claude/cad-cb29/project
$c buildIt.export . '{"file":"/home/claude/h2/final/stl/h-buddy_bambu_petg.3mf","slicer":"bambu"}' > /tmp/3mf.txt 2>&1
$c buildIt.check . '{"weight":true,"supports":[{"body":"duct_left"},{"body":"chamber_front_left"},{"body":"base_p"},{"body":"dome_p"},{"body":"bottom_p"},{"body":"chamber_rear_left"},{"body":"upper_ring_p"}]}' > /tmp/bc.txt 2>&1
