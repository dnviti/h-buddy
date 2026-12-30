"""Pezzi nuovi delle due versioni, nella notazione PEZZO del capitolo 3. Parte dai blocchi della specifica v3 e li cambia."""
import re,math,json
from shapely.geometry import Polygon,Point
from tr import blocks as S, rot
f=lambda v:(f'{v:.4f}'.rstrip('0').rstrip('.') or '0').replace('-0 ','0 ')
P=lambda pts:'| '+' '.join(f'{f(x)},{f(y)}' for x,y in pts)
R=lambda x0,x1,y0,y1:P([(x0,y0),(x1,y0),(x1,y1),(x0,y1)])
RAD='O=0,0,0 X=0,1,0 Y=0,0,1'   # piano r,z ; n = u (tangenziale)
def rad(op,t,u0,u1,pts,n): return [f'{op} {t} ESTR {RAD} n={f(u0)}..{f(u1)}   # {n}',P(pts)]
def zz(op,t,z0,z1,pts,n,s=None): return [f'{op} {t} ESTR z={f(z0)}..{f(z1)}{f" sforma={s}" if s else ""}   # {n}',P(pts)]
def rip(az,*L): return ['RIPETI az= '+' '.join(map(str,az))]+[x for l in L for x in l]+['FINE']
def togli(L,*chiavi):  # toglie i passi con quell'etichetta
    o=[];i=0
    while i<len(L):
        if any(re.search(r'# '+k+r'\b',L[i]) for k in chiavi):
            i+=1
            while i<len(L) and L[i].strip().startswith('|'): i+=1
            continue
        o.append(L[i]); i+=1
    r=[]
    for l in o:  # RIPETI rimasti vuoti
        if l=='FINE' and r and r[-1].startswith('RIPETI'): r.pop(); continue
        r.append(l)
    return r
def off(pts,d): 
    q=Polygon(pts).buffer(-d,join_style=2,mitre_limit=10); return list(q.exterior.coords)[:-1]
B={}; H=json.load(open('/home/claude/cad-tools4/griglia.json'))
gri=lambda n: rip([45,315],[f'  TOGLI {n} ESTR O=0,94.9999,0 X=1,0,0 Y=0,0,1 n=0..45   # Griglia','  | cerchi r=2.3: '+' '.join(f'{f(u)},{f(z)}' for u,z in H)])
def griglia(L,n):
    i=next(k for k,l in enumerate(L) if '# Griglia' in l); return L[:i-1]+gri(n)+L[i+3:]
# ------------------------------------------------------------------ PROTOTIPO
B['cupola']=griglia(S['cupola'],'cupola')
# spalla dell'anello luce smussata sotto: si stampa rovesciato, il filo non cade nel vuoto
B['cappuccio_mic']=[l.replace('37.7607,-3.5607 38.2,-2.5 38.2,2.5 ~37.7607,3.5607','37.72,-3.52 38.15,-2.5 38.15,2.5 ~37.72,3.52') for l in S['cappuccio_mic']]
B['anello_luce']=[l.replace('16,86.25 17,86.25 17,84.7','16,86.25 16.55,86.25 17,85.8 17,84.7') for l in S['anello_luce']]
CORONA='| 46,73.9 ~46.2343,73.3343 46.8,73.1 61.2,73.1 ~61.7657,73.3343 62,73.9 62,78.1 ~61.8828,78.3828 61.6,78.5 56.4,78.5 56,78.1 54.7314,78.1 ~53.6,79.7 52.4686,78.1 50.3,78.1 49.6,78.5 46.8,78.5 ~46.2343,78.2657 46,77.7'
def deg(op,t,u,rr,n,az):  # costola tonda a scatto lungo la rampa a 45 gradi sotto il dente
    return [f'  {op} {t} ESTR O=0,46,73.1 X=1,0,0 Y=0,0.70710678,0.70710678 n=0.4..4.6   # {n}',f'  | cerchi r={rr}: {u},{rr-.25:.3f}']
AZD=[45,135,225]; AZC2=[58.57,301.43]
B['anello_alto']=['CREA anello_alto GIRO O=0,0,0   # Corona',CORONA,'UNISCI anello_alto CIL d=8 z=73.1..78.5 in 36,22 -36,22   # LoboCamera']+rip(AZC2,['  UNISCI anello_alto ESTR z=73.1..78.5   # LoboCamera','  | -4,42.2 4,42.2 4,49 -4,49'])+rip(AZD,
  rad('  UNISCI','anello_alto',-5.4,5.8,[(48,73.1),(46,73.1),(42.6,76.5),(42.6,78.5),(48,78.5)],'DenteBaionetta'),
  rad('  UNISCI','anello_alto',4.3,5.8,[(48,73.1),(42.6,73.1),(42.6,78.5),(48,78.5)],'Fermo'),
  deg('UNISCI','anello_alto',-4.6,.8,'CostolaScatto',0))+['RIPETI az= 309.5','  UNISCI anello_alto CIL d=7.4 z=73.1..78.5 in 0,43   # LoboChiave','  UNISCI anello_alto CIL d=6 z=78..82.5 in 0,43   # Chiave','FINE',
  'TOGLI anello_alto CIL d=2.35 z=72.1..79.5 in 0,58 41.0122,41.0122 58,0 41.0122,-41.0122 0,-58 -41.0122,-41.0122 -58,0 -41.0122,41.0122 36,22 -36,22   # ForoVite','TOGLI anello_alto CIL d=4.6 z=78.1..80 in 36,22 -36,22   # SedeTesta']+rip([45*k for k in range(8)],['  TOGLI anello_alto ESTR z=78.1..79   # ScaricoVite','  | -2.6,55.2 2.6,55.2 2.6,59.9 -2.6,59.9'])
gancioD=[(38.9,87),(38.9,71.6),(44.6,71.6),(45.4,72.4),(45.4,73.8),(41.9,77.3),(41.9,87)]
L=togli(S['disco'],'ColonnaDisco','Inserto')
L=[l.replace('d=3.2 z=81.2..87.1 in 13.6,30.125   # InsertoMic','d=3 z=81.2..85 in 13.6,30.125   # SedePerno').replace('d=3.2 z=81.2..87.1 in -13.6,30.125   # InsertoMic','d=3 z=81.2..85 in -13.6,30.125   # SedePerno') for l in L]
B['disco']=L+rip(AZD,rad('  UNISCI','disco',-3.8,3.8,gancioD,'GancioBaionetta'))
st=[l.replace('76.5..81.9','77.65..81.9') for l in togli(S['staffa_mic'],'ForoVite')]
B['staffa_mic']=st+['UNISCI staffa_mic CIL d=2.6 z=81.5..84.4 in 30.125,-13.6 30.125,13.6   # Perno']
def dita(n):
    o=[]
    for (dx,dy),r0,top,ua in (((1,0),14.5,78.2,4.5),((-1,0),17,78.05,4.5),((0,1),19.9,77.95,5),((0,-1),16.6,78.15,4.5)):
        for s in(1,-1):
            def q(r1,r2,z0,z1,nm):
                p=[(r*dx+s*u*abs(dy),r*dy+s*u*abs(dx)) for r,u in((r1,ua),(r2,ua),(r2,ua+5),(r1,ua+5))]; o.extend(zz('UNISCI',n,z0,z1,p,nm))
            q(r0,31.5,74.8,77.2,'Dito'); q(28,31.5,77,top,'Tampone')
            if dy==1: q(18.8,20.5,74.8,77,'Radice')
    return o
B['ponte_comandi']=togli(S['ponte_comandi'],'ForoVite')+dita('ponte_comandi')+S['ponte_comandi'][-1:]
AB=togli(S['anello_basso'],'BossBase','InsertoBase')
bb=lambda a,r:','.join(f(c) for c in rot(a)((0,r)))
V10=[(20.9514,64.4816),(33.9,-58.7165),(-64.4816,20.9514)]; sV10=' '.join(f'{x},{y}' for x,y in V10)
tacca=lambda n: rip([45,315],[f'  TOGLI {n} ESTR z=28..31.8   # TaccaCondotto','  | -24.3,60 -24.1,67.5 -21,72.4 21,72.4 24.1,67.5 24.3,60'])
B['anello_basso']=AB[:3]+[f'UNISCI anello_basso CIL d=7.2 z=29.2..35.4 in {sV10}   # BossBase']+AB[3:]+[f'TOGLI anello_basso CIL d=3.2 z=29.2..34.4 in {sV10}   # InsertoBase']+tacca('anello_basso')
B['stoffa_cupola_h2']=[l.replace('55.8,78.1 54.8,78.1 54.8,78.5 ~53.6,79.7 52.4,78.5 52.4,78.1 51.3,78.1','55.8,78.1 54.7314,78.1 ~53.6,79.7 52.4686,78.1 51.3,78.1') for l in S['Stoffa_cupola']]
assert B['stoffa_cupola_h2']!=S['Stoffa_cupola']
# --- camera
q=.70710678
OUT=[(24.75,58.69),(20.5055,58.69),(2.2,40.3845),(2.2,-7.6),(10.8,-16.2),(10.8,-45.6),(44.2,-45.6),(59.5,-30),(59.5,-2.5),(51.62,5.38),(51.62,13.4355),(58.69,20.5055),(58.69,24.75)]
BAS=[(24.75,58.69),(20.5055,58.69),(10.6,48.7845),(10.6,5.2),(43.4,5.2),(58.69,20.5055),(58.69,24.75)]
def tondi(pts,l,r=3):  # raccorda gli spigoli indicati con un arco
    o=[]
    for i,p in enumerate(pts):
        if i not in l: o.append(p); continue
        a,b=pts[i-1],pts[(i+1)%len(pts)]; u=[(k-j) for k,j in zip(a,p)]; v=[(k-j) for k,j in zip(b,p)]; nu,nv=math.hypot(*u),math.hypot(*v); u=[c/nu for c in u]; v=[c/nv for c in v]
        t=math.acos(u[0]*v[0]+u[1]*v[1])/2; d=r/math.tan(t); w=[(x+y) for x,y in zip(u,v)]; nw=math.hypot(*w); w=[c/nw for c in w]; h=r/math.sin(t)-r
        o+=[(p[0]+u[0]*d,p[1]+u[1]*d),('~',p[0]+w[0]*h,p[1]+w[1]*h),(p[0]+v[0]*d,p[1]+v[1]*d)]
    return o
