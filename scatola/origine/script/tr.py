import re,math,sys,os,json
import numpy as np
SPEC='/home/claude/h2/specifiche-v3.md'; OUT='/home/claude/cad-cb29/project'
txt=open(SPEC,encoding='utf8').read()
blocks={}
for b in re.findall(r'```text\n(PEZZO .*?)```',txt,re.S):
    L=b.strip().split('\n'); blocks[L[0][6:].strip()]=L[1:]
def f(v):
    s=f'{v:.6f}'.rstrip('0').rstrip('.'); return '0' if s in('-0','0') else s
def mm(v): s=f(v); return '0' if s=='0' else s+' mm'
def pt(p): return '['+', '.join(mm(c) for c in p)+']'
def dr(p): return '['+', '.join((f'{c:.9f}'.rstrip('0').rstrip('.') if abs(c)>1e-12 else '0') for c in p)+']'
def snake(s): return re.sub(r'(?<=[a-z0-9])(?=[A-Z])','_',s).lower().replace(' ','_').replace('-','_')
def contour(s):
    s=s.strip()[1:].strip()
    m=re.match(r'cerchi r=([\d.]+):\s*(.*)',s)
    if m: return ('c',float(m[1]),[tuple(map(float,p.split(','))) for p in m[2].split()])
    P=[]
    for t in s.split():
        a=t.startswith('~'); P.append((a,)+tuple(map(float,t.lstrip('~').split(','))))
    return ('p',P)
def xf(c,fn):
    if c[0]=='c': return ('c',c[1],[fn(p) for p in c[2]])
    return ('p',[(a,)+tuple(fn((x,y))) for a,x,y in c[1]])
def rot(a):
    a=math.radians(a); return lambda p:(p[0]*math.cos(a)+p[1]*math.sin(a),-p[0]*math.sin(a)+p[1]*math.cos(a))
def shape(c):
    if c[0]=='c':
        if len(c[2])==1: return [f'circle(r: {mm(c[1])}, center: {pt(c[2][0])})']
        return [f'repeat(circle(r: {mm(c[1])}), at: [{", ".join(pt(p) for p in c[2])}])']
    P=c[1]
    if not any(a for a,_,_ in P): return ['polygon(['+', '.join(pt(p[1:]) for p in P)+'])']
    o=[pt(P[0][1:])];i=1
    while i<len(P):
        if P[i][0]:
            n=P[(i+1)%len(P)]; o.append(f'arc({pt(n[1:])}, through: {pt(P[i][1:])})'); i+=2
        else: o.append(f'line({pt(P[i][1:])})'); i+=1
    return ['path('+', '.join(o)+')']
def poly(c):
    return [(x,y) for _,x,y in c[1]]
def inside(p,Q):
    r=False
    for i in range(len(Q)):
        a,b=Q[i],Q[i-1]
        if (a[1]>p[1])!=(b[1]>p[1]) and p[0]<(b[0]-a[0])*(p[1]-a[1])/(b[1]-a[1])+a[0]: r=not r
    return r
