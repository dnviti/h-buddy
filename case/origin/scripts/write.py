import sys,json,math,os,re
import tr; from tr import *
import blocks as K, duct as CD
tr.blocks.update({k:v for k,v in K.B.items()})
for k in tr.blocks: tr.blocks[k]=[l for l in tr.blocks[k] if 'lattice' not in l]
tr.NN.update({'Speaker_DMA45-8':'speaker_dma45_8'})
OR=tr.OR
INJ='made by injection_mold'
def modes(mat,walls=4,infill=20,sup=False,weld=False,asa=True): # print in PETG first; then ASA and injection
    p=f'print(walls: {walls}, infill: {infill}, supports: {"true" if sup else "false"})'; g=' then glue' if weld else ''
    return f'made by {p}{g}\n'+(f'  or made by {p}{g}, material "ASA"\n' if asa else '')+f'  or made by injection_mold{" then weld" if weld else ""}, {mat}'
PCABS='material "PC-ABS" (density: 1130 kg/m3, modulus: 2300 MPa, yield: 50 MPa)'
def head(t,m,c,mk,o,bed='',pre='',des=None):
    return f'partdown 3\npart "{t}" {{\n{pre}  {m}\n  color "{c}"\n  {mk}\n'+(f'  designation "{des}"\n' if des is not None else '')+'\n'+'\n'.join(o)+'\n\n'+(f'  // Face on the bed\n  {bed}\n' if bed else '')+OR+'\n}\n'
bedz=lambda z,d:f'frame print_bed = place(origin: [0, 0, {mm(z)}], z: [0, 0, {d}], x: [1, 0, 0])'
SC=[]
def w(n,s): write(n,s); SC.append(n+'.txt')
# ---- duct: r = how far it enters the dome (+) or stays back (-)
def duct(name,d,mat,mk,col,tit,prod=False):
    o=['  // Side: 1 = listener\'s left, -1 = right','  param side: count = 1 in -1..1 "Side"']
    s=q=math.sqrt(.5)
    def lofts(S,pre,op):
        for i,(n,pp) in enumerate(S):
            o.append(f'  frame {pre}{i}_plane = place(origin: [side * {mm(n*q)}, {mm(n*q)}, 0], z: [side * 0.70710678, 0.70710678, 0], x: [-0.70710678, side * 0.70710678, 0])')
            pts=pp+[(-u,z) for u,z in reversed(pp)]
            o.append(f'  sketch {pre}{i} on {pre}{i}_plane {{ outline = polygon([{", ".join(pt(p) for p in pts)}]) }}')
        for i in range(len(S)-1): o.append(f'  {pre}_{i+1} = '+(f'loft([{pre}{i}, {pre}{i+1}])' if op=='+' else f'cut(loft: [{pre}{i}, {pre}{i+1}])'))
    o.append('  // Outer walls of the duct, from the speaker flange to the grille'); 
    if not prod: lofts(CD.OU,'fuori','+')
    else: lofts(CD.AO,'fuori_a','+'); lofts(CD.BO,'fuori_b','+')
    o.append('  // Sound passage'+(': two cores coming out from opposite sides, one narrows and one widens' if prod else ''))
    if not prod: lofts(CD.IN,'inside','-')
    else: lofts(CD.AI,'inside_a','-'); lofts(CD.BI,'inside_b','-')
    R1,c1=60.8916-2.4+d,(22.5084,34); R2,c2=88.6888-2.4+d,(-2.8856,22.6939); a=math.radians(24)
    P1=(c1[0]+R1*math.cos(a),c1[1]+R1*math.sin(a)); m1=(c1[0]+R1*math.cos(a/2),c1[1]+R1*math.sin(a/2)); P0=(c1[0]+R1,34)
    b=math.asin((79-c2[1])/R2); P2=(c2[0]+R2*math.cos(b),79); mm_=(a+b)/2; m2=(c2[0]+R2*math.cos(mm_),c2[1]+R2*math.sin(mm_))
    o+=[f'  // Shaped on the dome: {"enters the wall by" if d>0 else "stops earlier, for the gasket, by"} di {abs(d)} mm',
        f'  sketch silhouette_plan on xz {{ outline = path([0, 15 mm], line({pt((P0[0],15))}), line({pt(P0)}), arc({pt(P1)}, through: {pt(m1)}), arc({pt(P2)}, through: {pt(m2)}), line([0, 79 mm])) }}','  silhouette = cut(silhouette_plan, axis: y, outside: true)']
    return o
