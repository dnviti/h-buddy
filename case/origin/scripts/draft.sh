#!/bin/bash
c=$(head -1 /home/claude/cadpath3); cd /home/claude/cad-cb29/project; q=0.70710678
Z='[[0,0,1],[0,0,-1]]'
L=""; for b in lower_ring_p upper_ring_p disc_p bottom_p light_ring_p button_p 'cap_p[0]'; do L="$L{\"body\":\"$b\",\"pulls\":$Z},"; done
$c buildIt.check . "{\"draft\":[$L
{\"body\":\"dome_p\",\"pulls\":[[0,0,1],[0,0,-1],[$q,$q,0],[-$q,$q,0]]},
{\"body\":\"base_p\",\"pulls\":[[0,0,1],[0,0,-1],[0,-1,0]]},
{\"body\":\"chamber_front_left\",\"pulls\":[[$q,$q,0],[-$q,-$q,0],[0,0,-1]]},{\"body\":\"chamber_rear_left\",\"pulls\":[[0,1,0],[0,-1,0]]},
{\"body\":\"duct_left\",\"pulls\":[[$q,$q,0],[-$q,-$q,0]]}]}" > /tmp/dr.txt 2>&1
python3 /home/claude/cad-tools4/drafts.py