class Part:
    def __init__(s): s.o=[]; s.n={}; s.col={}
    def name(s,b):
        b=snake(b)
        if b in('in','on','material','area','volume','mass'): b+='_1'
        s.n[b]=s.n.get(b,0)+1
        return b if s.n[b]==1 else f'{b}_{s.n[b]}'
    def sketch(s,nm,plane,cs):
        # contorni dentro altri = fori
        outer=[];holes=[]
        flat=[]
        for c in cs:
            if c[0]=='c' : flat.append((c,c[2][0],None if len(c[2])>1 else (c[2][0],c[1])))
            else: flat.append((c,c[1][0][1:],poly(c)))
        for i,(c,p,_) in enumerate(flat):
            d=0
            for j,(k,q,Q) in enumerate(flat):
                if i==j or Q is None: continue
                if k[0]=='c':
                    if math.dist(q,p)<k[1] and (c[0]!='c' or k[1]>c[1]): d+=1
                elif inside(p,Q): d+=1
            (holes if d%2 else outer).append(c)
        L=[f'  sketch {nm}_plan on {plane} {{']
        ns=[]
        for k,(cl,pre) in enumerate([(outer,'contorno'),(holes,'foro')]):
            for i,c in enumerate(cl):
                v=pre if len(cl)==1 else f'{pre}_{i+1}'; ns.append((k,v)); L.append(f'    {v} = {shape(c)[0]}')
        if len(ns)>1:
            e=' + '.join(v for k,v in ns if k==0); h=[v for k,v in ns if k==1]
            L.append(f'    sezione = {"("+e+")" if h and "+" in e else e}'+''.join(' - '+v for v in h))
        s.o+=L+['  }']
    def plane(s,nm,O,X,Y):
        N=np.cross(X,Y)
        if abs(N[2]-1)<1e-9 and abs(X[0]-1)<1e-9: return f'xy({mm(O[2])})' if abs(O[2])>1e-9 else 'xy'
        s.o.append(f'  frame {nm}_piano = place(origin: {pt(O)}, z: {dr(N)}, x: {dr(X)})'); return nm+'_piano'
    def giro(s,op,nm,c,O,rem):
        s.o.append(f'  // {rem}')
        pl='xz' if O[0]==O[1]==O[2]==0 else s.plane(nm,O,(1,0,0),(0,0,1))
        s.sketch(nm,pl,[c])
        s.o.append(f'  {nm} = '+{'+':f'revolve({nm}_plan, axis: y)','-':f'cut({nm}_plan, axis: y)','&':f'cut({nm}_plan, axis: y, outside: true)'}[op])
    def estr(s,op,nm,cs,O,X,Y,a,b,st,rem):
        O,X,Y=map(np.array,(O,X,Y)); O=O.astype(float); N=np.cross(X,Y)
        s.o.append(f'  // {rem}')
        if st is not None and re.search(r'[+-] deg$',str(st)):  # sforma=1+ : si stringe verso +N ; 1- : verso -N. Il contorno vale all'estremo largo
            v=st[-5]; g=st[:-5]; fl=(op=='+' and v=='-') or (op=='-' and v=='+')
            if fl: O=O+(b if op=='+' else a)*N; Y=-Y; cs=[xf(c,lambda p:(p[0],-p[1])) for c in cs]
            else: O=O+(a if op=='+' else b)*N
            pl=s.plane(nm,O,X,Y); s.sketch(nm,pl,cs)
            s.o.append(f'  {nm} = extrude({nm}_plan, {mm(b-a)}, draft: {g} deg)' if op=='+' else f'  {nm} = cut({nm}_plan, depth: {mm(b-a)}, draft: {g} deg)'); return
        if op=='+':
            pl=s.plane(nm,O+a*N,X,Y); s.sketch(nm,pl,cs)
            s.o.append(f'  {nm} = extrude({nm}_plan, {mm(b-a)}{f", draft: {st}" if st is not None else ""})')
        elif op=='-':
            pl=s.plane(nm,O+b*N,X,Y); s.sketch(nm,pl,cs)
            s.o.append(f'  {nm} = cut({nm}_plan, depth: {mm(b-a)}{f", draft: {st}" if st is not None else ""})')
        else:
            pl=s.plane(nm,O,X,Y); s.sketch(nm,pl,cs)
            s.o.append(f'  {nm} = cut({nm}_plan, outside: true)')
    def loft(s,op,nm,c,A,B,rem):
        """prisma verticale tra due piani z=z0+gx*x+gy*y"""
        s.o.append(f'  // {rem}')
        for t,(z0,gx,gy) in (('sotto',A),('sopra',B)):
            N=np.array([-gx,-gy,1.]); N/=np.linalg.norm(N); X=np.array([1.,0,gx]); X/=np.linalg.norm(X); Y=np.cross(N,X)
            s.o.append(f'  frame {nm}_{t}_piano = place(origin: {pt((0,0,z0))}, z: {dr(N)}, x: {dr(X)})')
            q=[np.array([x,y,gx*x+gy*y]) for x,y in poly(c)]
            s.o.append(f'  sketch {nm}_{t} on {nm}_{t}_piano {{ contorno = polygon([{", ".join(pt((p@X,p@Y)) for p in q)}]) }}')
        s.o.append(f'  {nm} = '+(f'loft([{nm}_sotto, {nm}_sopra])' if op=='+' else f'cut(loft: [{nm}_sotto, {nm}_sopra])'))
