import re,math,sys,os,json
import numpy as np
SPEC='/home/claude/h2/specifiche-v3.md'; OUT='/home/claude/cad-cb29/project'
txt=open(SPEC,encoding='utf8').read()
blocks={}
for b in re.findall(r'```text\n(PART .*?)```',txt,re.S):
    L=b.strip().split('\n'); blocks[L[0][6:].strip()]=L[1:]
def f(v):
    s=f'{v:.6f}'.rstrip('0').rstrip('.'); return '0' if s in('-0','0') else s
def mm(v): s=f(v); return '0' if s=='0' else s+' mm'
def pt(p): return '['+', '.join(mm(c) for c in p)+']'
def dr(p): return '['+', '.join((f'{c:.9f}'.rstrip('0').rstrip('.') if abs(c)>1e-12 else '0') for c in p)+']'
def snake(s): return re.sub(r'(?<=[a-z0-9])(?=[A-Z])','_',s).lower().replace(' ','_').replace('-','_')
def contour(s):
    s=s.strip()[1:].strip()
    m=re.match(r'circles r=([\d.]+):\s*(.*)',s)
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
        # outlines inside others = holes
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
        for k,(cl,pre) in enumerate([(outer,'outline'),(holes,'hole')]):
            for i,c in enumerate(cl):
                v=pre if len(cl)==1 else f'{pre}_{i+1}'; ns.append((k,v)); L.append(f'    {v} = {shape(c)[0]}')
        if len(ns)>1:
            e=' + '.join(v for k,v in ns if k==0); h=[v for k,v in ns if k==1]
            L.append(f'    section = {"("+e+")" if h and "+" in e else e}'+''.join(' - '+v for v in h))
        s.o+=L+['  }']
    def plane(s,nm,O,X,Y):
        N=np.cross(X,Y)
        if abs(N[2]-1)<1e-9 and abs(X[0]-1)<1e-9: return f'xy({mm(O[2])})' if abs(O[2])>1e-9 else 'xy'
        s.o.append(f'  frame {nm}_plane = place(origin: {pt(O)}, z: {dr(N)}, x: {dr(X)})'); return nm+'_plane'
    def turn(s,op,nm,c,O,rem):
        s.o.append(f'  // {rem}')
        pl='xz' if O[0]==O[1]==O[2]==0 else s.plane(nm,O,(1,0,0),(0,0,1))
        s.sketch(nm,pl,[c])
        s.o.append(f'  {nm} = '+{'+':f'revolve({nm}_plan, axis: y)','-':f'cut({nm}_plan, axis: y)','&':f'cut({nm}_plan, axis: y, outside: true)'}[op])
    def extr(s,op,nm,cs,O,X,Y,a,b,st,rem):
        O,X,Y=map(np.array,(O,X,Y)); O=O.astype(float); N=np.cross(X,Y)
        s.o.append(f'  // {rem}')
        if st is not None and re.search(r'[+-] deg$',str(st)):  # draft=1+ : narrows towards +N ; 1- : towards -N. The outline applies to the wide end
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
        """vertical prism between two planes z=z0+gx*x+gy*y"""
        s.o.append(f'  // {rem}')
        for t,(z0,gx,gy) in (('below',A),('above',B)):
            N=np.array([-gx,-gy,1.]); N/=np.linalg.norm(N); X=np.array([1.,0,gx]); X/=np.linalg.norm(X); Y=np.cross(N,X)
            s.o.append(f'  frame {nm}_{t}_plane = place(origin: {pt((0,0,z0))}, z: {dr(N)}, x: {dr(X)})')
            q=[np.array([x,y,gx*x+gy*y]) for x,y in poly(c)]
            s.o.append(f'  sketch {nm}_{t} on {nm}_{t}_plane {{ outline = polygon([{", ".join(pt((p@X,p@Y)) for p in q)}]) }}')
        s.o.append(f'  {nm} = '+(f'loft([{nm}_below, {nm}_above])' if op=='+' else f'cut(loft: [{nm}_below, {nm}_above])'))