PT=lambda pts:'| '+' '.join((f'~{f(p[1])},{f(p[2])}' if p[0]=='~' else f'{f(p[0])},{f(p[1])}') for p in pts)
YZ='O=0,0,0 X=0,1,0 Y=0,0,1'  # piano y,z ; n=x
def punta(l,w): # l'angolo davanti a sinistra finisce a punta: si stampa senza ponte
    k=[i for i,p in enumerate(l) if p[1]>50 and p[0]<30]; d=59-w; v=-27+w; ap=((d+v)*q,(d-v)*q); i=min(k); return [p for j,p in enumerate(l) if j not in k][:i]+[ap]+[p for j,p in enumerate(l) if j not in k][i:]
def cam(n,w,rear):
    c=off(OUT,w); b=[p for p in off([(24.75,58.69),(20.5055,58.69),(10.6,48.7845),(10.6,10.6),(48.78,10.6),(58.69,20.5055),(58.69,24.75)],w)]
    return c,b
c3,b3=cam('',3,0); c3=punta(c3,3); b3=punta(b3,3)
FAC='O=41.7193,41.7193,0 X=0.70710678,-0.70710678,0 Y=0,0,1'   # faccia davanti d=59, n verso dietro
VC=[(-17.75,27.75),(-17.75,63.25),(17.75,27.75),(17.75,63.25)]; cc=lambda l:' '.join(f'{f(a)},{f(b)}' for a,b in l)
OREC=[(['| 21.2132,56.5685 15.5563,62.2254 ~13.435,62.6497 10.6066,61.2354 ~9.3338,58.2656 10.6066,55.2958 15.2735,50.6288'],(13.5765,58.2656)),(['| 56.5685,21.2132 62.2254,15.5563 ~62.6497,13.435 61.2354,10.6066 ~58.2656,9.3338 55.2958,10.6066 50.6288,15.2735'],(58.2656,13.5765))]
VL=[(14.6,30.6),(40.4,30.6),(14.6,66.2),(40.4,66.2)]   # viti del coperchio, x,z
Lc=['CREA camera_sx ESTR z=21.4..30   # Basso',P(BAS),
 f'INTERSECA camera_sx ESTR {YZ} n=0..1   # Rampa',P([(-1,33),(5.2,26.8),(10.6,21.4),(70,21.4),(70,40),(-1,40)]),
 'UNISCI camera_sx ESTR z=26.8..70   # Alto',PT(tondi(OUT,[3,7,8],3)),
 'TOGLI camera_sx ESTR z=29.8..67   # VanoAlto',P([(x,max(y,-42)) for x,y in c3]),
 'TOGLI camera_sx ESTR z=24.4..32   # VanoBasso',P(b3)]
bocca=[(18.2,34.2),(36.8,34.2),(36.8,62.6),(18.2,62.6)]
Lc+=[f'TOGLI camera_sx ESTR O=0,-46,0 X=1,0,0 Y=0,0,1 n=-6..0   # Bocca',P(bocca)]
for (x,z) in VL: 
    x0,x1=(12,18) if x<20 else (37,45.6); z0,z1=(28,34) if z<40 else (62.8,69)
    if x>20: Lc+=[f'UNISCI camera_sx ESTR z={z0}..{z1}   # BloccoVite',P([(37,-45),(44,-45),(50,-39),(50,-36.6),(37,-36.6)])]
    else: Lc+=[f'UNISCI camera_sx ESTR z={z0}..{z1}   # BloccoVite',R(x0,x1,-45,-36.6)]
def coste(n,z1,z2,h,t,yb):  # nervature lungo Y dentro soffitto e pavimento
    o=[]
    for x,ya in((22,28),(41,8)):
        o+=[f'UNISCI {n} ESTR z={f(z2-h)}..{f(z2+.5)}   # Nervatura',R(x-t/2,x+t/2,yb,ya)]
        o+=[f'UNISCI {n} ESTR z={f(z1-.5)}..{f(z1+h)}   # Nervatura',R(x-t/2,x+t/2,yb,9.5 if x<41 else 3)]
    return o
Lc+=coste('camera_sx',29.8,67,5,1.8,-43)
for o_,c_ in OREC:
    Lc+=['UNISCI camera_sx ESTR z=23.8..28.2   # Orecchia']+o_+[f'UNISCI camera_sx CIL d=5 z=28..29 in {c_[0]},{c_[1]}   # Collarino',f'TOGLI camera_sx CIL d=2.35 z=22.8..30.2 in {c_[0]},{c_[1]}   # ForoVite']
Lc+=[f'UNISCI camera_sx ESTR {FAC} n=1..8.2   # Rinforzo',R(15,25.5,24,32.75),R(15,25.5,58.25,67.5)]
for z in([(35.5,67.5),(44.8,58.3),(52,58.3),(52,67.5)],[(36.4,24),(44.8,32.7),(52,32.7),(52,24)]): Lc+=[f'UNISCI camera_sx ESTR {YZ} n=20..26.5   # Rinforzo',P(z)]
for z in('24..34','57..67.5'): Lc+=[f'UNISCI camera_sx ESTR z={z}   # Pieno in punta',P([(20,51),(18.2,52.8),(18.03,54.09),(22.63,58.69),(26.87,54.45),(26.5,51)])]
Lc+=[f'UNISCI camera_sx ESTR {YZ} n=54..60.4   # MensolaOrecchia',P([(-2.6,28.2),(-2.6,26.8),(2.2,26.8),(5.2,23.8),(12,23.8),(12,28.2)])]
Lc+=[f'UNISCI camera_sx ESTR {FAC} n=1..8.2   # AppoggiInserti','| cerchi r=5: '+cc(VC),
 f'TOGLI camera_sx ESTR {FAC} n=-1..12   # ForoCassa','| cerchi r=20.25: 0,45.5',
 f'TOGLI camera_sx ESTR {FAC} n=1.5..12   # Goccia dietro il labbro',P([(-14.32,31.18),(0,45.5),(-14.32,59.82),(-23,51.14),(-23,39.86)]),
 f'TOGLI camera_sx ESTR {FAC} n=-1..6.4   # SediInserti','| cerchi r=2.05: '+cc(VC),
 'TOGLI camera_sx ESTR O=0,-46.6,0 X=1,0,0 Y=0,0,1 n=-6.6..0   # InsertiCoperchio','| cerchi r=1.6: '+cc(VL)]
Lc+=['UNISCI camera_sx CIL d=7 z=69..72.9 in 36,22   # BussolaAlta','TOGLI camera_sx CIL d=3.2 z=68..74 in 36,22   # InsertoAlto']
B['camera_sx']=Lc
B['coperchio_sx']=['CREA coperchio_sx ESTR O=0,-51,0 X=1,0,0 Y=0,0,1 n=-4..0   # Lastra',R(10.8,44.2,26.8,70),
 'UNISCI coperchio_sx ESTR O=0,-47.5,0 X=1,0,0 Y=0,0,1 n=-1.9..0   # Fermi','| cerchi r=2: '+cc(VL),
 'UNISCI coperchio_sx ESTR O=0,-47.5,0 X=1,0,0 Y=0,0,1 n=-4..0   # Nervatura',R(25.4,27.2,36,61),
 'TOGLI coperchio_sx ESTR O=0,-52,0 X=1,0,0 Y=0,0,1 n=-8..0   # ForiVite','| cerchi r=1.175: '+cc(VL),
 'TOGLI coperchio_sx ESTR O=0,-52,0 X=1,0,0 Y=0,0,1 n=-8..0   # ForoFilo','| cerchi r=2.2: 21.5,42',
 'TOGLI coperchio_sx ESTR O=0,-51.5,0 X=1,0,0 Y=0,0,1 n=-2..0   # PozzettoColla','| cerchi r=4: 21.5,42']