SEP={'Cassa_DMA45-8':'membrana','Interruttore_MTS-203':'dado'}
WHY={'+':'Aggiunge: ','-':'Toglie: ','&':'Tiene solo: '}
def build(nome,P=None,skip=lambda l:False):
    P=P or Part(); L=blocks[nome]; i=0; az=None; steps=[]
    while i<len(L):
        l=L[i].strip()
        if l.startswith('RIPETI'): az=[float(x) for x in l.split('=')[1].split()]; i+=1; continue
        if l=='FINE': az=None; i+=1; continue
        cs=[]; j=i+1
        while j<len(L) and L[j].strip().startswith('|'): cs.append(L[j]); j+=1
        steps.append((l,cs,az)); i=j
    if nome=='cupola': steps=cupola(P,steps)
    solo=getattr(P,'solo',None)
    for l,cs,az in steps:
        if nome in SEP and (l.split()[1].endswith('/'+SEP[nome]))!=bool(solo): continue
        l,_,lab=l.partition('#'); lab=lab.strip(); w=l.split()
        v=w[0]; tgt=w[1]; form=w[2]
        if v=='PARTI':
            P.o+=['  // Parte dal pezzo intero, così lo segue se cambia',f'  intero = import("{w[2]}.part")']; continue
        op={'CREA':'+','UNISCI':'+','TOGLI':'-','INTERSECA':'&','TAGLIA':'-'}[v]
        base=lab or (tgt.split('/')[1] if '/' in tgt else 'corpo')
        nm=P.name(base) if form!='FORO_PONTE' else base; rem=('Taglia: ' if v=='TAGLIA' else WHY[op])+(lab or base).replace('_',' ')
        kv=dict(re.findall(r'(\w+)=(\S+)',l))
        if nome=='Stoffa_cupola':
            q=contour(cs[0])[1]
            i=[k for k,v in enumerate(q) if v[1:]==(53.6,80.1)][0]
            q=q[:i]+[(False,52.,78.55),q[i],(False,55.2,78.55)]+q[i+1:]
            P.o.append('  // why: i due trattini dritti di 0.05 ai capi della scanalatura evitano un falso difetto del solido; spostano la curva di meno di 0.001')
            P.giro('+','telo',('p',q),(0,0,0),'Telo teso: 0.6 dove è libero, 0.4 dove è stretto'); continue
        if form=='GIRO':
            O=tuple(map(float,kv['O'].split(',')))
            for k,a in enumerate(az or [0]):
                o=rot(a)(O[:2]); n2=nm if k==0 else P.name(base)
                P.giro(op,n2,contour(cs[0]),(o[0],o[1],O[2]),rem)
        elif form=='ESTR':
            st='45 deg' if 'stringe' in kv else (kv['sforma']+' deg' if 'sforma' in kv else None)
            if 'z' in kv:
                a,b=map(float,kv['z'].split('..')); C=[contour(c) for c in cs]
                C=[xf(c,rot(t)) for t in (az or [0]) for c in C]
                if 'sforma' in kv and len(cs)==1:
                    for k,c in enumerate(C): P.estr(op,nm if k==0 else P.name(base),[c],(0,0,0),(1,0,0),(0,1,0),a,b,st,rem)
                    continue
                if op=='&' and nome.startswith('prova'):
                    P.estr(op,nm,C,(0,0,0),(1,0,0),(0,1,0),a,b,None,rem)
                    if nome=='prova_cupola': P.o+=['  // Taglio in alto a z=60','  taglio_alto = cut(above: xy(60 mm))']
                else: P.estr(op,nm,C,(0,0,0),(1,0,0),(0,1,0),a,b,st,rem)
            else:
                O,X,Y=[tuple(map(float,kv[k].split(','))) for k in 'OXY']; a,b=map(float,kv['n'].split('..'))
                if nome=='Interruttore_MTS-203' and base in('collo_filettato','leva'): a-=.01
                for k,t in enumerate(az or [0]):
                    r=rot(t); q=lambda p:(*r(p[:2]),p[2])
                    n2=nm if k==0 else P.name(base)
                    P.estr(op,n2,[contour(c) for c in cs],q(O),q(X),q(Y),a,b,st,rem)
        elif form=='IMPORTA':
            P.o+=[f'  // {rem}',f'  {nm} = cut(import: "{w[3]}.part")']
        elif v=='TAGLIA':  # TAGLIA pezzo sopra|sotto A=z0,gx,gy
            z0,gx,gy=map(float,kv['A'].split(',')); N=np.array([-gx,-gy,1.]); N/=np.linalg.norm(N); X=np.array([1.,0,gx]); X/=np.linalg.norm(X)
            P.o+=[f'  // {rem}',f'  frame {nm}_piano = place(origin: {pt((0,0,z0))}, z: {dr(N)}, x: {dr(X)})',f'  {nm} = cut({"above" if form=="sopra" else "below"}: {nm}_piano)']
        elif form=='LOFT':
            P.loft(op,nm,contour(cs[0]),tuple(map(float,kv['A'].split(','))),tuple(map(float,kv['B'].split(','))),rem)
        elif form=='CIL':
            d=float(kv['d']); a,b=map(float,kv['z'].split('..')); pts=[tuple(map(float,p.split(','))) for p in l.split(' in ')[1].split()]
            pts=[rot(t)(p) for t in (az or [0]) for p in pts]
            g=[]
            for p in pts:
                for h in g:
                    if all(math.dist(p,q)>=d for q in h): h.append(p); break
                else: g.append([p])
            P.estr(op,nm,[('c',d/2,h) for h in g],(0,0,0),(1,0,0),(0,1,0),a,b,kv['sforma']+' deg' if 'sforma' in kv else None,rem)
        elif form=='FORO_PONTE':
            d=float(kv['d']); D,H=map(float,kv['lamatura'].split('x')); s=float(kv['strato']); z=float(kv['z'])
            pts=[tuple(map(float,p.split(','))) for p in l.split(' in ')[1].split()]; at='['+', '.join(map(pt,pts))+']'
            def lay(n,sh,z0,h,r):
                n=P.name(n); P.o.extend([f'  // {r}',f'  sketch {n}_plan on xy({mm(z0+h)}) {{']+['    '+x for x in sh]+['  }',f'  {n} = cut({n}_plan, depth: {mm(h)})'])
            t=d+.02
            lay('lamatura',[f'contorno = repeat(circle(d: {mm(D)}), at: {at})'],z,H,'Sede della testa della vite, dal basso')
            lay('ponte_1',[f'striscia = rect({mm(D+1)}, {mm(t)})',f'tondo = circle(d: {mm(D)})',f'contorno = repeat(striscia & tondo, at: {at})'],z+H,s,'Primo strato-ponte: si stampa senza supporti')
            lay('ponte_2',[f'contorno = repeat(rect({mm(t)}, {mm(t)}), at: {at})'],z+H+s,s,'Secondo strato-ponte')
            top={'anello_basso':40,'ponte_comandi':85,'fondo':10}.get(nome,100)
            lay('foro_vite',[f'contorno = repeat(circle(d: {mm(d)}), at: {at})'],z+H+2*s,top-(z+H+2*s),'Foro passante della vite M2')
        P.col[tgt]=P.col.get(tgt,[])+[nm]
    return P