SEP={'Speaker_DMA45-8':'cone','Switch_MTS-203':'nut'}
WHY={'+':'Adds: ','-':'Removes: ','&':'Keeps only: '}
def build(name,P=None,skip=lambda l:False):
    P=P or Part(); L=blocks[name]; i=0; az=None; steps=[]
    while i<len(L):
        l=L[i].strip()
        if l.startswith('REPEAT'): az=[float(x) for x in l.split('=')[1].split()]; i+=1; continue
        if l=='END': az=None; i+=1; continue
        cs=[]; j=i+1
        while j<len(L) and L[j].strip().startswith('|'): cs.append(L[j]); j+=1
        steps.append((l,cs,az)); i=j
    if name=='dome': steps=dome(P,steps)
    only=getattr(P,'only',None)
    for l,cs,az in steps:
        if name in SEP and (l.split()[1].endswith('/'+SEP[name]))!=bool(only): continue
        l,_,lab=l.partition('#'); lab=lab.strip(); w=l.split()
        v=w[0]; tgt=w[1]; form=w[2]
        if v=='FROM_PART':
            P.o+=['  // Starts from the whole part, so it follows it if it changes',f'  whole = import("{w[2]}.part")']; continue
        op={'CREATE':'+','JOIN':'+','REMOVE':'-','INTERSECT':'&','CUT':'-'}[v]
        base=lab or (tgt.split('/')[1] if '/' in tgt else 'body')
        nm=P.name(base) if form!='HOLE_BRIDGE' else base; rem=('Cut: ' if v=='CUT' else WHY[op])+(lab or base).replace('_',' ')
        kv=dict(re.findall(r'(\w+)=(\S+)',l))
        if name=='Fabric_dome':
            q=contour(cs[0])[1]
            i=[k for k,v in enumerate(q) if v[1:]==(53.6,80.1)][0]
            q=q[:i]+[(False,52.,78.55),q[i],(False,55.2,78.55)]+q[i+1:]
            P.o.append('  // why: the two straight 0.05 dashes at the ends of the groove avoid a false defect of the solid; they move the curve by less than 0.001')
            P.turn('+','cloth',('p',q),(0,0,0),'Taut cloth: 0.6 where it is free, 0.4 where it is clamped'); continue
        if form=='REVOLVE':
            O=tuple(map(float,kv['O'].split(',')))
            for k,a in enumerate(az or [0]):
                o=rot(a)(O[:2]); n2=nm if k==0 else P.name(base)
                P.turn(op,n2,contour(cs[0]),(o[0],o[1],O[2]),rem)
        elif form=='EXTR':
            st='45 deg' if 'narrows' in kv else (kv['draft']+' deg' if 'draft' in kv else None)
            if 'z' in kv:
                a,b=map(float,kv['z'].split('..')); C=[contour(c) for c in cs]
                C=[xf(c,rot(t)) for t in (az or [0]) for c in C]
                if 'draft' in kv and len(cs)==1:
                    for k,c in enumerate(C): P.extr(op,nm if k==0 else P.name(base),[c],(0,0,0),(1,0,0),(0,1,0),a,b,st,rem)
                    continue
                if op=='&' and name.startswith('test'):
                    P.extr(op,nm,C,(0,0,0),(1,0,0),(0,1,0),a,b,None,rem)
                    if name=='test_dome': P.o+=['  // Cut at the top at z=60','  cut_alto = cut(above: xy(60 mm))']
                else: P.extr(op,nm,C,(0,0,0),(1,0,0),(0,1,0),a,b,st,rem)
            else:
                O,X,Y=[tuple(map(float,kv[k].split(','))) for k in 'OXY']; a,b=map(float,kv['n'].split('..'))
                if name=='Switch_MTS-203' and base in('neck_threaded','leva'): a-=.01
                for k,t in enumerate(az or [0]):
                    r=rot(t); q=lambda p:(*r(p[:2]),p[2])
                    n2=nm if k==0 else P.name(base)
                    P.extr(op,n2,[contour(c) for c in cs],q(O),q(X),q(Y),a,b,st,rem)
        elif form=='IMPORTA':
            P.o+=[f'  // {rem}',f'  {nm} = cut(import: "{w[3]}.part")']
        elif v=='CUT':  # CUT part above|below A=z0,gx,gy
            z0,gx,gy=map(float,kv['A'].split(',')); N=np.array([-gx,-gy,1.]); N/=np.linalg.norm(N); X=np.array([1.,0,gx]); X/=np.linalg.norm(X)
            P.o+=[f'  // {rem}',f'  frame {nm}_plane = place(origin: {pt((0,0,z0))}, z: {dr(N)}, x: {dr(X)})',f'  {nm} = cut({"above" if form=="above" else "below"}: {nm}_plane)']
        elif form=='LOFT':
            P.loft(op,nm,contour(cs[0]),tuple(map(float,kv['A'].split(','))),tuple(map(float,kv['B'].split(','))),rem)
        elif form=='CYL':
            d=float(kv['d']); a,b=map(float,kv['z'].split('..')); pts=[tuple(map(float,p.split(','))) for p in l.split(' in ')[1].split()]
            pts=[rot(t)(p) for t in (az or [0]) for p in pts]
            g=[]
            for p in pts:
                for h in g:
                    if all(math.dist(p,q)>=d for q in h): h.append(p); break
                else: g.append([p])
            P.extr(op,nm,[('c',d/2,h) for h in g],(0,0,0),(1,0,0),(0,1,0),a,b,kv['draft']+' deg' if 'draft' in kv else None,rem)
        elif form=='HOLE_BRIDGE':
            d=float(kv['d']); D,H=map(float,kv['counterbore'].split('x')); s=float(kv['layer']); z=float(kv['z'])
            pts=[tuple(map(float,p.split(','))) for p in l.split(' in ')[1].split()]; at='['+', '.join(map(pt,pts))+']'
            def lay(n,sh,z0,h,r):
                n=P.name(n); P.o.extend([f'  // {r}',f'  sketch {n}_plan on xy({mm(z0+h)}) {{']+['    '+x for x in sh]+['  }',f'  {n} = cut({n}_plan, depth: {mm(h)})'])
            t=d+.02
            lay('counterbore',[f'outline = repeat(circle(d: {mm(D)}), at: {at})'],z,H,'Screw head seat, from below')
            lay('bridge_1',[f'strip = rect({mm(D+1)}, {mm(t)})',f'round = circle(d: {mm(D)})',f'outline = repeat(strip & round, at: {at})'],z+H,s,'First bridge layer: prints without supports')
            lay('bridge_2',[f'outline = repeat(rect({mm(t)}, {mm(t)}), at: {at})'],z+H+s,s,'Second bridge layer')
            top={'lower_ring':40,'bridge_control':85,'bottom':10}.get(name,100)
            lay('hole_screw',[f'outline = repeat(circle(d: {mm(d)}), at: {at})'],z+H+2*s,top-(z+H+2*s),'M2 screw through hole')
        P.col[tgt]=P.col.get(tgt,[])+[nm]
    return P