gc=lambda n,extra: [f'CREA {n} ESTR O=0,-47,0 X=1,0,0 Y=0,0,1 n=-1.4..0   # Cornice',R(10.8,44.2,26.8,70),P(bocca)]+extra
B['guarnizione_coperchio']=gc('guarnizione_coperchio',['TOGLI guarnizione_coperchio ESTR O=0,-48,0 X=1,0,0 Y=0,0,1 n=-4..0   # Fori','| cerchi r=2.1: '+cc(VL)])
D=4*q
def sp(L,n0,n1): # sposta la cassa in avanti di 4
    o=[]
    for l in L:
        m=re.search(r'O=([\d.]+),([\d.]+),0',l); o.append(l.replace(m[0],f'O={float(m[1])+D:.4f},{float(m[2])+D:.4f},0').replace(n0,n1) if m else l.replace(n0,n1))
    return o
B['Cassa_DMA45-8']=sp(S['Cassa_DMA45-8'],'§','§'); B['Guarnizione_cassa']=sp(S['Guarnizione_cassa'],'§','§')
B['guarnizione_condotto']=[f'CREA guarnizione_condotto ESTR O=46.0327,46.0327,0 X=0.70710678,-0.70710678,0 Y=0,0,1 n=0..1.7   # Cornice',R(-23,23,22.6,68.6),R(-20.5,20.5,25,66.2)]
B['rondella_orecchia']=['CREA rondella_orecchia ESTR z=28.2..29.2   # Rondella','| cerchi r=4: 13.5765,58.2656','| cerchi r=2.6: 13.5765,58.2656']
B['Schiuma_appoggio']=S['Schiuma_appoggio']
B['Vite_M3x10']=['CREA Vite_M3x10 GIRO O=0,0,0','| 0,-1.65 1.6,-1.65 2.85,-0.4 2.85,0 1.5,0 1.5,9.8 1.3,10 0,10','TOGLI Vite_M3x10 ESTR z=-1.65..-0.7','| 1.1547,0 0.5774,1 -0.5774,1 -1.1547,0 -0.5774,-1 0.5774,-1']
B['Inserto_M3x5.7']=['CREA Inserto_M3x5.7 ESTR z=0..5.7','| cerchi r=2.3: 0,0','| cerchi r=1.5: 0,0']
# --- fondo prototipo
AZL=[0,52,104,256,308]
def cslot(x0,x1,y0,y1,w,lato): # fessura a C attorno a una lingua; lato = dove resta attaccata
    if lato=='-x': return P([(x0,y0-w),(x1+w,y0-w),(x1+w,y1+w),(x0,y1+w),(x0,y1),(x1,y1),(x1,y0),(x0,y0)])
    if lato=='+x': return P([(x1,y0-w),(x0-w,y0-w),(x0-w,y1+w),(x1,y1+w),(x1,y1),(x0,y1),(x0,y0),(x1,y0)])
    if lato=='-y': return P([(x0-w,y0),(x0-w,y1+w),(x1+w,y1+w),(x1+w,y0),(x1,y0),(x1,y1),(x0,y1),(x0,y0)])
VENT=[-26.8,-21.8,-16.8,-11.8,-6.8,-1.8,3.2]
def ven(y0,y1): return [f'| {f(x-1)},{f(y0+.95)} ~{f(x)},{f(y0)} {f(x+1)},{f(y0+.95)} {f(x+1)},{f(y1-.95)} ~{f(x)},{f(y1)} {f(x-1)},{f(y1-.95)}' for x in VENT]
F='fondo'
fo=S['fondo'][:2]+['UNISCI fondo GIRO O=0,0,0   # Anello di rinforzo sotto i ganci','| 49,1.3 61.5,1.3 61.5,3.2 61.2,3.5 49.6,3.5 49,2.9']
fo+=rip([111.8014,248.1986],['  UNISCI fondo GIRO O=0,53.8516,0   # TorreCamera','  | 0,1.3 8.5,1.3 8.5,2.6 ~5.672,3.772 4.5,6.6 4.5,24.7 ~4.324,25.124 3.9,25.3 0,25.3'])
CB=[(-30.3,-61.1),(27.7,-61.1),(-30.3,-13.1),(27.7,-13.1)]; MF=[(-37.8,-4.4),(37.8,-4.4),(-37.8,51.2),(37.8,51.2)]
for x,y in CB: fo+=[f'UNISCI fondo GIRO O={x},{y},0   # TorreCoreBoard','| 0,1.3 4.55,1.3 4.55,2.6 ~3.4188,3.0688 2.95,4.2 2.95,9.3 ~2.7743,9.7243 2.35,9.9 0,9.9']
for x,y in MF: fo+=[f'UNISCI fondo GIRO O={x},{y},0   # TorreMillefori','| 0,1.3 3.75,1.3 3.75,2.6 ~3.184,2.834 2.95,3.4 2.95,5.5 ~2.774,5.924 2.35,6.1 0,6.1']
fo+=rip(AZL,rad('  UNISCI',F,-3,6,[(55,1.3),(63.9,1.3),(63.9,2.65),(63.35,3.25),(68,7.9),(68,9.2),(59,9.2),(58.2,8.4),(58.2,6.2),(55,3)],'GancioBaionetta'))
fo+=[f'UNISCI fondo CIL d=2.3 z=8.9..11.9 in {cc(CB)}   # Perno',f'UNISCI fondo CIL d=1.8 z=5..8.4 in {cc(MF[2:])}   # PernoMillefori']
for a,b in((-21.9,-18),(20.6,24)): fo+=[f'UNISCI fondo ESTR {YZ} n={a}..{b}   # LabbroCoreBoard',P([(-66.3,1.3),(-64.8,1.3),(-64.8,11.35),(-63.6,12.55),(-63.6,13.4),(-64.4,14.2),(-66.3,14.2)])]
for a,b in((-32.8,-28),(28,32.8)): fo+=[f'UNISCI fondo ESTR {YZ} n={a}..{b}   # LabbroMillefori',P([(-8.4,1.3),(-6.8,1.3),(-6.8,7.55),(-5.7,8.65),(-5.7,9.3),(-6.5,10.1),(-8.4,10.1)])]
# lingue a scatto
LING=[('CoreBoardDestra','x',(20,33.85,-27.5,-20.5),'-x',1),('CoreBoardSinistra','x',(-36.45,-22,-32.9,-27.1),'+x',-1)]
for n,_,(x0,x1,y0,y1),l,s in LING:
    fo+=zz('TOGLI',F,-1,5,[],n) [:1]+[cslot(x0,x1,y0,y1,1,l)]
    a,b=(20,31.35) if s>0 else (-33.95,-22); fo+=zz('TOGLI',F,1.9,3.5,[(a,y0-.5),(b,y0-.5),(b,y1+.5),(a,y1+.5)],'LinguaSottile')
    e=31.35 if s>0 else -33.95; pr=[(0,.5),(0,11.45),(-.9,11.95),(-.9,12.5),(.25,14.6),(2.5,14.6),(2.5,.5)]
    fo+=[f'UNISCI fondo ESTR O=0,{y0 if 0 else 0},0 X=1,0,0 Y=0,0,1 n={f(-y1)}..{f(-y0)}   # Scatto{n}',P([(e+s*u,z) for u,z in pr])]
for x in(-22,22):
    fo+=zz('TOGLI',F,-1,5,[],'ScattoMillefori')[:1]+[cslot(x-2.5,x+2.5,37.5,56.05,1,'-y')]
    fo+=zz('TOGLI',F,1.9,3.5,[(x-3,37.5),(x+3,37.5),(x+3,53.55),(x-3,53.55)],'LinguaSottile')
    fo+=[f'UNISCI fondo ESTR {YZ} n={x-2.5}..{x+2.5}   # ScattoMillefori',P([(53.55+u,z-3.8 if z>1 else z) for u,z in pr])]
# fermo della rotazione
fo+=['TOGLI fondo ESTR z=2.6..5   # Libera la linguetta',R(-26.5,-17.5,55.5,62.5),R(17.5,26.5,55.5,62.5)]
fo+=['RIPETI az= 72','  TOGLI fondo ESTR z=2.6..5   # Lingua sottile','  | 20,57 -7,57 -7,66 20,66','  TOGLI fondo ESTR z=-1..5   # LinguaFermo','  | 20,58.5 -7,58.5 -7,66 20,66 20,65 -4,65 -4,59.5 20,59.5',
 '  UNISCI fondo ESTR O=0,0,0 X=1,0,0 Y=0,0,1 n=-64.5..-60   # DenteFermo','  | -1.1,1.5 -1.1,4 -1.9,4 -3.8,2.5 -3.8,1.5','FINE']
