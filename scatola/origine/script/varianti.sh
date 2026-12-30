#!/bin/bash
# stesse prove con altri materiali, su copie: ./varianti.sh asa|iniezione
S=/home/claude/cad-cb29/project; V=/home/claude/var_$1/project; mkdir -p $V; rm -f $V/*; cp $S/*.txt $S/*.json $V/; rm -f $V/*.stress.txt $V/*.tab.txt
python3 - $1 $V <<'P'
import sys,glob,re,json
v,D=sys.argv[1:]
for n in('fondo_p','base_p','anello_alto_p','anello_basso_p'):
    f=f'{D}/{n}.part.txt'; L=open(f).read().split('\n')
    if v=='asa': L=[re.sub('"PETG"','"ASA"',l) if l.strip()=='material "PETG"' else l for l in L if not('or made' in l)]
    else:
        m=[l for l in L if 'or made by injection' in l][0]; mat=m.split(', ',1)[1]; L=[('  '+mat if l.strip()=='material "PETG"' else ('  made by injection_mold' if l.startswith('  made by') else l)) for l in L if not 'or made' in l]
    open(f,'w').write('\n'.join(L))
if v!='asa':
    for f in glob.glob(D+'/*.test.txt'): j=json.load(open(f)); j.pop('loadDuration',None); json.dump(j,open(f,'w'))
P
cd /home/claude/cad-tools4; for t in dito_disco braccio_base ganci_fondo_p lingua_fondo linguetta_scheda gancio_stoffa; do P=$V ./forze.sh $t; done > /tmp/var_$1.txt 2>&1