def dome(P,steps):
    # the columns must be made before the shell: (profile ∩ round) on its own, then the shell is joined
    out=[];i=0
    pr=[s for s in steps if '# Column' in s[0]][0]; to=[s for s in steps if '# Round' in s[0]][0]; az=pr[2]
    C=[xf(contour(to[1][0]),rot(a)) for a in az]
    P.o.append('  // why: the columns come before the shell, because the oblique cut must touch only them')
    P.extr('+',P.name('Column'),C,(0,0,0),(1,0,0),(0,1,0),36.9,53.4,None,'Eight columns with insert, for the screws from below')
    prof=contour(pr[1][0])
    for a in az:
        r=rot(a); X=(*r((0,1)),0.); n=P.name('Column cut')
        P.o.append('  // Flank at 45° and relief for lip and fabric')
        pl=P.plane(n,np.array(X)*0+np.cross(X,(0,0,1))*3.5,X,(0,0,1))
        P.o+=[f'  sketch {n}_plan on {pl} {{','    around = rect(20 mm, 24 mm, center: [77 mm, 45 mm])',f'    profilo = {shape(prof)[0]}','    section = around - profilo','  }',f'  {n} = cut({n}_plan, depth: 7 mm)']
    return [s for s in steps if '# Column' not in s[0] and '# Round' not in s[0] and 'BODY' not in s[0]]

PR='made by print(walls: 4, infill: 20)'
ST=dict(dome=('Dome','#7a8088',88.9,1),lower_ring=('Lower ring','#363a40',29.2,0),upper_ring=('Upper ring','#363a40',73.1,0),disc=('Disc','#f1f0ec',88.5,1),
 light_ring=('Light ring','#d6eafa',88.5,1),button=('Button','#f1f0ec',88.3,1),mic_cap=('Mic cap','#7a8088',88,1),
 bracket_mic=('Microphone bracket','#e08a45',76.5,0),bridge_control=('Control bridge','#e08a45',74.8,0),chamber_left=('Left chamber','#cdd0d4',None,0),lid_left=('Left lid','#e08a45',None,0),
 base=('Base','#3f454d',29.2,1),bottom=('Bottom','#3f454d',0,0),spacer=('Spacer','#cdd0d4',0,0),
 test_dome=('Dome test','#7a8088',60,1),test_ring=('Ring test','#e08a45',29.2,0),test_disc=('Disc test','#f1f0ec',88.5,1))
