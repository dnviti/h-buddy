import sys; sys.argv=sys.argv[:1]
import write; from write import *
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
        r=rot(a); q=lambda p:(*r(p[:2]),p[2]); P.extr(op,P.name(nm),[pg(pts)],q((0,0,0)),q((0,1,0)),(0,0,1),u0,u1,None,rem)
def flanks(P,az,spans,z0,z1,r0,r1,deg=.5):
    import math; d=math.tan(math.radians(deg))*(z1-z0); g=[]
    for a,b in spans:
        for u,s_ in((a,1),(b,-1)): u+=s_*.004; g.append(pg([(u-s_*.2,z0-.3),(u-s_*d/(z1-z0)*.3,z0-.3),(u+s_*(d+d/(z1-z0)*.3),z1+.3),(u-s_*.2,z1+.3)]))
    for a in az:
        R=rot(a); q=lambda p:(*R(p[:2]),p[2]); P.extr('-',P.name('draft_flanks'),g,q((0,r1,0)),q((1,0,0)),(0,0,1),0,r1-r0,None,'Draft: flanks narrow upwards')
def replace(cs,D): # changes points of an outline
    n=0; o=[]
    for t in cs[1]:
        for (a,b),v in D.items():
            if abs(t[1]-a)<1e-3 and abs(t[2]-b)<1e-3: t=(t[0],*v); n+=1
        o.append(t)
    assert n==len(D),(n,cs); return [('p',o)]
