import sys; sys.argv=sys.argv[:1]
import scrivi; from scrivi import *
from tr import *
S=tr.blocks
def st(k,n=0):
    L=S['base']; I=[i for i,l in enumerate(L) if '# '+k in l][n]; cs=[];j=I+1
    while j<len(L) and L[j].strip().startswith('|'): cs.append(contour(L[j])); j+=1
    return cs
Z=(0,0,0);X=(1,0,0);Y=(0,1,0);YZ=((-63.4,0,0),(0,1,0),(0,0,1)); pth=lambda c:shape(c)[0]
pg=lambda pts:('p',[(False,x,y) for x,y in pts])
def rad(P,op,nm,az,u0,u1,pts,rem):
    for a in az:
        r=rot(a); q=lambda p:(*r(p[:2]),p[2]); P.estr(op,P.name(nm),[pg(pts)],q((0,0,0)),q((0,1,0)),(0,0,1),u0,u1,None,rem)
def fianchi(P,az,spans,z0,z1,r0,r1,deg=.5):
    import math; d=math.tan(math.radians(deg))*(z1-z0); g=[]
    for a,b in spans:
        for u,s_ in((a,1),(b,-1)): u+=s_*.004; g.append(pg([(u-s_*.2,z0-.3),(u-s_*d/(z1-z0)*.3,z0-.3),(u+s_*(d+d/(z1-z0)*.3),z1+.3),(u-s_*.2,z1+.3)]))
    for a in az:
        R=rot(a); q=lambda p:(*R(p[:2]),p[2]); P.estr('-',P.name('sformo_fianchi'),g,q((0,r1,0)),q((1,0,0)),(0,0,1),0,r1-r0,None,'Sformo: fianchi stretti verso l\'alto')
def sost(cs,D): # cambia punti di un contorno
    n=0; o=[]
    for t in cs[1]:
        for (a,b),v in D.items():
            if abs(t[1]-a)<1e-3 and abs(t[2]-b)<1e-3: t=(t[0],*v); n+=1
        o.append(t)
    assert n==len(D),(n,cs); return [('p',o)]
