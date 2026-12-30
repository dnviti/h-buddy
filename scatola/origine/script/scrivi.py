import sys,json,math,os,re
import tr; from tr import *
import blocchi as K, condotto as CD
tr.blocks.update({k:v for k,v in K.B.items()})
for k in tr.blocks: tr.blocks[k]=[l for l in tr.blocks[k] if 'reticolo' not in l]
tr.NN.update({'Cassa_DMA45-8':'cassa_dma45_8'})
OR=tr.OR
INJ='made by injection_mold'
def modi(mat,walls=4,infill=20,sup=False,weld=False,asa=True): # stampa in PETG per prima; poi ASA e iniezione
    p=f'print(walls: {walls}, infill: {infill}, supports: {"true" if sup else "false"})'; g=' then glue' if weld else ''
    return f'made by {p}{g}\n'+(f'  or made by {p}{g}, material "ASA"\n' if asa else '')+f'  or made by injection_mold{" then weld" if weld else ""}, {mat}'
PCABS='material "PC-ABS" (density: 1130 kg/m3, modulus: 2300 MPa, yield: 50 MPa)'
def testa(t,m,c,mk,o,bed='',pre='',des=None):
    return f'partdown 3\npart "{t}" {{\n{pre}  {m}\n  color "{c}"\n  {mk}\n'+(f'  designation "{des}"\n' if des is not None else '')+'\n'+'\n'.join(o)+'\n\n'+(f'  // Faccia sul piatto\n  {bed}\n' if bed else '')+OR+'\n}\n'
bedz=lambda z,d:f'frame print_bed = place(origin: [0, 0, {mm(z)}], z: [0, 0, {d}], x: [1, 0, 0])'
SC=[]
def w(n,s): write(n,s); SC.append(n+'.txt')
# ---- condotto: r = quanto entra nella cupola (+) o resta indietro (-)
def condotto(nome,d,mat,mk,col,tit,prod=False):
    o=['  // Lato: 1 = sinistra di chi ascolta, -1 = destra','  param lato: count = 1 in -1..1 "Lato"']
    s=q=math.sqrt(.5)
    def lofts(S,pre,op):
        for i,(n,pp) in enumerate(S):
            o.append(f'  frame {pre}{i}_piano = place(origin: [lato * {mm(n*q)}, {mm(n*q)}, 0], z: [lato * 0.70710678, 0.70710678, 0], x: [-0.70710678, lato * 0.70710678, 0])')
            pts=pp+[(-u,z) for u,z in reversed(pp)]
            o.append(f'  sketch {pre}{i} on {pre}{i}_piano {{ contorno = polygon([{", ".join(pt(p) for p in pts)}]) }}')
        for i in range(len(S)-1): o.append(f'  {pre}_{i+1} = '+(f'loft([{pre}{i}, {pre}{i+1}])' if op=='+' else f'cut(loft: [{pre}{i}, {pre}{i+1}])'))
    o.append('  // Pareti esterne del condotto, dalla flangia della cassa alla griglia'); 
    if not prod: lofts(CD.OU,'fuori','+')
    else: lofts(CD.AO,'fuori_a','+'); lofts(CD.BO,'fuori_b','+')
    o.append('  // Passaggio del suono'+(': due anime che escono da parti opposte, una si stringe e una si allarga' if prod else ''))
    if not prod: lofts(CD.IN,'dentro','-')
    else: lofts(CD.AI,'dentro_a','-'); lofts(CD.BI,'dentro_b','-')
    R1,c1=60.8916-2.4+d,(22.5084,34); R2,c2=88.6888-2.4+d,(-2.8856,22.6939); a=math.radians(24)
    P1=(c1[0]+R1*math.cos(a),c1[1]+R1*math.sin(a)); m1=(c1[0]+R1*math.cos(a/2),c1[1]+R1*math.sin(a/2)); P0=(c1[0]+R1,34)
    b=math.asin((79-c2[1])/R2); P2=(c2[0]+R2*math.cos(b),79); mm_=(a+b)/2; m2=(c2[0]+R2*math.cos(mm_),c2[1]+R2*math.sin(mm_))
    o+=[f'  // Sagomato sulla cupola: {"entra nella parete" if d>0 else "si ferma prima, per la guarnizione"} di {abs(d)} mm',
        f'  sketch sagoma_plan on xz {{ contorno = path([0, 15 mm], line({pt((P0[0],15))}), line({pt(P0)}), arc({pt(P1)}, through: {pt(m1)}), arc({pt(P2)}, through: {pt(m2)}), line([0, 79 mm])) }}','  sagoma = cut(sagoma_plan, axis: y, outside: true)']
    return o