def base(name,prod):
    P=Part(); o=P.o
    o.append('  // why: reinforcements first, then trimmed to the silhouette, then the shell: it is the order of the specification')
    P.extr('+',P.name('Recess reinforcement'),st('Recess'),Z,X,Y,0,30.4,'0.5+ deg' if prod else None,'Solid walls around the USB recess')
    pl=P.plane('subfloor',*YZ); P.sketch('subfloor',pl,st('Floor')); o.append('  subfloor = cut(subfloor_plan, outside: true)')
    if not prod:
        P.extr('+','ears',[xf(c,rot(a)) for a in (18,150,288) for c in st('Ear')],Z,X,Y,23.8,29.2,None,'Three ears for the screws towards the lower ring')
        rad(P,'+','dente',[0,52,104,256,308],-5.2,3.2,[(86,2.7),(64.2,2.7),(64.2,3.95),(83,22.75),(86,22.75)],'Bayonet tooth: 45° ramp, prints without supports')
        rad(P,'+','stop',[0,52,104,256,308],-5.2,-3.4,[(86,2.7),(64.2,2.7),(64.2,9),(78,22.8),(86,22.8)],'Rotation stop')
    else:
        for a,b in((-3.4,-2),(1.8,3.2)): rad(P,'+','dente',K.AZLP,a,b,[(86,1),(71.13,1),(71.1,2.7),(64.2,2.7),(64.25,3.95),(70.2,9.95),(76,12),(86,12)],'Bayonet tooth: two ribs')
        flanks(P,K.AZLP,[(-3.4,-2),(1.8,3.2)],2.7,12,64.1,86.1)
        rad(P,'+','stop',K.AZLP,-4.8,-3.4,[(86,1),(71.13,1),(71.1,2.7),(64.2,2.7),(64.3,8.5),(68,12),(86,12)],'Rotation stop')
        flanks(P,K.AZLP,[(-4.8,-3.4)],2.7,12,64.1,86.1)
        rad(P,'+','rib_snap',K.AZA,-.7,.7,[(72.4,1.2),(86,1.2),(86,11),(72.4,11)],'Rib behind the snap arm')
        flanks(P,K.AZA,[(-.7,.7)],1.2,11,72.3,86.1)
    rad(P,'+','dente_lock',[72],-.8,.8,[(86,2.7),(62,2.7),(62,3.9),(81.5,23.4),(86,23.4)] if not prod else [(86,1),(71.13,1),(71.1,2.7),(62,2.7),(62.05,3.9),(70,11.9),(86,11.9)],'Tooth where the bottom tongue snaps')
    if prod: flanks(P,[72],[(-.8,.8)],2.7,11.9,61.9,86.1)
    PI,VA,SG=st('Solid')[0],st('Cavity')[0],st('Silhouette')[0]
    if prod: PI,SG=[replace(c,{(84,26):(83.97,26)})[0] for c in(PI,SG)]; VA=replace(VA,{(70.95,-1):(71.02,-1),(70.95,1.13):(70.98,1.13),(81.6,30.2):(81.65,30.2)})[0]
    if prod: # fills under the 45 degree floor of the recess, where the rim would hide it from the mould
        import math as M_; A=[M_.radians(180-14.5+k*2.9) for k in range(11)]; P.extr('+','fill_rim',[pg([(71.1*M_.sin(a),71.1*M_.cos(a)) for a in A]+[(74*M_.sin(a),74*M_.cos(a)) for a in A[::-1]])],Z,X,Y,.9,3.2,None,'Solid under the floor of the recess: no undercut')
    P.turn('&','silhouette',SG,(0,0,0),'Trim everything to the outer silhouette')
    o+=['  // Shell: solid minus cavity, open above and below','  sketch shell_plan on xz {',f'    solid = {pth(PI)}',f'    cavity = {pth(VA)}','    section = solid - cavity','  }','  shell = revolve(shell_plan, axis: y)']
    o+=['  // Flared recess of the USB-C plug',f'  recess = cut(import: "recess_usb{"_p" if prod else ""}.part")','  // Round rim of the mouth of the recess','  rim_recess = fillet(edges(recess, shell.sides, convex), 1.2 mm)']
    if prod: rad(P,'+','arm_snap',K.AZA,-4,4,[(70.85,1.25),(72.75,1.25),(72.46,34),(71,34),(69.3,32.7),(69.3,32.2),(70.58,31.5)],'Snap arm towards the lower ring')
    if prod: flanks(P,K.AZA,[(-4,4)],11.1,34,69.2,72.9)
    def fe(k,n,a,b,r,sf=None):
        l=[l for l in S['base'] if l.split('# ')[-1].split(':')[0].strip()==k][0]; kv=dict(re.findall(r'(\w+)=(\S+)',l)); I=S['base'].index(l); cs=[];j=I+1
        while S['base'][j].startswith('|'): cs.append(contour(S['base'][j])); j+=1
        P.extr('-',n,cs,*[tuple(map(float,kv[q].split(','))) for q in 'OXY'],a,b,sf,r)
    fe('Slot','slot_usb',0,12,'Slot of the USB-C plug','1- deg' if prod else None)
    if not prod: fe('Slots','slots',0,20,'Nine air slots')
    else:
        cs=[]
        for x,h in ((28.5,19),(33,18.4),(37.5,17.8),(42,17),(46.5,16)):
            for s in (x,-4.8-x): cs.append(('p',[(False,s-1.05,9.9),(False,s+1.05,9.9),(False,s+1.05,h+.1),(False,s-1.05,h+.1)]))
        # n towards -Y: they come out with the same slide as the recess
        P.extr('-','slots',cs,(0,-55.5,0),(1,0,0),(0,0,1),0,29.5,'0.5- deg','Air slots parallel to the recess: the same slide makes them')
    if not prod:
        P.extr('-','holes_screw',[('c',2.35/2,K.V10)],Z,X,Y,23.3,29.7,None,'M2 through holes')
    # the board turns by 6.3 degrees while going in
    a=math.radians(6.3); x,y=-30.3,-61.1; c=(x*math.cos(a)+y*math.sin(a),-x*math.sin(a)+y*math.cos(a))
    P.extr('-','notch_board',[('c',3.95,[c])],Z,X,Y,-1,2.6,None,'Notch in the lower rim: the corner of the board passes there while the bottom goes up')
    w(name+'.part',head('Base',PETG,'#3f454d',modes(PCABS,4,100),o,bedz(0,-1)))
if __name__=='__main__':
    # cavity of the recess for production: like the other one, with the ceiling rising by 1 degree towards the slide
    s=open('/home/claude/cad-tools4/recess_usb.src.txt').read()
    a='[-68.2 mm, 7.7 mm]'; assert s.count('[-68.2 mm, 40 mm]')==1
    s=s.replace('recess = extrude(recess_plan, 26.4 mm)','recess = extrude(recess_plan, 28 mm)').replace('[-109.2 mm, 40 mm], [-68.2 mm, 40 mm]',f'[-109.2 mm, {26.4+41*math.tan(math.radians(1)):.4f} mm], [-68.2 mm, 26.4 mm]').replace('[-70.7 mm, 7.7 mm]','[-70.7 mm, 7.66 mm]')
    open(f'{tr.OUT}/recess_usb_p.part.txt','w').write(s)
    base('base_p',1)