def base(nome,prod):
    P=Part(); o=P.o
    o.append('  // why: rinforzi prima, poi rifilati sulla sagoma, poi il guscio: è l\'ordine delle specifiche')
    P.estr('+',P.name('Rinforzo nicchia'),st('Nicchia'),Z,X,Y,0,30.4,'0.5+ deg' if prod else None,'Pareti piene attorno alla nicchia USB')
    pl=P.plane('sottopavimento',*YZ); P.sketch('sottopavimento',pl,st('Pavimento')); o.append('  sottopavimento = cut(sottopavimento_plan, outside: true)')
    if not prod:
        P.estr('+','orecchi',[xf(c,rot(a)) for a in (18,150,288) for c in st('Orecchio')],Z,X,Y,23.8,29.2,None,'Tre orecchi per le viti verso l\'anello basso')
        rad(P,'+','dente',[0,52,104,256,308],-5.2,3.2,[(86,2.7),(64.2,2.7),(64.2,3.95),(83,22.75),(86,22.75)],'Dente della baionetta: rampa a 45°, si stampa senza supporti')
        rad(P,'+','fermo',[0,52,104,256,308],-5.2,-3.4,[(86,2.7),(64.2,2.7),(64.2,9),(78,22.8),(86,22.8)],'Fermo della rotazione')
    else:
        for a,b in((-3.4,-2),(1.8,3.2)): rad(P,'+','dente',K.AZLP,a,b,[(86,1),(71.13,1),(71.1,2.7),(64.2,2.7),(64.25,3.95),(70.2,9.95),(76,12),(86,12)],'Dente della baionetta: due costole')
        fianchi(P,K.AZLP,[(-3.4,-2),(1.8,3.2)],2.7,12,64.1,86.1)
        rad(P,'+','fermo',K.AZLP,-4.8,-3.4,[(86,1),(71.13,1),(71.1,2.7),(64.2,2.7),(64.3,8.5),(68,12),(86,12)],'Fermo della rotazione')
        fianchi(P,K.AZLP,[(-4.8,-3.4)],2.7,12,64.1,86.1)
        rad(P,'+','costola_scatto',K.AZA,-.7,.7,[(72.4,1.2),(86,1.2),(86,11),(72.4,11)],'Costola dietro il braccio a scatto')
        fianchi(P,K.AZA,[(-.7,.7)],1.2,11,72.3,86.1)
    rad(P,'+','dente_blocco',[72],-.8,.8,[(86,2.7),(62,2.7),(62,3.9),(81.5,23.4),(86,23.4)] if not prod else [(86,1),(71.13,1),(71.1,2.7),(62,2.7),(62.05,3.9),(70,11.9),(86,11.9)],'Dente dove scatta la lingua del fondo')
    if prod: fianchi(P,[72],[(-.8,.8)],2.7,11.9,61.9,86.1)
    PI,VA,SG=st('Pieno')[0],st('Vano')[0],st('Sagoma')[0]
    if prod: PI,SG=[sost(c,{(84,26):(83.97,26)})[0] for c in(PI,SG)]; VA=sost(VA,{(70.95,-1):(71.02,-1),(70.95,1.13):(70.98,1.13),(81.6,30.2):(81.65,30.2)})[0]
    if prod: # riempie sotto il pavimento a 45 gradi della nicchia, dove l'orlo lo nasconderebbe allo stampo
        import math as M_; A=[M_.radians(180-14.5+k*2.9) for k in range(11)]; P.estr('+','riempimento_orlo',[pg([(71.1*M_.sin(a),71.1*M_.cos(a)) for a in A]+[(74*M_.sin(a),74*M_.cos(a)) for a in A[::-1]])],Z,X,Y,.9,3.2,None,'Pieno sotto il pavimento della nicchia: niente sottosquadro')
    P.giro('&','sagoma',SG,(0,0,0),'Rifila tutto sulla sagoma esterna')
    o+=['  // Guscio: pieno meno vano, aperto sopra e sotto','  sketch guscio_plan on xz {',f'    pieno = {pth(PI)}',f'    vano = {pth(VA)}','    sezione = pieno - vano','  }','  guscio = revolve(guscio_plan, axis: y)']
    o+=['  // Nicchia svasata della spina USB-C',f'  nicchia = cut(import: "nicchia_usb{"_p" if prod else ""}.part")','  // Orlo tondo della bocca della nicchia','  orlo_nicchia = fillet(edges(nicchia, guscio.sides, convex), 1.2 mm)']
    if prod: rad(P,'+','braccio_scatto',K.AZA,-4,4,[(70.85,1.25),(72.75,1.25),(72.46,34),(71,34),(69.3,32.7),(69.3,32.2),(70.58,31.5)],'Braccio a scatto verso l\'anello basso')
    if prod: fianchi(P,K.AZA,[(-4,4)],11.1,34,69.2,72.9)
    def fe(k,n,a,b,r,sf=None):
        l=[l for l in S['base'] if l.split('# ')[-1].split(':')[0].strip()==k][0]; kv=dict(re.findall(r'(\w+)=(\S+)',l)); I=S['base'].index(l); cs=[];j=I+1
        while S['base'][j].startswith('|'): cs.append(contour(S['base'][j])); j+=1
        P.estr('-',n,cs,*[tuple(map(float,kv[q].split(','))) for q in 'OXY'],a,b,sf,r)
    fe('Feritoia','feritoia_usb',0,12,'Feritoia della spina USB-C','1- deg' if prod else None)
    if not prod: fe('Feritoie','feritoie',0,20,'Nove feritoie d\'aria')
    else:
        cs=[]
        for x,h in ((28.5,19),(33,18.4),(37.5,17.8),(42,17),(46.5,16)):
            for s in (x,-4.8-x): cs.append(('p',[(False,s-1.05,9.9),(False,s+1.05,9.9),(False,s+1.05,h+.1),(False,s-1.05,h+.1)]))
        # n verso -Y: escono con lo stesso carrello della nicchia
        P.estr('-','feritoie',cs,(0,-55.5,0),(1,0,0),(0,0,1),0,29.5,'0.5- deg','Feritoie d\'aria parallele alla nicchia: le fa lo stesso carrello')
    if not prod:
        P.estr('-','fori_vite',[('c',2.35/2,K.V10)],Z,X,Y,23.3,29.7,None,'Fori passanti M2')
    # la scheda gira di 6.3 gradi entrando
    a=math.radians(6.3); x,y=-30.3,-61.1; c=(x*math.cos(a)+y*math.sin(a),-x*math.sin(a)+y*math.cos(a))
    P.estr('-','tacca_scheda',[('c',3.95,[c])],Z,X,Y,-1,2.6,None,'Tacca nell\'orlo sotto: ci passa l\'angolo della scheda mentre il fondo sale')
    w(nome+'.part',testa('Base',PETG,'#3f454d',modi(PCABS,4,100),o,bedz(0,-1)))
if __name__=='__main__':
    # vuoto della nicchia per la produzione: come l'altro, col soffitto che sale di 1 grado verso il carrello
    s=open('/home/claude/cad-tools4/nicchia_usb.src.txt').read()
    a='[-68.2 mm, 7.7 mm]'; assert s.count('[-68.2 mm, 40 mm]')==1
    s=s.replace('nicchia = extrude(nicchia_plan, 26.4 mm)','nicchia = extrude(nicchia_plan, 28 mm)').replace('[-109.2 mm, 40 mm], [-68.2 mm, 40 mm]',f'[-109.2 mm, {26.4+41*math.tan(math.radians(1)):.4f} mm], [-68.2 mm, 26.4 mm]').replace('[-70.7 mm, 7.7 mm]','[-70.7 mm, 7.66 mm]')
    open(f'{tr.OUT}/nicchia_usb_p.part.txt','w').write(s)
    base('base_p',1)
