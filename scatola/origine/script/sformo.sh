#!/bin/bash
c=$(head -1 /home/claude/cadpath3); cd /home/claude/cad-cb29/project; q=0.70710678
Z='[[0,0,1],[0,0,-1]]'
L=""; for b in anello_basso_p anello_alto_p disco_p fondo_p anello_luce_p tasto_p 'cappuccio_p[0]'; do L="$L{\"body\":\"$b\",\"pulls\":$Z},"; done
$c buildIt.check . "{\"draft\":[$L
{\"body\":\"cupola_p\",\"pulls\":[[0,0,1],[0,0,-1],[$q,$q,0],[-$q,$q,0]]},
{\"body\":\"base_p\",\"pulls\":[[0,0,1],[0,0,-1],[0,-1,0]]},
{\"body\":\"camera_davanti_sx\",\"pulls\":[[$q,$q,0],[-$q,-$q,0],[0,0,-1]]},{\"body\":\"camera_dietro_sx\",\"pulls\":[[0,1,0],[0,-1,0]]},
{\"body\":\"condotto_sx\",\"pulls\":[[$q,$q,0],[-$q,-$q,0]]}]}" > /tmp/dr.txt 2>&1
python3 /home/claude/cad-tools4/sformi.py