co=condotto('condotto_p',-1.7,'','','','',True)
w('condotto_p.part','partdown 3\npart "Condotto" {\n  // why: chiude lo spazio tra cassa e griglia; richiesto dallo studio del suono\n  material "PETG"\n  color "#c9ccd0"\n  '+modi('material "ABS"',4,100,True)+'\n\n'+'\n'.join(co)+'\n  // Flangia della cassa sul piatto\n  frame print_bed = place(origin: [lato * 46.0327 mm, 46.0327 mm, 45.6 mm], z: [lato * -0.70710678, -0.70710678, 0], x: [0.70710678, lato * -0.70710678, 0])\n'+OR+'\n}\n')
# guarnizione curva tra condotto e cupola: stessa forma, solo lo strato di 1.7
E1=condotto('x',-0.12,'','','','',True); 
R1,c1=60.8916-2.4-1.7,(22.5084,34); R2,c2=88.6888-2.4-1.7,(-2.8856,22.6939); a=math.radians(24)
def prof(R1,R2):
    P1=(c1[0]+R1*math.cos(a),c1[1]+R1*math.sin(a)); m1=(c1[0]+R1*math.cos(a/2),c1[1]+R1*math.sin(a/2)); b=math.asin((79-c2[1])/R2); P2=(c2[0]+R2*math.cos(b),79); mmm=(a+b)/2; m2=(c2[0]+R2*math.cos(mmm),c2[1]+R2*math.sin(mmm))
    return f'path([0, 14 mm], line({pt((c1[0]+R1,14))}), line({pt((c1[0]+R1,34))}), arc({pt(P1)}, through: {pt(m1)}), arc({pt(P2)}, through: {pt(m2)}), line([0, 79 mm]))'
E1+=['  // Tolto quello che sta dietro','  sketch dietro_plan on xz { contorno = '+prof(R1,R2)+' }','  dietro = cut(dietro_plan, axis: y)','  // Non sale sul lembo della stoffa','  lembo = cut(below: xy(39.4 mm))']
w('guarnizione_griglia_p.part',testa('Guarnizione griglia','material "Schiuma" (density: 60 kg/m3)','#4a4d52','bought',E1,des='Schiuma adesiva a celle chiuse 3 mm, montata 1.7, larga 2.5'))
# ---- pezzi in PEZZO
def pez(nome,file,t,m,c,mk,bed='',des=None,pre='',sub={}):
    Pp=Part()
    if nome in SEP: pass
    build(nome,Pp)
    if file=='cupola':
        Pp.o+=['  // Condotti chiusi tra cassa e griglia, tutt\'uno con la cupola','  use condotto_sx = part("condotto.part", lato: 1)','  use condotto_dx = part("condotto.part", lato: -1)','  condotto_sinistro = import(condotto_sx)','  condotto_destro = import(condotto_dx)']
        i=next(k for k,l in enumerate(Pp.o) if 'Toglie: Griglia' in l); g=Pp.o[i:-5]; Pp.o=Pp.o[:i]+Pp.o[-5:]+g
    for s,h in sub.items(): 
        if nome+'/'+s in Pp.col: Pp.o.append(f'  color {Pp.col[nome+"/"+s][0]} "{h}"')
    w(file+'.part',testa(t,m,c,mk,Pp.o,bed,pre,des)); return Pp
bcam='frame print_bed = place(origin: [27 mm, -45.6 mm, 48 mm], z: [0, -1, 0], x: [1, 0, 0])'
PETG='material "PETG"'
def prod():
    B45='frame print_bed = place(origin: [41.7193 mm, 41.7193 mm, 45.5 mm], z: [0.70710678, 0.70710678, 0], x: [0.70710678, -0.70710678, 0])'
    BY='frame print_bed = place(origin: [27 mm, -51 mm, 48 mm], z: [0, -1, 0], x: [1, 0, 0])'
    A='material "ABS"'
    IM=[('cupola_p','Cupola','#7a8088',modi(PCABS),bedz(88.9,1)),('anello_basso_p','Anello basso','#363a40',modi(PCABS,4,100),bedz(29.2,-1)),('anello_alto_p','Anello alto','#363a40',modi(PCABS,4,100),bedz(73.1,-1)),('disco_p','Disco','#f1f0ec',modi(PCABS),bedz(88.5,1)),
     ('anello_luce_p','Anello luce','#d6eafa',modi('material "Policarbonato opalino" (density: 1200 kg/m3)',4,100,asa=False),bedz(88.5,1)),('tasto_p','Tasto','#f1f0ec',modi(A),bedz(88.3,1)),('cappuccio_p','Cappuccio microfono','#7a8088',modi(A),bedz(88,1)),
     ('camera_davanti_p','Camera, guscio davanti','#cdd0d4',modi(A,4,100,True,True),B45),('camera_dietro_p','Camera, guscio dietro','#b4b9bf',modi(A,4,100,False,True),BY),('fondo_p','Fondo','#3f454d',modi(PCABS,4,100),bedz(0,-1))]
    for n,t in (('vano_davanti_p','Vuoto camera davanti'),('vano_dietro_p','Vuoto camera dietro')): pez(n,n,t,PETG,'#9aa0a6','bought',pre="  // why: e' solo il vuoto da togliere al guscio, non si stampa. Soffitto e pavimento a mezzo grado, per uscire dallo stampo\n",des='Forma ausiliaria')
    for n,t,c,mk,bed in IM: pez(n,n,t,PETG,c,mk,bed)