FO='material "Foam" (density: 60 kg/m3)'
CO={'Perfboard':('Small main board','material "FR4" (density: 1850 kg/m3)','#2f8a5b',{'solders_e_wires_envelope':'#c9bfa5','H1_con_cable_plugged':'#8c9096','U2_amplifier_left':'#3b6fb5','U3_amplifier_right':'#3b6fb5','C1_lying':'#2a4f8f','C2_lying':'#2a4f8f','resistors_rear':'#d9c08a','resistors_front':'#d9c08a','R5':'#d9c08a','D1':'#c96a74','wires_microphones':'#c9bfa5','wires_switch':'#c9bfa5','wires_control':'#c9bfa5'}),
'ESP32-S31_CoreBoard':('CoreBoard ESP32-S31','material "FR4" (density: 1850 kg/m3)','#2b2f36',{'RJ45':'#c4c7cb','USB_A':'#c4c7cb','USB_C_UART':'#c4c7cb','USB_C_DBG':'#c4c7cb','J2_con_cable_plugged':'#8c9096','J2_base':'#33373d','module_ESP32':'#c4c7cb','transformer_rete':'#33373d','J5_jumper':'#c9a24a','J9_socket_speaker':'#efece2','buttons':'#efece2','antenna':'#c9a24a'}),
'Cable_USB-C':('Cable USB-C','material "TPU"','#9a9fa5',{}),
'Speaker_DMA45-8':('Speaker Dayton DMA45-8','material "Speaker" (density: 3000 kg/m3)','#5b626b',{'basket':'#4a5058','magnet':'#c4c7cb'}),
'Gasket_speaker':('Speaker gasket',FO,'#4a4d52',{}),'Gasket_microphone':('Mic gasket',FO,'#e6e6e2',{}),
'Foam_rear_microphone':('Foam behind microphone',FO,'#e6e6e2',{}),
'IM72D128V01_su_small_strip_Infineon':('Microphone IM72D128V01','material "Polyimide" (density: 1420 kg/m3)','#d08a3a',{'chip':'#c4c7cb','wires_envelope':'#c96a74'}),
'SmallBoard_control':('Small control board','material "FR4" (density: 1850 kg/m3)','#3a9a70',{'solders_e_wires_envelope':'#c9bfa5','button':'#c4c7cb','stem_del_button':'#efece2','LED_WS2812B':'#ffffff'}),
'Switch_MTS-203':('Switch MTS-203','material "Switch" (density: 3000 kg/m3)','#c23b3b',{'neck_threaded':'#c4c7cb','leva':'#dfe1e4'}),
'Gasket_lid_left':('Left lid gasket',FO,'#4a4d52',{}),'Foam_rest':('Support foam',FO,'#4a4d52',{}),
'Foot_adhesive':('Adhesive foot','material "TPU"','#2c2e31',{}),
'Fabric_dome':('Dome fabric','material "Stretch mesh" (density: 400 kg/m3)','#8b9198',{}),'Fabric_microphone':('Mic fabric','material "Stretch mesh" (density: 400 kg/m3)','#8b9198',{}),
'Screw_M2x10':('Screw M2x10','material "304 stainless"','#c9ccd0',{}),'Screw_M3x12':('Screw M3x12','material "304 stainless"','#c9ccd0',{}),'Insert_M2x4x3.5':('Insert M2x4x3.5','material "360 brass"','#d8b75a',{}),'Nut_M3':('Nut M3','material "304 stainless"','#c9ccd0',{})}
DES={'Screw_M2x10':'M2x10, cylindrical head 3.8 x 2, hex socket 1.5','Screw_M3x12':'M3x12, cylindrical head 5.5 x 3, hex socket','Insert_M2x4x3.5':'Brass heat-set insert M2 x 4 x 3.5','Nut_M3':'Nut M3, key 5.5, 2.4 high','Speaker_DMA45-8':'Dayton Audio DMA45-8','ESP32-S31_CoreBoard':'ESP32-S31-Function-CoreBoard-1','IM72D128V01_su_small_strip_Infineon':'IM72D128V01 on Infineon flexible strip 25 x 4.5 mm','Foam_rear_microphone':'2 mm foam, 7.1 x 7.6 mm without hole','Switch_MTS-203':'MTS-203','Foot_adhesive':'Adhesive foot 12.7 x 3.5 mm','Foam_rest':'Foam disc 9 mm, 2 mm thick','Gasket_speaker':'Foam 2 mm, 46 x 46 mm','Gasket_microphone':'Adhesive foam 2 mm, 7.1 x 7.6 mm, hole 2.5','Gasket_lid_left':'2 mm foam, shape of the lid','Perfboard':'Perfboard 60 x 80 mm with 2 amplifiers, H1, resistors, D1, C1 and C2','SmallBoard_control':'30 x 35 mm small board with push button and WS2812B','Cable_USB-C':'USB-C cable, plug max 13.6 x 8 mm','Fabric_dome':'4-way stretch mesh 0.6 mm, circle 235.2 mm','Fabric_microphone':'4-way stretch mesh 0.6 mm, circle 42.8 mm'}
NN={'ESP32-S31_CoreBoard':'coreboard','IM72D128V01_su_small_strip_Infineon':'microphone_im72'}
fn=lambda n:NN.get(n) or snake(n).replace('.','_')
OR='  frame origin = place(origin: [0, 0, 0], z: [0, 0, 1], x: [1, 0, 0])'
def write(n,s): open(f'{OUT}/{n}.txt','w').write(s)
def main(only=None):
    for n,(t,c,z,dn) in ST.items():
        if only and n not in only: continue
        P=Part()
        if n=='base': continue
        if 0: P.o+=['  // why: the ball fillet of the USB recess comes from the exact solid built from the specification','  base = import("base.step")']
        else: build(n,P)
        if n in('chamber_left',): bed='frame print_bed = place(origin: [38.890873 mm, 38.890873 mm, 0], z: [0.707106781, 0.707106781, 0], x: [0.707106781, -0.707106781, 0])'
        elif n=='lid_left': bed='frame print_bed = place(origin: [-2.404163 mm, -2.404163 mm, 0], z: [-0.707106781, -0.707106781, 0], x: [0.707106781, -0.707106781, 0])'
        else: bed=f'frame print_bed = place(origin: [0, 0, {mm(z)}], z: [0, 0, {1 if dn else -1}], x: [1, 0, 0])'
        write(n+'.part',f'partdown 3\npart "{t}" {{\n  material "PETG"\n  color "{c}"\n  {PR}\n  or made by print(process: "SLS"), material "PA12"\n\n'+'\n'.join(P.o)+f'\n\n  // Face on the bed, from table 6.2\n  {bed}\n{OR}\n}}\n')
    for n,(t,m,c,sub) in CO.items():
        if only and n not in only: continue
        if n=='base': continue
        P=build(n); o=P.o
        for s,h in sub.items(): o.append(f'  color {P.col[n+"/"+s][0]} "{h}"')
        ex=''
        if n.startswith('Screw') : ex='  frame below_head = place(origin: [0, 0, 0], z: [0, 0, 1], x: [1, 0, 0])\n'
        if n.startswith('Ins'): ex='  // The face is 5.4 from under the screw head\n  frame under_head = place(origin: [0, 0, -5.4 mm], z: [0, 0, 1], x: [1, 0, 0])\n'
        if n=='Nut_M3': ex='  // The face is 8.4 from under the screw head\n  frame under_head = place(origin: [0, 0, -8.4 mm], z: [0, 0, 1], x: [1, 0, 0])\n'
        r='  // rough: estimated average density, the true weight is not in the specification\n' if '(density' in m else ''
        mk='bought'
        write(fn(n)+'.part',f'partdown 3\npart "{t}" {{\n{r}  {m}\n  color "{c}"\n  {mk}\n  designation "{DES[n]}"\n\n'+'\n'.join(o)+f'\n\n{ex}{OR}\n}}\n')
    for n,(v,t,m,c) in {'Speaker_DMA45-8':('cone_speaker','Speaker cone','material "Cardboard" (density: 700 kg/m3)','#d9dbde'),'Switch_MTS-203':('nut_switch','Switch nut','material "360 brass"','#c4c7cb')}.items():
        P=Part(); P.only=1; build(n,P)
        write(v+'.part',f'partdown 3\npart "{t}" {{\n  {m}\n  color "{c}"\n  bought\n  designation ""\n\n'+'\n'.join(P.o)+f'\n\n{OR}\n}}\n')
if __name__=='__main__': main(sys.argv[1:] or None)