co=duct('duct_p',-1.7,'','','','',True)
w('duct_p.part','partdown 3\npart "Duct" {\n  // why: closes the space between speaker and grille; required by the sound study\n  material "PETG"\n  color "#c9ccd0"\n  '+modes('material "ABS"',4,100,True)+'\n\n'+'\n'.join(co)+'\n  // Speaker flange on the bed\n  frame print_bed = place(origin: [side * 46.0327 mm, 46.0327 mm, 45.6 mm], z: [side * -0.70710678, -0.70710678, 0], x: [0.70710678, side * -0.70710678, 0])\n'+OR+'\n}\n')
# curved gasket between duct and dome: same shape, only the 1.7 layer
E1=duct('x',-0.12,'','','','',True); 
R1,c1=60.8916-2.4-1.7,(22.5084,34); R2,c2=88.6888-2.4-1.7,(-2.8856,22.6939); a=math.radians(24)
def prof(R1,R2):
    P1=(c1[0]+R1*math.cos(a),c1[1]+R1*math.sin(a)); m1=(c1[0]+R1*math.cos(a/2),c1[1]+R1*math.sin(a/2)); b=math.asin((79-c2[1])/R2); P2=(c2[0]+R2*math.cos(b),79); mmm=(a+b)/2; m2=(c2[0]+R2*math.cos(mmm),c2[1]+R2*math.sin(mmm))
    return f'path([0, 14 mm], line({pt((c1[0]+R1,14))}), line({pt((c1[0]+R1,34))}), arc({pt(P1)}, through: {pt(m1)}), arc({pt(P2)}, through: {pt(m2)}), line([0, 79 mm]))'
E1+=['  // Removed what is behind','  sketch rear_plan on xz { outline = '+prof(R1,R2)+' }','  back = cut(back_plan, axis: y)','  // Does not climb onto the flap of the fabric','  flap = cut(below: xy(39.4 mm))']
w('gasket_grille_p.part',head('Grille gasket','material "Foam" (density: 60 kg/m3)','#4a4d52','bought',E1,des='Closed-cell adhesive foam 3 mm, mounted 1.7, 2.5 wide'))
# ---- parts in PART
def pez(name,file,t,m,c,mk,bed='',des=None,pre='',sub={}):
    Pp=Part()
    if name in SEP: pass
    build(name,Pp)
    if file=='dome':
        Pp.o+=['  // Closed ducts between speaker and grille, one piece with the dome','  use duct_left = part("duct.part", side: 1)','  use duct_right = part("duct.part", side: -1)','  duct_left = import(duct_left)','  duct_right = import(duct_right)']
        i=next(k for k,l in enumerate(Pp.o) if 'Removes: Grille' in l); g=Pp.o[i:-5]; Pp.o=Pp.o[:i]+Pp.o[-5:]+g
    for s,h in sub.items(): 
        if name+'/'+s in Pp.col: Pp.o.append(f'  color {Pp.col[name+"/"+s][0]} "{h}"')
    w(file+'.part',head(t,m,c,mk,Pp.o,bed,pre,des)); return Pp
bcam='frame print_bed = place(origin: [27 mm, -45.6 mm, 48 mm], z: [0, -1, 0], x: [1, 0, 0])'
PETG='material "PETG"'
def prod():
    B45='frame print_bed = place(origin: [41.7193 mm, 41.7193 mm, 45.5 mm], z: [0.70710678, 0.70710678, 0], x: [0.70710678, -0.70710678, 0])'
    BY='frame print_bed = place(origin: [27 mm, -51 mm, 48 mm], z: [0, -1, 0], x: [1, 0, 0])'
    A='material "ABS"'
    IM=[('dome_p','Dome','#7a8088',modes(PCABS),bedz(88.9,1)),('lower_ring_p','Lower ring','#363a40',modes(PCABS,4,100),bedz(29.2,-1)),('upper_ring_p','Upper ring','#363a40',modes(PCABS,4,100),bedz(73.1,-1)),('disc_p','Disc','#f1f0ec',modes(PCABS),bedz(88.5,1)),
     ('light_ring_p','Light ring','#d6eafa',modes('material "Opal polycarbonate" (density: 1200 kg/m3)',4,100,asa=False),bedz(88.5,1)),('button_p','Button','#f1f0ec',modes(A),bedz(88.3,1)),('cap_p','Mic cap','#7a8088',modes(A),bedz(88,1)),
     ('chamber_front_p','Chamber, front shell','#cdd0d4',modes(A,4,100,True,True),B45),('chamber_rear_p','Chamber, rear shell','#b4b9bf',modes(A,4,100,False,True),BY),('bottom_p','Bottom','#3f454d',modes(PCABS,4,100),bedz(0,-1))]
    for n,t in (('cavity_front_p','Front chamber cavity'),('cavity_rear_p','Rear chamber cavity')): pez(n,n,t,PETG,'#9aa0a6','bought',pre="  // why: it is only the cavity to remove from the shell, not printed. Ceiling and floor at half a degree, to come out of the mould\n",des='Auxiliary shape')
    for n,t,c,mk,bed in IM: pez(n,n,t,PETG,c,mk,bed)
