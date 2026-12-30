#!/bin/bash
c=$(cat /home/claude/cadpath3); cd /home/claude/cad-cb29/project
$c buildIt.export . '{"file":"/home/claude/h2/finale/stl/h-buddy_bambu_petg.3mf","slicer":"bambu"}' > /tmp/3mf.txt 2>&1
$c buildIt.check . '{"weight":true,"supports":[{"body":"condotto_sx"},{"body":"camera_davanti_sx"},{"body":"base_p"},{"body":"cupola_p"},{"body":"fondo_p"},{"body":"camera_dietro_sx"},{"body":"anello_alto_p"}]}' > /tmp/bc.txt 2>&1