fo+=['TOGLI fondo GIRO O=0,0,0   # Rifila','| 70.6,-1 82.6,-1 82.6,40 70.6,40']
fo+=['TOGLI fondo ESTR O=-34,0,0 X=0,1,0 Y=0,0,1 n=0..60   # PostoNicchia','| -73.4943,-2 -67.8943,3.6 -90,3.6 -90,-2']
fo+=[l for l in S['fondo'] if '# SedePiedino' in l]+['TOGLI fondo ESTR z=-1..5   # Feritoie']+ven(-56,-36)
B['fondo']=fo
json.dump(B,open('/home/claude/cad-tools4/blocchi.json','w'))
# ------------------------------------------------------------------ PRODUZIONE (stampaggio)
# sforma=1+ : il contorno vale all'estremo largo e si stringe verso +N (o +z); 1- verso il lato opposto.
T5,T1=math.tan(math.radians(.5)),math.tan(math.radians(1))
AZC=[13.1165,76.8835,112.5,157.5,202.5,247.5,283.1165,346.8835]   # davanti alle griglie, a 45 e 315 gradi, tiene un gancio elastico
cent=' '.join(','.join(f(c) for c in rot(a)((0,73))) for a in AZC)
AZLP=[22,58,104,256,302,338]
def fianchi(t,spans,z0,z1,r0,r1,verso,deg=.5):
    """toglie due cunei sottili dai fianchi di una costola radiale: larga da una parte, stretta verso 'verso'"""
    d=math.tan(math.radians(deg))*(z1-z0); o=[f'  TOGLI {t} ESTR O=0,{f(r1)},0 X=1,0,0 Y=0,0,1 n=0..{f(r1-r0)}   # Sformo fianchi']
    for a,b in spans:
        for u,s in((a,1),(b,-1)):
            u+=s*.004; k=d/(z1-z0)*.3; a0_,a1_=z0-.3,z1+.3
            o.append(P([(u-s*.2,a0_),(u-s*k,a0_),(u+s*(d+k),a1_),(u-s*.2,a1_)] if verso=='+' else [(u-s*.2,a0_),(u+s*(d+k),a0_),(u-s*k,a1_),(u-s*.2,a1_)]))
    return o
due=lambda op,t,pts,n,a=.85,b=2.25: rad(op,t,a,b,pts,n)+rad(op,t,-b,-a,pts,n)   # due costole affiancate: la vite forma il filetto nel solco
DU=[(.57,2.5),(-2.5,-.57)]; DA=[(.85,2.25),(-2.25,-.85)]
def cu_cost(az,pts,nm,r0,r1,crea=False):
    zz_=[p[1] for p in pts]; L=rip(az,due('  UNISCI','cupola_p',pts,nm,.57,2.5)); return L+rip(az,fianchi('cupola_p',DU,min(zz_),max(zz_),r0,r1,'-'))