def cupola(P,steps):
    # le colonne vanno fatte prima del guscio: (profilo ∩ tondo) da solo, poi si unisce il guscio
    out=[];i=0
    pr=[s for s in steps if '# Colonna' in s[0]][0]; to=[s for s in steps if '# Tondo' in s[0]][0]; az=pr[2]
    C=[xf(contour(to[1][0]),rot(a)) for a in az]
    P.o.append('  // why: le colonne vengono prima del guscio, perché il taglio obliquo deve toccare solo loro')
    P.estr('+',P.name('Colonna'),C,(0,0,0),(1,0,0),(0,1,0),36.9,53.4,None,'Otto colonne con inserto, per le viti da sotto')
    prof=contour(pr[1][0])
    for a in az:
        r=rot(a); X=(*r((0,1)),0.); n=P.name('Taglio colonna')
        P.o.append('  // Fianco a 45° e scarico per labbro e stoffa')
        pl=P.plane(n,np.array(X)*0+np.cross(X,(0,0,1))*3.5,X,(0,0,1))
        P.o+=[f'  sketch {n}_plan on {pl} {{','    intorno = rect(20 mm, 24 mm, center: [77 mm, 45 mm])',f'    profilo = {shape(prof)[0]}','    sezione = intorno - profilo','  }',f'  {n} = cut({n}_plan, depth: 7 mm)']
    return [s for s in steps if '# Colonna' not in s[0] and '# Tondo' not in s[0] and 'CORPO' not in s[0]]