FOA='material "Schiuma" (density: 60 kg/m3)'
RD='  // rough: densità media stimata, il peso vero non è nelle specifiche\n'
def comprati():
    C=dict(CO); 
    for n,file,t,m,c,des,sub in [('stoffa_cupola_h2','stoffa_cupola','Stoffa cupola',C['Stoffa_cupola'][1],'#8b9198',DES['Stoffa_cupola'],{}),
     ('Guarnizione_cassa','guarnizione_cassa','Guarnizione cassa',FOA,'#4a4d52','Schiuma a celle chiuse 2 mm, 46 x 46, montata 1.4',{}),
     ('guarnizione_condotto','guarnizione_condotto','Guarnizione condotto',FOA,'#4a4d52','Schiuma a celle chiuse 3 mm, cornice 46 x 46, montata 1.7',{}),('rondella_orecchia','rondella_orecchia','Rondella di schiuma',FOA,'#4a4d52','Schiuma 1.5 mm, anello 8 x 5.2, montata 1',{}),
     ('Scheda_principale','scheda_principale_p','Scheda principale','material "FR4" (density: 1850 kg/m3)','#1f6b46','Scheda principale SMD 65 x 55 mm, capitolo 11',{'U1':'#c4c7cb','J1':'#c4c7cb','J2':'#33373d','J4':'#efece2','J5':'#efece2','L1':'#5b626b','C3':'#2a4f8f','J6':'#33373d'}),
     ('Scheda_comandi','scheda_comandi_p','Scheda comandi','material "FR4" (density: 1850 kg/m3)','#1f6b46','Scheda comandi SMD, disco 79 mm, capitolo 11',{'J1':'#33373d','SW1':'#33373d'}),
     ('Cavo_piatto_2x5','cavo_piatto_p','Cavo piatto','material "TPU"','#9a9fa5','Cavo piatto 2x5 passo 2.54',{}),
     ('Guarnizione_microfono_smd','guarnizione_microfono_p','Guarnizione microfono',FOA,'#e6e6e2','Schiuma 2 mm, disco 6.4 con foro 2.5',{}),('Stoffa_microfono_smd','stoffa_microfono_p','Stoffa microfono',C['Stoffa_microfono'][1],'#8b9198','Rete elastica 0.6 mm, cerchio 38',{}),
     ('guarnizione_filo','passafilo_p','Passafilo','material "TPU"','#2c2e31','Passafilo morbido 4.4 mm, incollato',{}),
     ('Vite_PT22x10','vite_pt22x10','Vite autofilettante 2.2x10','material "304 stainless"','#c9ccd0','Autofilettante per plastica 2.2 x 10, testa 3.8',{}),('Vite_PT22x8','vite_pt22x8','Vite autofilettante 2.2x8','material "304 stainless"','#c9ccd0','Autofilettante per plastica 2.2 x 8, testa 3.8',{}),('Vite_PT2x6','vite_pt2x6','Vite autofilettante 2x6','material "304 stainless"','#c9ccd0','Autofilettante per plastica 2 x 6, testa 3.6',{}),('Vite_PT3x10','vite_pt3x10','Vite autofilettante 3x10','material "304 stainless"','#c9ccd0','Autofilettante per plastica 3 x 10, testa bassa 5.7',{})]:
        pez(n,file,t,m,c,'bought',des=des,pre=RD if '(density' in m else '',sub=sub)
    # cassa e membrana
    P0=Part(); build('Cassa_DMA45-8',P0); t,m,c,sub=CO['Cassa_DMA45-8']
    for s,h in sub.items(): P0.o.append(f'  color {P0.col["Cassa_DMA45-8/"+s][0]} "{h}"')
    w('cassa_dma45_8.part',testa(t,m,c,'bought',P0.o,des=DES['Cassa_DMA45-8'],pre=RD))
    P0=Part(); P0.solo=1; build('Cassa_DMA45-8',P0); w('membrana_cassa.part',testa('Membrana cassa','material "Cartone" (density: 700 kg/m3)','#d9dbde','bought',P0.o,des=''))
    for n in ('vite_pt22x10','vite_pt22x8','vite_pt2x6','vite_pt3x10'):
        s=open(f'{tr.OUT}/{n}.part.txt').read(); z=0
        if n=='inserto_m3x5_7': z=-4.4
        open(f'{tr.OUT}/{n}.part.txt','w').write(s.replace(OR,f'  frame sotto_testa = place(origin: [0, 0, {mm(z)}], z: [0, 0, 1], x: [1, 0, 0])\n'+OR))
if __name__=='__main__':
    prod(); comprati(); print(len(SC),'file')