alte=[(70.15,36.9),(76.2,36.9),(76.25,39.5),(81.3,39.5),(81,43.9),(79,53),(76.6,59),(73.8,64),(69.95,69.6)]
G=S['cupola'][1].replace('50.5,85.7 50.5,79.5 ~50.8,78.8','50.5,85.7 50.6,79.45 ~50.88,78.78').replace('52,78.5 ~53.6,80.1 55.2,78.5 62.8888,78.5','52,78.5 ~52.2005,79.2746 52.6,79.749 52.8,86.2 54.4,86.2 54.6,79.749 ~54.9995,79.2746 55.2,78.5 56.94,78.5 57.1,85 61.3,81 61.36,78.5 62.8888,78.5')
assert G.count('57.1,85')==1 and '50.6,79.45' in G
cu=cu_cost(AZC,alte,'Costola vite bassa',69.5,81.4)
cu=['CREA'+l.strip()[6:] if i==1 else l for i,l in enumerate(cu)]
cu+=['UNISCI cupola_p GIRO O=0,0,0   # Guscio',G]
cu+=rip([45*k for k in range(8)],due('  UNISCI','cupola_p',[(56.4,78.5),(62,78.5),(62,81.8),(56.4,86.2)],'Costola vite alta'))
cu+=rip([45*k for k in range(8)],fianchi('cupola_p',DA,78.4,81.6,56.95,61.3,'-',1))
def gri_p():
    # fori conici 0.5 gradi: 4.60 fuori, almeno 4.55 dentro; a fasce, perche' la parete e' curva
    import condotto as CD
    ban={}
    for u,z in H:
        n=math.sqrt(max(1,CD.rin(z)**2-u*u)); ban.setdefault(int(n//2),[]).append((u,z))
    o=[]
    for b,l in sorted(ban.items()):
        n0=2*b+6.5; o+=rip([45,315],[f'  TOGLI cupola_p ESTR O=0,{f(n0)},0 X=1,0,0 Y=0,0,1 n=0..9.5 sforma=0.5+   # Griglia','  | cerchi r=2.32: '+' '.join(f'{f(u)},{f(z)}' for u,z in l)])
    return o
cu+=rip([45,315],['  TOGLI cupola_p ESTR O=0,88,0 X=1,0,0 Y=0,0,1 n=0..11 sforma=0.5+   # FinestraGancio','  | -6.3,38.45 6.3,38.45 6.3,40.7 -6.3,40.7'])
B['cupola_p']=cu+gri_p()
# anello alto: piastra 2.2 con due gonne, sei dita elastiche per il disco
C8='0,58 41.0122,41.0122 58,0 41.0122,-41.0122 0,-58 -41.0122,-41.0122 -58,0 -41.0122,41.0122'
AZF=[22.5,112.5,157.5,202.5,247.5,337.5]
n='anello_alto_p'
L=rip([22.5+45*k for k in range(8)],rad('  UNISCI',n,-.7,.7,[(48,73.6),(61,73.6),(61,77),(48,77)],'Nervatura'),fianchi(n,[(-.7,.7)],73.6,76.2,47.9,61.1,'-'))
L[1]='  CREA'+L[1].strip()[6:]
# sei linguette a foglia lungo la circonferenza: si piegano nel piano degli strati, dentino vicino al capo libero.
# (dito, verso): il piede sta a 17 gradi dal dentino, lontano da chiave, bussole e costole del disco
FOGLIE=[(22.5,-1),(112.5,-1),(157.5,1),(202.5,-1),(247.5,1),(337.5,1)]
_pa=lambda R_,a:(R_*math.sin(math.radians(a)),R_*math.cos(math.radians(a)))
def foglia(v):
    r0,r1,a0,a1=44.1,46.0,-3.4,18.6; aw=16.6; rf=.8; g=math.degrees(rf/46)
    p=[_pa(r0,v*(a0+(a1-a0)*k/14)) for k in range(15)]+[_pa(47.7,v*a1),_pa(47.7,v*aw)]
    p+=[(lambda c,t:_pa(46+rf-rf*math.sin(t),v*(aw-g+g*math.cos(t))))(0,math.pi/2*k/4) for k in range(5)]
    p+=[_pa(r1,v*(aw-g+(a0-aw+g)*k/12)) for k in range(1,13)]
    return p
for a_,v_ in FOGLIE: L+=[f'RIPETI az= {a_}',f'  UNISCI {n} ESTR z=73.1..78 sforma=0.5+   # LinguettaDisco',P(foglia(v_)),f'  UNISCI {n} ESTR z=73.1..81.6 sforma=0.5+   # LinguettaDisco',P([p_ for p_ in foglia(v_) if math.hypot(*p_)<46.01]),'FINE']
L+=rip(AZF,rad('  UNISCI',n,-2.2,2.2,[(45.2,81.6),(46,81.6),(47,80.97),(47,80.12),(46.6,80.09),(45.9,79.39),(45.2,79.39)],'Dentino'),fianchi(n,[(-2.2,2.2)],79.4,81.6,46.02,47.1,'+',1),rad('  TOGLI',n,-2.45,2.45,[(45.87,72.9),(45.945,79.435),(46.6,80.09),(47.3,80.142),(47.3,72.9)],'Sotto il dentino esce dal basso'))
L+=['UNISCI anello_alto_p GIRO O=0,0,0   # Corona','| 47.46,73.1 49.2,73.1 49.3,76.3 60,76.3 60.1,73.1 62,73.1 61.92,78.1 ~61.8,78.3828 61.52,78.5 56.4,78.5 56,78.1 54.7314,78.1 54.71,78.95 ~53.6,79.7 52.49,78.95 52.4686,78.1 50.3,78.1 49.6,78.5 47.44,78.5 47.4,76.3',
 f'UNISCI {n} CIL d=6 z=73.1..77 in {C8} sforma=1-   # Bussola'.replace(f' in {C8} sforma=1-',f' sforma=1- in {C8}')]
L+=['UNISCI anello_alto_p CIL d=6 z=73.1..76.3 sforma=1- in 36,22 -36,22   # BussolaCamera','UNISCI anello_alto_p CIL d=6 z=76.3..78.5 sforma=1+ in 36,22 -36,22   # BussolaCamera']+rip(AZC2,['  UNISCI anello_alto_p ESTR z=76.3..78.5 sforma=1+   # LoboCamera','  | -2.75,42.6 2.75,42.6 2.75,49 -2.75,49'])
L+=['RIPETI az= 315','  UNISCI anello_alto_p CIL d=6 z=73.1..76.3 sforma=1- in 0,43   # BussolaChiave','  UNISCI anello_alto_p ESTR z=76.3..78.5 sforma=1+   # BaseChiave','  | -3.7,43 ~0,39.3 3.7,43 3.7,49 -3.7,49','  UNISCI anello_alto_p CIL d=4 z=78..82.5 sforma=1+ in 0,43   # Chiave','FINE']
L+=[f'TOGLI anello_alto_p CIL d=2.62 z=72.1..79.5 sforma=0.5- in {C8} 36,22 -36,22   # ForoVite']+rip([45*k for k in range(8)],['  TOGLI anello_alto_p ESTR z=78.1..79 sforma=1-   # ScaricoVite','  | -2.6,55.2 2.6,55.2 2.6,59.9 -2.6,59.9'])
B[n]=L
# disco: costole prima, poi la faccia
VS=[(23.3345,23.3345),(23.3345,-23.3345),(-23.3345,-23.3345),(-23.3345,23.3345)]
n='disco_p'
L=['CREA disco_p GIRO O=0,0,0   # CordoloScatto','| 47.8,78.55 47.2,78.55 46.5,79.15 46.5,79.85 46.7,80.02 47.8,80.02','INTERSECA disco_p ESTR z=78..81   # Sei tratti di cordolo davanti alle dita']
for a in AZF: L.append(P([rot(a)(p_) for p_ in ((-4,40),(4,40),(4.6,50),(-4.6,50))]))
L+=['RIPETI az= 315']+due('  UNISCI',n,[(40.15,87),(40.2,80.5),(46,80.5),(46,87)],'GuidaChiave',2.3,3.6)+fianchi(n,[(2.3,3.6),(-3.6,-2.3)],80.5,86.5,40,46.1,'-')+['FINE']
L+=rip(AZD,rad('  UNISCI',n,-.65,.65,[(40.12,87),(40.2,79.6),(45.6,79.6),(45.68,87)],'FermoVerso'),fianchi(n,[(-.65,.65)],79.6,86.5,40,45.8,'-'))
fd=S['disco_smd'][1].replace('16.7,88.5 48,88.5','16.7,88.5 48,88.5').replace('49.4,87.1 49.4,79 ~49.2536,78.6464 48.9,78.5 47.7,78.5 ~47.3464,78.6464 47.2,79 47.2,84.8','49.4,87.1 49.47,79 ~49.32,78.6464 48.97,78.5 47.75,78.5 ~47.4,78.6464 47.26,79 47.2,84.8').replace('16.2,86.3','16.23,86.3'); assert '49.47' in fd and '16.23' in fd
L+=['UNISCI disco_p GIRO O=0,0,0   # Faccia',fd]
i=next(k for k,l in enumerate(S['disco_smd']) if 'Collare' in l)-1
L+=[l.replace('disco_smd','disco_p').replace('0,88 9.928,88 ','0,88 9.98,88 ') for l in S['disco_smd'][i:i+4]]
L+=[f'UNISCI disco_p CIL d=4.51 z=81.5..88 sforma=0.5- in {cc(VS)}   # ColonnaScheda']
i=next(k for k,l in enumerate(S['disco_smd']) if 'SedeMic' in l)-1
L+=[l.replace('disco_smd','disco_p') for l in S['disco_smd'][i:i+4]]+[f'TOGLI disco_p CIL d=1.76 z=80.5..86.6 sforma=0.5+ in {cc(VS)}   # ForoVite']
B[n]=L
def rimpiazza(k,nuovo,*co):
    L=[l.replace(k+' ',nuovo+' ',1) if l.split()[0] in('CREA','UNISCI','TOGLI') else l for l in S[k]]
    for a,b in co: assert sum(a in l for l in L)==1,(k,a); L=[l.replace(a,b) for l in L]
    return L
B['anello_luce_p']=rimpiazza('anello_luce_smd','anello_luce_p',('12.35,88.1 ~','12.4,88.1 ~'),('15.8828,88.3828 16,88.1 16,86.25 17,86.25 17,84.7 16,83.7 16,81.85 ~15.9414,81.7086','15.85,88.3828 15.97,88.1 16,86.25 16.5,86.25 16.97,85.78 17,84.7 16,83.7 15.97,81.85 ~15.92,81.7086'),('13.65,81.65 ~13.5086,81.7086 13.45,81.85','13.7,81.65 ~13.55,81.7086 13.5,81.85'))
B['tasto_p']=rimpiazza('tasto','tasto_p',('10,85.4 10,82.85 ~10.1172','9.98,85.4 10.03,82.85 ~10.14'),('13.1,82.75 13.1,83.65 12,84.75 12,87.3','13.08,82.75 13.1,83.65 12,84.75 11.96,87.3'))
B['cappuccio_p']=rimpiazza('cappuccio_smd','cappuccio_p',('1.25,82.9 1.25,83.9','1.25,82.9 1.27,83.9'),('4.5,82 4.5,81.5 3.4,81.5 3.4,82.9','4.5,82 4.49,81.5 3.42,81.5 3.4,82.9'))
# anello basso
a0=S['anello_basso'][1].replace('79.3804,37 77.8804,37 ~77.4562,36.8243 77.2804,36.4 77.2804,33.1 ~76.8411,32.0393 75.7804,31.6','79.6,37 78.7,37 ~78.35,36.85 78.2,36.5 78,33.1 ~77.55,32.04 76.5,31.6').replace('68.8,29.8 ~','68.82,29.8 ~'); a0=a0.replace('80.7,30 80.7,31','80.68,30 80.7,31'); assert '80.68,30' in a0
AZA=[0,90,135,225,270]; n='anello_basso_p'
ab=rip([13.1165,346.8835,76.8835,283.1165],rad('  UNISCI',n,-.7,.7,[(61,31),(72,31),(72,33),(61,36)],'Nervatura'),fianchi(n,[(-.7,.7)],31.6,36,60.9,72.1,'+'))
se=lambda a:P([rot(a)(p_) for p_ in ((-4.4,60),(4.4,60),(6.2,85),(-6.2,85))])
ab=['CREA anello_basso_p GIRO O=0,0,0   # Gancio stoffa','| 79.05,34 79.1,38.2 79.6,39.9 80.2,39.9 81.3,39.35 81.3,38.5 80.18,38.5 80.18,34','INTERSECA anello_basso_p ESTR z=30..45   # Due ganci davanti alle griglie',se(45),se(315)]+ab
ab+=['UNISCI anello_basso_p GIRO O=0,0,0   # Labbro',a0]
ab+=[f'UNISCI anello_basso_p CIL d=6.74 z=29.2..36.9 sforma=0.5+ in {cent}   # Colonna']
ab+=rip([13.1165,346.8835,76.8835,283.1165],['  UNISCI anello_basso_p ESTR z=29.2..31.6 sforma=1+   # Mensola','  | 4.2,59.826 4.2,75 -4.2,75 -4.2,59.826 ~0,55.626','  UNISCI anello_basso_p CIL d=5.1 z=31..37 sforma=0.5+ in 0,59.826   # Bussola',
   '  TOGLI anello_basso_p CIL d=1.88 z=28..38 sforma=0.5+ in 0,59.826   # ForoVite'])
ab+=[f'TOGLI anello_basso_p CIL d=4.42 z=28.2..31.5 sforma=1+ in {cent}   # SedeTesta',f'TOGLI anello_basso_p CIL d=2.66 z=28.2..38 sforma=0.5+ in {cent}   # ForoVite']
ab+=rip(AZA,['  TOGLI anello_basso_p ESTR z=28..33 sforma=1+   # FinestraScatto','  | -4.65,70.55 4.65,70.55 4.65,74.65 -4.65,74.65'])
arc=lambda R_,a0_,a1_,k=8:[(R_*math.sin(math.radians(a0_+(a1_-a0_)*i/k)),R_*math.cos(math.radians(a0_+(a1_-a0_)*i/k))) for i in range(k+1)]
aE=9.; aL=5.3   # striscia fissa da una parte e libera dall'altra: un arco fisso ai due capi sarebbe troppo rigido
ab+=rip([45,315],['  TOGLI anello_basso_p ESTR z=28..41 sforma=0.5+   # Striscia elastica',P(arc(77.2,-aE,aL+.45)+arc(79,aL+.45,-aE)),'  TOGLI anello_basso_p ESTR z=28..41 sforma=0.5+   # Taglio libero',P(arc(76.4,aL-.05,aL+.95,2)+arc(82.5,aL+.95,aL-.05,2)),'  TOGLI anello_basso_p CIL d=2.6 z=28..38 in '+' '.join(f'{f(78.1*math.sin(math.radians(a)))},{f(78.1*math.cos(math.radians(a)))}' for a in(-aE,))+'   # Fine striscia'],
   )
B[n]=ab+[l.replace('z=28..31.8','z=28..31.8 sforma=1+').replace('-24.3,60 -24.1,67.5 -21,72.4 21,72.4 24.1,67.5 24.3,60','-24.8,60 -24.7,70.5 -22.6,72.7 22.6,72.7 24.7,70.5 24.8,60') for l in tacca(n)]
# camera in due gusci saldati ---------------------------------------------------------------
w=2.5; nu=lambda n_,u:((n_+u)*q,(n_-u)*q)
OP=[(24.75,58.69),nu(56,-26.55),(2.2,40.3845),(2.62,-7.6),(10.8,-16.2),(11.4,-51),(43.8,-51),(58.9,-30),(59.5,-2.5),(51.62,5.38),(51.62,13.4355),nu(56,26.83),(58.69,24.75)]
BP=[(24.75,58.69),nu(56,-26.55),(2.2,40.3845),(2.515,4.4),nu(33.45,27.23),nu(56,26.83),(58.69,24.75)]
inO,inB=off(OP,w),off(BP,w)
def vicino(L_,p_): return min(L_,key=lambda k:math.dist(k,p_))
SA=vicino(inO,(4.7,39.35)); SB=(57.,-4.2)      # il giunto passa per lo spigolo interno: ogni guscio esce libero dalla sua anima
tw=math.dist(SA,SB); tx,ty=(SB[0]-SA[0])/tw,(SB[1]-SA[1])/tw; mx,my=-ty,tx
WL=[(SA[0]-tx*3,SA[1]-ty*3),(SB[0]+tx*4,SB[1]+ty*4)]
def LL(e): a,b=WL; A=(a[0]-tx*200,a[1]-ty*200); C=(b[0]+tx*200,b[1]+ty*200); return [(A[0]-mx*e,A[1]-my*e),(C[0]-mx*e,C[1]-my*e),(C[0]+mx*e,C[1]+my*e),(A[0]+mx*e,A[1]+my*e)]
def semi(sgn):
    a,b=WL; e=200; A=(a[0]-tx*e,a[1]-ty*e); C=(b[0]+tx*e,b[1]+ty*e); return Polygon([A,C,(C[0]+sgn*mx*e,C[1]+sgn*my*e),(A[0]+sgn*mx*e,A[1]+sgn*my*e)])
def pezzo(pts,sgn,est=0):
    h=semi(sgn)
    if est: h=h.union(semi(-sgn).intersection(Polygon(LL(est)))).buffer(.0001,join_style=2)
    r=Polygon(pts).intersection(h)
    if r.geom_type!='Polygon': r=max(r.geoms,key=lambda k:k.area)
    r=r.simplify(.004); return list(r.exterior.coords)[:-1]
# soffitti e pavimenti: due falde che si incontrano sul giunto, 0.5 gradi nella direzione di uscita di ciascun guscio
y0=SA[1]; x0=SA[0]
gt=T5*ty   # pendenza lungo il giunto, dalla falda dietro
# davanti: g.t = gt e g.diag = -T5
gd=-T5/q; gy=(gt-tx*gd)/(ty-tx); gx=gd-gy
def falda(z,sgn,retro): # sgn +1 soffitto, -1 pavimento
    if retro: return (z-sgn*T5*y0,0.,sgn*T5)
    return (z-sgn*(gx*x0+gy*y0),sgn*gx,sgn*gy)
fz=lambda F,x,y:F[0]+F[1]*x+F[2]*y
AB=lambda F:'A='+','.join(f'{v:.7f}' for v in F)
CZ=26.55+T5*(SA[1]-4.4)   # sotto il pavimento alto, dove comincia la rampa
def cuneo(d,zt): # tutto quello che sta sotto la retta z = CZ+d-(y-4.4), fino alla quota zt
    zt-=.01; return [(4.0,19.5),(4.0,zt),(4.4+CZ+d-zt,zt),(4.4+CZ+d-19.5,19.5)]
def rampa(n,retro,d,zt):
    if retro: return [f'TOGLI {n} ESTR {YZ} n=-10..70   # Rampa a 45 gradi',P(cuneo(d,zt))]
    # davanti lo spigolo tagliato corre lungo l'asse della cassa: stessa sezione sul giunto, si allarga di 0.5 gradi verso la faccia davanti
    p=[]
    for y in(0.,20.):
        t=(y-SA[1])/ty; x=SA[0]+t*tx; p.append(((x-y)*q,CZ+d-(y-4.4),(x+y)*q))
    nj=59-sum(k[2] for k in p)/2; (u0,z0,_),(u1,z1,_)=p; m=(z1-z0)/(u1-u0); L_=lambda z:u0+(z-z0)/m
    zt=min(zt,30)-.02; o_=(nj+3)*T5*math.hypot(1,m)/abs(m)   # scostamento in u
    return [f'TOGLI {n} ESTR {FAC} n=-2..{f(nj+1)} sforma=0.5+   # Rampa a 45 gradi',P([(L_(19.5)-o_,19.5),(L_(zt)-o_,zt),(45,zt),(45,19.5)])]
def guscio(n,sgn):
    r=sgn<0; k=lambda z,s:falda(z,s,r); W=lambda F:','.join(f'{v:.7f}' for v in F)
    return [f'CREA {n} ESTR z=25..71   # Alto',P(pezzo(OP,sgn)),f'TAGLIA {n} sopra A={W(k(70,1))}   # Soffitto',f'TAGLIA {n} sotto A={W(k(26.55,-1))}   # Pavimento alto',
     f'UNISCI {n} ESTR z=20..31   # Basso',P(pezzo(BP,sgn)),f'TAGLIA {n} sotto A={W(k(21.4,-1))}   # Pavimento basso',
     *rampa(n,r,0,fz(k(26.55,-1),44.6,4.4)),
     f'TOGLI {n} IMPORTA {n.replace("camera","vano")}   # Vano']
def vano(n,sgn):
    r=sgn<0; k=lambda z,s:falda(z,s,r); W=lambda F:','.join(f'{v:.7f}' for v in F)
    return [f'CREA {n} ESTR z=28..69   # Alto',P(pezzo(inO,sgn,2)),f'TAGLIA {n} sopra A={W(k(67.3,1))}   # Soffitto',f'TAGLIA {n} sotto A={W(k(29.2,-1))}   # Pavimento alto',
     f'UNISCI {n} ESTR z=23..32   # Basso',P(pezzo(inB,sgn,2)),f'TAGLIA {n} sotto A={W(k(24.2,-1))}   # Pavimento basso',*rampa(n,r,w*math.sqrt(2),fz(k(29.2,-1),44.6,5.3))]
B['vano_davanti_p']=vano('vano_davanti_p',1); B['vano_dietro_p']=vano('vano_dietro_p',-1)
fr='camera_davanti_p'; AX='O=0,0,0 X=0.70710678,0.70710678,0 Y=0,0,1'  # piano n,z ; estrude verso u
cf=guscio(fr,1)
cf+=[f'UNISCI {fr} ESTR {FAC} n=1..8.2 sforma=0.5+   # BussolaVite','| cerchi r=2.95: '+cc(VC),
 f'TOGLI {fr} ESTR {FAC} n=-1..12 sforma=0.5+   # ForoCassa','| cerchi r=20.36: 0,45.5',f'TOGLI {fr} ESTR {FAC} n=-1..7 sforma=0.5+   # ForoVite','| cerchi r=1.3: '+cc(VC)]
for o_,c_ in OREC:
    cx,cy=c_   # asola aperta verso dietro: la vite chiude contro il fondo tondo e la camera non arretra
    sg=1 if cx>cy else -1; uo=(cx-cy)*q; no=(cx+cy)*q
    # orecchia allungata fino al giunto: sotto e dietro esce tutto con l'anima
    FR_=lambda l:P([nu(n_,u) for n_,u in l]); ue=uo+sg*4.2; gi=lambda u:(lambda A_,B_:A_[0]+(B_[0]-A_[0])*(u-A_[1])/(B_[1]-A_[1]))(*[((p_[0]+p_[1])*q,(p_[0]-p_[1])*q) for p_ in WL])
    if sg>0: st_=[(no,uo+4.2),(gi(uo+4.4)+.02,uo+4.4),(gi(25.5)+.02,25.5),(no,25.5)]
    else: st_=[(no,uo-4.2),(3.2+4.2-uo,uo-4.2),(gi(-26.9)+.6,3.2-gi(-26.9)-.6),(gi(-25.5)+.6,-25.5),(no,-25.5)]
    co_=[t for t in o_[0][2:].split()]; pp=[tuple(map(float,t.lstrip('~').split(','))) for t in co_]; an_=[t[0]=='~' for t in co_]; cur=[]
    def arco3(p1,p2,p3,k=8):
        ax,ay=p1;bx,by=p2;cx_,cy_=p3; d=2*(ax*(by-cy_)+bx*(cy_-ay)+cx_*(ay-by)); X_=((ax*ax+ay*ay)*(by-cy_)+(bx*bx+by*by)*(cy_-ay)+(cx_*cx_+cy_*cy_)*(ay-by))/d; Y_=((ax*ax+ay*ay)*(cx_-bx)+(bx*bx+by*by)*(ax-cx_)+(cx_*cx_+cy_*cy_)*(bx-ax))/d
        R_=math.hypot(ax-X_,ay-Y_); a1=math.atan2(ay-Y_,ax-X_); am=(math.atan2(by-Y_,bx-X_)-a1+math.pi)%(2*math.pi)-math.pi; a3=(math.atan2(cy_-Y_,cx_-X_)-a1+math.pi)%(2*math.pi)-math.pi
        if am*a3<0: a3+=2*math.pi*(1 if am>0 else -1)
        return [(X_+R_*math.cos(a1+a3*i/k),Y_+R_*math.sin(a1+a3*i/k)) for i in range(1,k)]
    for i_,p_ in enumerate(pp): cur+=arco3(pp[i_-1],p_,pp[i_+1]) if an_[i_] else [p_]
    pia=Polygon(cur).union(Polygon([nu(n_,u) for n_,u in st_])).simplify(.002)
    cf+=[f'UNISCI {fr} LOFT A={25.8-no*T5:.7f},{T5*q:.7f},{T5*q:.7f} B={28.2+no*T5:.7f},{-T5*q:.7f},{-T5*q:.7f}   # Orecchia',P(list(pia.exterior.coords)[:-1])]
    if sg<0: cf+=[f'TOGLI {fr} CIL d=2.4 z=24.8..30 in {f(cx)},{f(cy)}   # AsolaVite',f'TOGLI {fr} ESTR z=24.8..30   # AsolaVite',FR_([(no,uo-1.2),(no,uo+1.2),(28,uo+1.2+(no-28)*T1),(28,uo-1.2-(no-28)*T1)])]
    else: cf+=[f'TOGLI {fr} CIL d=2.5 z=24.8..30 sforma=1+ in {f(cx)},{f(cy)}   # ForoVite']   # qui la camera chiude il passaggio dietro: foro tondo fatto da una spina che esce verso il basso
# vite in alto: asola aperta verso DIETRO, chiusa davanti: la schiuma spinge la camera indietro e la vite si appoggia sul fondo tondo
ub=(36-22)*q; nb=58*q
def wn(u): # n del giunto a quota u
    a,b=[((p_[0]+p_[1])*q,(p_[0]-p_[1])*q) for p_ in WL]; return a[0]+(b[0]-a[0])*(u-a[1])/(b[1]-a[1])
def FR(l): return P([nu(n_,u) for n_,u in l])
bl=3.6
arco=[(nb+bl*math.cos(t),ub+bl*math.sin(t)) for t in [math.radians(k) for k in range(-90,91,15)]]
cf+=[f'UNISCI {fr} ESTR z=68.6..72.9   # BloccoVite',FR(arco+[(wn(ub+bl+.12)+.02,ub+bl+.12),(wn(ub-bl-.12)+.02,ub-bl-.12)]),
 f'TOGLI {fr} CIL d=1.8 z=70.45..74 in 36,22   # AsolaVite',f'TOGLI {fr} ESTR z=70.45..74   # AsolaVite',FR([(nb,ub-.9),(nb,ub+.9),(30,ub+.9+(nb-30)*T1),(30,ub-.9-(nb-30)*T1)])]
B[fr]=cf
rt='camera_dietro_p'
cr=guscio(rt,-1)
for x,z1 in((21,61.7),(41,61.7)):
    pl=P([(x-.9,-49.5),(x+.9,-49.5),(x+.45,1.5),(x-.45,1.5)])
    cr+=[f'UNISCI {rt} LOFT A={z1+49.5*T1:.6f},0,{T1:.7f} B=67.75,0,0   # Nervatura',pl,f'UNISCI {rt} LOFT A=28.4,0,0 B={34.4-49.5*T1:.6f},0,{-T1:.7f}   # Nervatura',pl]
cr+=[f'UNISCI {rt} ESTR O=0,-50,0 X=1,0,0 Y=0,0,1 n=-6..0 sforma=0.5-   # Nervatura',R(33.2,34.8,28.6,68),
 f'TOGLI {rt} ESTR O=0,-52,0 X=1,0,0 Y=0,0,1 n=-6..0 sforma=0.5+   # ForoFilo','| cerchi r=2.23: 21.5,42']
PS=f'O={SA[0]:.6f},{SA[1]:.6f},0 X={tx:.8f},{ty:.8f},0 Y=0,0,1'   # piano di saldatura; N = X x Y verso dietro
from shapely.geometry import LineString
def corda(poli,z=0):
    l=LineString([(SA[0]-tx*30,SA[1]-ty*30),(SB[0]+tx*30,SB[1]+ty*30)]).intersection(Polygon(poli)); ts=[(x-SA[0])*tx+(y-SA[1])*ty for x,y in l.coords]; return min(ts),max(ts)
(tl,tr_),(tb0,tb1)=corda(OP),corda(BP); zt=lambda z,s,t:fz(falda(z,s,True),SA[0]+t*tx,SA[1]+t*ty)
ZR=lambda t:CZ-(SA[1]+t*ty-4.4)   # rampa sul piano di giunzione
t0=min((abs(ZR(t)-zt(21.4,-1,t)),t) for t in [tl+(tb1-tl)*i/20000 for i in range(20001)])[1]
sec=[(tl,zt(21.4,-1,tl)),(t0,ZR(t0)),(tb1,ZR(tb1)),(tb1,zt(26.55,-1,tb1)),(tr_,zt(26.55,-1,tr_)),(tr_,zt(70,1,tr_)),(tl,zt(70,1,tl))]
an=lambda d,e=0:P([(t-e if t>tr_-6 else t,z_) for t,z_ in off(sec,d)])   # a destra la parete e' tagliata di sbieco: solco al centro
B[fr]+=[f'TOGLI {fr} ESTR {PS} n=-0.6..0.5 sforma=6-   # GolaGiunto',an(.75,.62),an(1.75,.8)]
B[rt]=cr+[f'UNISCI {rt} ESTR {PS} n=-0.36..0.05 sforma=42-   # LinguettaGiunto',an(.835,.62),an(1.665,.8)]
B['guarnizione_filo']=['CREA guarnizione_filo ESTR O=0,-51,0 X=1,0,0 Y=0,0,1 n=-2.5..0   # Colla','| cerchi r=2.2: 21.5,42','| cerchi r=1.2: 21.5,42']
# fondo: colonnine e ganci prima, poi la piastra
fp='fondo_p'
o=[]
def croce(x,y,a,z,t=1.5,z0=1.3,n='Colonnina'):
    return [f'UNISCI {fp} ESTR z={z0}..{z} sforma=0.5+   # {n}',P([(x-a,y-t/2),(x+a,y-t/2),(x+a,y+t/2),(x-a,y+t/2)]),f'UNISCI {fp} ESTR z={z0}..{z} sforma=0.5+   # {n}',P([(x-t/2,y-a),(x+t/2,y-a),(x+t/2,y+a),(x-t/2,y+a)])]
for x,y in((50,-20),(-50,-20)): o+=croce(x,y,5.8,25.3,t=1.6,n='AppoggioCamera')   # i bracci entrano nell'anello di rinforzo: niente spigolo che lo sfiora
o[0]='CREA'+o[0][6:]
for x,y in CB: o+=croce(x,y,3.05,9.9)
o+=[f'UNISCI fondo_p CIL d=2.34 z=9..11.9 sforma=0.5+ in {cc(CB)}   # Perno']
gp=[(53.5,1.3),(63.08,1.3),(63.12,3),(68,7.9),(67.98,9.2),(61.5,9.2),(53.5,3.2)]   # piede lungo verso l'interno: lo strappo tira gli strati uno dall'altro
o+=rip(AZLP,rad('  UNISCI',fp,1.6,3,gp,'GancioBaionetta'),rad('  UNISCI',fp,-3,-1.6,gp,'GancioBaionetta'),fianchi(fp,[(1.6,3),(-3,-1.6)],2.4,9.2,53.4,68.1,'+'),rad('  UNISCI',fp,-2,2,[(61.4,1.3),(63.08,1.3),(63.12,3),(64.6,4.5),(64.58,9.2),(63,9.2),(61.4,7)],'Anima'))
def lato(t,O,X,spans,z0,z1,n0,n1,verso='+',deg=.5): # come fianchi, su un asse qualsiasi
    d=math.tan(math.radians(deg))*(z1-z0); o=[f'TOGLI {t} ESTR O={O} X={X} Y=0,0,1 n={f(n0)}..{f(n1)}   # Sformo fianchi']
    for a,b in spans:
        for u,s in((a,1),(b,-1)): u+=s*.004; o.append(P([(u-s*.2,z0),(u,z0),(u+s*d,z1+.3),(u-s*.2,z1+.3)]))
    return o
for a,b in((-21.9,-18),(20.6,24)):
    o+=[f'UNISCI fondo_p ESTR {YZ} n={a}..{b}   # LabbroScheda',P([(-66.4,1.3),(-64.8,1.3),(-64.8,11.35),(-63.6,12.55),(-63.6,13.4),(-64.4,14.2),(-66.2,14.2)])]
    o+=lato(fp,'0,0,0','1,0,0',[(a,b)],2.4,14.2,63.5,66.5)
o+=['UNISCI fondo_p GIRO O=0,0,0   # Nervatura ad anello','| 56.3,1.3 58.1,1.3 58,8.5 56.4,8.5','UNISCI fondo_p GIRO O=0,0,0   # Anello di rinforzo esterno','| 58,1.3 63.06,1.3 63.06,3.3 62.8,3.6 58,3.6','UNISCI fondo_p GIRO O=0,0,0   # Piastra','| 0,0 69.9,0 ~70.395,0.205 70.6,0.7 70.59,1.9 ~70.4436,2.2536 70.09,2.4 0,2.4']
o+=rip(AZLP,['  TOGLI fondo_p ESTR z=-1..3.2 sforma=0.5+   # FinestraStampo','  | -3.25,63.07 3.25,63.07 3.25,68.25 -3.25,68.25'])
for a,b in((-21.9,-18),(20.6,24)): o+=[f'TOGLI fondo_p ESTR z=-1..5 sforma=0.5+   # FinestraStampo',R(a-.15,b+.15,-64.85,-63.35)]
pr=[(.1,.5),(.1,1.6),(0,11.45),(-.9,11.95),(-.9,12.5),(.25,14.6),(1.65,14.6),(1.8,.5)]
for e,s,y0_,y1,xe,l in((31.35,1,-18.8,-14.6,43.5,'+x'),(-33.95,-1,-32.9,-27.1,-44.2,'-x')):
    x0_,x1=(e+.1,xe) if s>0 else (xe,e-.1)
    o+=['TOGLI fondo_p ESTR z=-1..5 sforma=0.5+   # ScattoScheda',cslot(x0_,x1,y0_,y1,1.2,l)]+zz('TOGLI',fp,2.2,3.5,[(min(e+s*1.8,xe),y0_-.5),(max(e+s*1.8,xe),y0_-.5),(max(e+s*1.8,xe),y1+.5),(min(e+s*1.8,xe),y1+.5)],'LinguaSottile')
    o+=[f'UNISCI fondo_p ESTR O=0,0,0 X=1,0,0 Y=0,0,1 n={f(-y1)}..{f(-y0_)}   # ScattoScheda',P([(e+s*u,z) for u,z in pr])]
    x_=sorted((e-s*1,e+s*2)); o+=lato(fp,'0,0,0','0,1,0',[(y0_,y1)],2.4,14.6,x_[0],x_[1])
o+=['RIPETI az= 72','  TOGLI fondo_p ESTR z=2.4..7 sforma=1-   # Libera la lingua e il giro del dente','  | -9,58.4 27,58.4 27,70 -9,66','  TOGLI fondo_p ESTR z=-1..5 sforma=0.5+   # LinguaFermo','  | 20,58.5 -7,58.5 -7,66 20,66 20,65 -4,65 -4,59.5 20,59.5','  UNISCI fondo_p ESTR O=0,0,0 X=1,0,0 Y=0,0,1 n=-64.5..-60   # DenteFermo','  | -1.1,1.5 -1.12,4 -1.97,4 -3.8,2.3 -3.8,1.5','FINE']
def largo(l): # sedi dei piedini e feritoie: si aprono verso il basso
    m=re.search(r'z=(\S+)',l); return l.replace(m[0],m[0]+' sforma=0.5+')
o+=['UNISCI fondo_p CIL d=17.6 z=1.3..3.8 sforma=1+ in 35.7084,-45.7046 -35.7084,-45.7046 -41.3664,34.7105 41.3664,34.7105   # Pieno sopra i piedini']
o+=['TOGLI fondo_p ESTR z=2.4..12   # Libera le feritoie',P([(-26.9,-47),(-26.9,-57)]+[(x_,-math.sqrt(63.3**2-x_*x_)) for x_ in [-26.9+33.1*k/16 for k in range(17)]]+[(6.2,-47)]),R(-29.8,-26.8,-57,-47)]
o+=['TOGLI fondo_p ESTR O=-34,0,0 X=0,1,0 Y=0,0,1 n=0..60   # PostoNicchia','| -73.4943,-2 -67.8943,3.6 -90,3.6 -90,-2']+[x_ for px,py in((35.7084,-45.7046),(-35.7084,-45.7046),(-41.3664,34.7105),(41.3664,34.7105)) for x_ in(f'TOGLI fondo_p GIRO O={px},{py},0   # SedePiedino','| 0,-1 7.9,-1 7.7,0 6.75,.95 6.6,1 0,1'.replace(',.95',',0.95'))]+['TOGLI fondo_p ESTR z=-1..5 sforma=0.5+   # Feritoie']+ven(-56,-36)
B['fondo_p']=o
B['Vite_PT22x8']=['CREA Vite_PT22x8 GIRO O=0,0,0','| 0,-1.6 1.7,-1.6 1.9,-1.3 1.9,0 1.1,0 1.1,7.4 0.7,8 0,8','TOGLI Vite_PT22x8 ESTR z=-1.6..-0.7','| 0.866,0 0.433,0.75 -0.433,0.75 -0.866,0 -0.433,-0.75 0.433,-0.75']
B['Vite_PT22x10']=['CREA Vite_PT22x10 GIRO O=0,0,0','| 0,-1.6 1.7,-1.6 1.9,-1.3 1.9,0 1.1,0 1.1,9.4 0.7,10 0,10','TOGLI Vite_PT22x10 ESTR z=-1.6..-0.7','| 0.866,0 0.433,0.75 -0.433,0.75 -0.866,0 -0.433,-0.75 0.433,-0.75']
B['Vite_PT2x6']=['CREA Vite_PT2x6 GIRO O=0,0,0','| 0,-1.4 1.6,-1.4 1.8,-1.1 1.8,0 1,0 1,5.5 0.6,6 0,6','TOGLI Vite_PT2x6 ESTR z=-1.4..-0.6','| 0.866,0 0.433,0.75 -0.433,0.75 -0.866,0 -0.433,-0.75 0.433,-0.75']
B['Vite_PT3x10']=['CREA Vite_PT3x10 GIRO O=0,0,0','| 0,-1.65 1.6,-1.65 2.85,-0.4 2.85,0 1.5,0 1.5,9.4 1,10 0,10','TOGLI Vite_PT3x10 ESTR z=-1.65..-0.7','| 1.1547,0 0.5774,1 -0.5774,1 -1.1547,0 -0.5774,-1 0.5774,-1']
B['Guarnizione_microfono_smd']=[l.replace('CREA Guarnizione_microfono','CREA Guarnizione_microfono_smd') for l in S['Guarnizione_microfono@smd']]
B['Stoffa_microfono_smd']=[l.replace('CREA Stoffa_microfono','CREA Stoffa_microfono_smd') for l in S['Stoffa_microfono@smd']]
B['Cavo_piatto_2x5']=[l.replace('-6.75,-30.8 5.95,-30.8 5.95,-29.8 -6.75,-29.8','-6.75,-31.5 5.95,-31.5 5.95,-29.3 -6.75,-29.3') for l in S['Cavo_piatto_2x5']]
sc=list(S['Scheda_comandi'])
for i,l in enumerate(sc):
    if re.search(r'/LED(1|4|7|10) ',l): sc[i+1]=sc[i+1].replace('1.45','1.55')
B['Scheda_comandi']=sc
sp_=list(S['Scheda_principale']); i=next(k for k,l in enumerate(sp_) if 'cerchi r=0.3:' in l)
sp_[i:i+1]=[f'| {f(x-.3)},{f(y-h)} ~{f(x)},{f(y-h-.3)} {f(x+.3)},{f(y-h)} {f(x+.3)},{f(y+h)} ~{f(x)},{f(y+h+.3)} {f(x-.3)},{f(y+h)}' for y,h in((-63,.55),(-58.82,.3)) for x in(-6.72,1.92)]   # asole della presa USB-C, come nei file KiCad
B['Scheda_principale']=sp_
json.dump(B,open('/home/claude/cad-tools4/blocchi.json','w'))
with open('/home/claude/h2/finale/script/blocchi.md','w') as h:
    h.write('# Pezzi nuovi e cambiati, nella notazione del capitolo 3 della specifica\n\nGenerato da /home/claude/cad-tools4/blocchi.py. `sforma` = sformo in gradi. I condotti e la base sono scritti in Partdown (vedi progetto.md).\n')
    for k,v in B.items(): h.write(f'\n```text\nPEZZO {k}\n'+'\n'.join(v)+'\n```\n')