PR='made by print(walls: 4, infill: 20)'
ST=dict(cupola=('Cupola','#7a8088',88.9,1),anello_basso=('Anello basso','#363a40',29.2,0),anello_alto=('Anello alto','#363a40',73.1,0),disco=('Disco','#f1f0ec',88.5,1),
 anello_luce=('Anello luce','#d6eafa',88.5,1),tasto=('Tasto','#f1f0ec',88.3,1),cappuccio_mic=('Cappuccio microfono','#7a8088',88,1),
 staffa_mic=('Staffa microfono','#e08a45',76.5,0),ponte_comandi=('Ponte comandi','#e08a45',74.8,0),camera_sx=('Camera sinistra','#cdd0d4',None,0),coperchio_sx=('Coperchio sinistro','#e08a45',None,0),
 base=('Base','#3f454d',29.2,1),fondo=('Fondo','#3f454d',0,0),distanziale=('Distanziale','#cdd0d4',0,0),
 prova_cupola=('Prova cupola','#7a8088',60,1),prova_anello=('Prova anello','#e08a45',29.2,0),prova_disco=('Prova disco','#f1f0ec',88.5,1))
FO='material "Schiuma" (density: 60 kg/m3)'
CO={'Millefori':('Basetta principale','material "FR4" (density: 1850 kg/m3)','#2f8a5b',{'saldature_e_fili_ingombro':'#c9bfa5','H1_con_cavo_innestato':'#8c9096','U2_amplificatore_sinistro':'#3b6fb5','U3_amplificatore_destro':'#3b6fb5','C1_coricato':'#2a4f8f','C2_coricato':'#2a4f8f','resistenze_dietro':'#d9c08a','resistenze_davanti':'#d9c08a','R5':'#d9c08a','D1':'#c96a74','fili_microfoni':'#c9bfa5','fili_interruttore':'#c9bfa5','fili_comandi':'#c9bfa5'}),
'ESP32-S31_CoreBoard':('CoreBoard ESP32-S31','material "FR4" (density: 1850 kg/m3)','#2b2f36',{'RJ45':'#c4c7cb','USB_A':'#c4c7cb','USB_C_UART':'#c4c7cb','USB_C_DBG':'#c4c7cb','J2_con_cavo_innestato':'#8c9096','J2_base':'#33373d','modulo_ESP32':'#c4c7cb','trasformatore_rete':'#33373d','J5_ponticello':'#c9a24a','J9_presa_cassa':'#efece2','pulsanti':'#efece2','antenna':'#c9a24a'}),
'Cavo_USB-C':('Cavo USB-C','material "TPU"','#9a9fa5',{}),
'Cassa_DMA45-8':('Cassa Dayton DMA45-8','material "Cassa" (density: 3000 kg/m3)','#5b626b',{'cestello':'#4a5058','magnete':'#c4c7cb'}),
'Guarnizione_cassa':('Guarnizione cassa',FO,'#4a4d52',{}),'Guarnizione_microfono':('Guarnizione microfono',FO,'#e6e6e2',{}),
'Schiuma_dietro_microfono':('Schiuma dietro microfono',FO,'#e6e6e2',{}),
'IM72D128V01_su_strisciolina_Infineon':('Microfono IM72D128V01','material "Poliimmide" (density: 1420 kg/m3)','#d08a3a',{'chip':'#c4c7cb','fili_ingombro':'#c96a74'}),
'Basetta_comandi':('Basetta comandi','material "FR4" (density: 1850 kg/m3)','#3a9a70',{'saldature_e_fili_ingombro':'#c9bfa5','tasto':'#c4c7cb','stelo_del_tasto':'#efece2','LED_WS2812B':'#ffffff'}),
'Interruttore_MTS-203':('Interruttore MTS-203','material "Interruttore" (density: 3000 kg/m3)','#c23b3b',{'collo_filettato':'#c4c7cb','leva':'#dfe1e4'}),
'Guarnizione_coperchio_sinistra':('Guarnizione coperchio sinistra',FO,'#4a4d52',{}),'Schiuma_appoggio':('Schiuma appoggio',FO,'#4a4d52',{}),
'Piedino_adesivo':('Piedino adesivo','material "TPU"','#2c2e31',{}),
'Stoffa_cupola':('Stoffa cupola','material "Rete elastica" (density: 400 kg/m3)','#8b9198',{}),'Stoffa_microfono':('Stoffa microfono','material "Rete elastica" (density: 400 kg/m3)','#8b9198',{}),
'Vite_M2x10':('Vite M2x10','material "304 stainless"','#c9ccd0',{}),'Vite_M3x12':('Vite M3x12','material "304 stainless"','#c9ccd0',{}),'Inserto_M2x4x3.5':('Inserto M2x4x3.5','material "360 brass"','#d8b75a',{}),'Dado_M3':('Dado M3','material "304 stainless"','#c9ccd0',{})}
DES={'Vite_M2x10':'M2x10, testa cilindrica 3.8 x 2, esagono incassato 1.5','Vite_M3x12':'M3x12, testa cilindrica 5.5 x 3, esagono incassato','Inserto_M2x4x3.5':'Inserto a caldo ottone M2 x 4 x 3.5','Dado_M3':'Dado M3, chiave 5.5, alto 2.4','Cassa_DMA45-8':'Dayton Audio DMA45-8','ESP32-S31_CoreBoard':'ESP32-S31-Function-CoreBoard-1','IM72D128V01_su_strisciolina_Infineon':'IM72D128V01 su striscia flessibile Infineon 25 x 4.5 mm','Schiuma_dietro_microfono':'Schiuma 2 mm, 7.1 x 7.6 mm senza foro','Interruttore_MTS-203':'MTS-203','Piedino_adesivo':'Piedino adesivo 12.7 x 3.5 mm','Schiuma_appoggio':'Disco di schiuma 9 mm, spesso 2 mm','Guarnizione_cassa':'Schiuma 2 mm, 46 x 46 mm','Guarnizione_microfono':'Schiuma adesiva 2 mm, 7.1 x 7.6 mm, foro 2.5','Guarnizione_coperchio_sinistra':'Schiuma 2 mm, sagoma del coperchio','Millefori':'Basetta millefori 60 x 80 mm con 2 amplificatori, H1, resistenze, D1, C1 e C2','Basetta_comandi':'Basetta 30 x 35 mm con pulsante e WS2812B','Cavo_USB-C':'Cavo USB-C, spina max 13.6 x 8 mm','Stoffa_cupola':'Rete elastica 4 direzioni 0.6 mm, cerchio 235.2 mm','Stoffa_microfono':'Rete elastica 4 direzioni 0.6 mm, cerchio 42.8 mm'}
NN={'ESP32-S31_CoreBoard':'coreboard','IM72D128V01_su_strisciolina_Infineon':'microfono_im72'}
fn=lambda n:NN.get(n) or snake(n).replace('.','_')
OR='  frame origine = place(origin: [0, 0, 0], z: [0, 0, 1], x: [1, 0, 0])'
def write(n,s): open(f'{OUT}/{n}.txt','w').write(s)
def main(only=None):
    for n,(t,c,z,dn) in ST.items():
        if only and n not in only: continue
        P=Part()
        if n=='base': continue
        if 0: P.o+=['  // why: il raccordo a sfera della nicchia USB viene dal solido esatto costruito dalle specifiche','  base = import("base.step")']
        else: build(n,P)
        if n in('camera_sx',): bed='frame print_bed = place(origin: [38.890873 mm, 38.890873 mm, 0], z: [0.707106781, 0.707106781, 0], x: [0.707106781, -0.707106781, 0])'
        elif n=='coperchio_sx': bed='frame print_bed = place(origin: [-2.404163 mm, -2.404163 mm, 0], z: [-0.707106781, -0.707106781, 0], x: [0.707106781, -0.707106781, 0])'
        else: bed=f'frame print_bed = place(origin: [0, 0, {mm(z)}], z: [0, 0, {1 if dn else -1}], x: [1, 0, 0])'
        write(n+'.part',f'partdown 3\npart "{t}" {{\n  material "PETG"\n  color "{c}"\n  {PR}\n  or made by print(process: "SLS"), material "PA12"\n\n'+'\n'.join(P.o)+f'\n\n  // Faccia sul piatto, dalla tabella 6.2\n  {bed}\n{OR}\n}}\n')
    for n,(t,m,c,sub) in CO.items():
        if only and n not in only: continue
        if n=='base': continue
        P=build(n); o=P.o
        for s,h in sub.items(): o.append(f'  color {P.col[n+"/"+s][0]} "{h}"')
        ex=''
        if n.startswith('Vite') : ex='  frame sotto_testa = place(origin: [0, 0, 0], z: [0, 0, 1], x: [1, 0, 0])\n'
        if n.startswith('Ins'): ex='  // La faccia sta a 5.4 dal sotto-testa della vite\n  frame sotto_testa = place(origin: [0, 0, -5.4 mm], z: [0, 0, 1], x: [1, 0, 0])\n'
        if n=='Dado_M3': ex='  // La faccia sta a 8.4 dal sotto-testa della vite\n  frame sotto_testa = place(origin: [0, 0, -8.4 mm], z: [0, 0, 1], x: [1, 0, 0])\n'
        r='  // rough: densità media stimata, il peso vero non è nelle specifiche\n' if '(density' in m else ''
        mk='bought'
        write(fn(n)+'.part',f'partdown 3\npart "{t}" {{\n{r}  {m}\n  color "{c}"\n  {mk}\n  designation "{DES[n]}"\n\n'+'\n'.join(o)+f'\n\n{ex}{OR}\n}}\n')
    for n,(v,t,m,c) in {'Cassa_DMA45-8':('membrana_cassa','Membrana cassa','material "Cartone" (density: 700 kg/m3)','#d9dbde'),'Interruttore_MTS-203':('dado_interruttore','Dado interruttore','material "360 brass"','#c4c7cb')}.items():
        P=Part(); P.solo=1; build(n,P)
        write(v+'.part',f'partdown 3\npart "{t}" {{\n  {m}\n  color "{c}"\n  bought\n  designation ""\n\n'+'\n'.join(P.o)+f'\n\n{OR}\n}}\n')
if __name__=='__main__': main(sys.argv[1:] or None)