FOA='material "Foam" (density: 60 kg/m3)'
RD='  // rough: estimated average density, the true weight is not in the specification\n'
def bought():
    C=dict(CO); 
    for n,file,t,m,c,des,sub in [('fabric_dome_h2','fabric_dome','Dome fabric',C['Fabric_dome'][1],'#8b9198',DES['Fabric_dome'],{}),
     ('Gasket_speaker','gasket_speaker','Speaker gasket',FOA,'#4a4d52','Closed-cell foam 2 mm, 46 x 46, mounted 1.4',{}),
     ('gasket_duct','gasket_duct','Duct gasket',FOA,'#4a4d52','Closed-cell foam 3 mm, 46 x 46 frame, mounted 1.7',{}),('washer_ear','washer_ear','Foam washer',FOA,'#4a4d52','Foam 1.5 mm, ring 8 x 5.2, mounted 1',{}),
     ('Board_main','board_main_p','Main board','material "FR4" (density: 1850 kg/m3)','#1f6b46','SMD main board 65 x 55 mm, chapter 11',{'U1':'#c4c7cb','J1':'#c4c7cb','J2':'#33373d','J4':'#efece2','J5':'#efece2','L1':'#5b626b','C3':'#2a4f8f','J6':'#33373d'}),
     ('Board_control','board_control_p','Control board','material "FR4" (density: 1850 kg/m3)','#1f6b46','SMD control board, 79 mm disc, chapter 11',{'J1':'#33373d','SW1':'#33373d'}),
     ('Cable_plate_2x5','cable_plate_p','Ribbon cable','material "TPU"','#9a9fa5','Ribbon cable 2x5, pitch 2.54',{}),
     ('Gasket_microphone_smd','gasket_microphone_p','Mic gasket',FOA,'#e6e6e2','2 mm foam, disc 6.4 with 2.5 hole',{}),('Fabric_microphone_smd','fabric_microphone_p','Mic fabric',C['Fabric_microphone'][1],'#8b9198','Stretch mesh 0.6 mm, circle 38',{}),
     ('gasket_wire','grommet_p','Grommet','material "TPU"','#2c2e31','Soft grommet 4.4 mm, glued',{}),
     ('Screw_PT22x10','screw_pt22x10','Thread-forming screw 2.2x10','material "304 stainless"','#c9ccd0','Thread-forming for plastic 2.2 x 10, head 3.8',{}),('Screw_PT22x8','screw_pt22x8','Thread-forming screw 2.2x8','material "304 stainless"','#c9ccd0','Thread-forming for plastic 2.2 x 8, head 3.8',{}),('Screw_PT2x6','screw_pt2x6','Thread-forming screw 2x6','material "304 stainless"','#c9ccd0','Thread-forming for plastic 2 x 6, head 3.6',{}),('Screw_PT3x10','screw_pt3x10','Thread-forming screw 3x10','material "304 stainless"','#c9ccd0','Thread-forming for plastic 3 x 10, low head 5.7',{})]:
        pez(n,file,t,m,c,'bought',des=des,pre=RD if '(density' in m else '',sub=sub)
    # speaker and cone
    P0=Part(); build('Speaker_DMA45-8',P0); t,m,c,sub=CO['Speaker_DMA45-8']
    for s,h in sub.items(): P0.o.append(f'  color {P0.col["Speaker_DMA45-8/"+s][0]} "{h}"')
    w('speaker_dma45_8.part',head(t,m,c,'bought',P0.o,des=DES['Speaker_DMA45-8'],pre=RD))
    P0=Part(); P0.only=1; build('Speaker_DMA45-8',P0); w('cone_speaker.part',head('Speaker cone','material "Cardboard" (density: 700 kg/m3)','#d9dbde','bought',P0.o,des=''))
    for n in ('screw_pt22x10','screw_pt22x8','screw_pt2x6','screw_pt3x10'):
        s=open(f'{tr.OUT}/{n}.part.txt').read(); z=0
        if n=='insert_m3x5_7': z=-4.4
        open(f'{tr.OUT}/{n}.part.txt','w').write(s.replace(OR,f'  frame below_head = place(origin: [0, 0, {mm(z)}], z: [0, 0, 1], x: [1, 0, 0])\n'+OR))
if __name__=='__main__':
    prod(); bought(); print(len(SC),'file')
