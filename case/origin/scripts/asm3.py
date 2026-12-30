import sys,json,math,re; sys.argv=sys.argv[:1]
import tr; from tr import *
S=tr.txt
A4=['az 0','az 180','az 270','az 90']; ID='none'
def asm(file,title,intro,bodies,screws,fit):
    U=[];F=[];J=[]
    for v,fl,mv,*x in bodies:
        mir='mirror' in x; par=[p for p in x if p!='mirror']; q=len(mv) if isinstance(mv,list) else 1; mv=mv if isinstance(mv,list) else [mv]
        U.append(f'  use {v} = part("{fl}.part"'+(', mirror: yz' if mir else '')+''.join(', '+p for p in par)+(f', copies: {q}' if q>1 else '')+')')
        for i,m in enumerate(mv):
            ref=f'{v}[{i}]' if q>1 else v; jn=f'{v}_{i+1}' if q>1 else 'mounts_'+v; fr=f'{v}_seat_{i+1}' if q>1 else v+'_seat'
            if mir: F.append(f'  frame {fr} = place(origin: [0, 0, 0], z: [0, 0, 1], x: [-1, 0, 0])')
            elif m in(ID,'az 0'): fr='world'
            else:
                if m.startswith('az'): a=math.radians(float(m[3:])); O=(0,0,0); X=(math.cos(a),-math.sin(a),0)
                else: O=tuple(map(float,m[2:].split(','))); X=(1,0,0)
                F.append(f'  frame {fr} = place(origin: {pt(O)}, z: [0, 0, 1], x: {dr(X)})')
            J.append(f'  joint {jn} = fixed({fr}, {ref}.origin, same_way: true)')
    for tag,d,pts,screw,ins,cm in screws:
        k=len(pts); z1=k==1; X=(1,0,0) if abs(d[2])>.5 else (-d[1],d[0],0)
        U+=[f'  // {cm}',f'  use screw_{tag} = part("{screw}.part"{f", copies: {k}" if k>1 else ""})']+([f'  use insert_{tag} = part("{ins}.part"{f", copies: {k}" if k>1 else ""})'] if ins else [])
        for i,p in enumerate(pts):
            F.append(f'  frame axis_{tag}_{i+1} = place(origin: {pt(p)}, z: {dr(d)}, x: {dr(X)})')
            for n in ['screw_'+tag]+(['insert_'+tag] if ins else []): J.append(f'  joint {n}_{i+1} = fixed(axis_{tag}_{i+1}, {n}{"" if z1 else f"[{i}]"}.below_head, same_way: true)')
    write(file,f'partdown 3\nassembly "{title}" {{\n  // {intro}\n'+'\n'.join(U)+'\n\n'+'\n'.join(F)+'\n\n'+'\n'.join(J)+'\n\n'+'\n'.join('  '+x for x in fit)+'\n}\n')
def tab(sec,g,end):
    t=S[S.index(sec):S.index(end)]; r=re.search(rf'^\| {g} \| .*\| (.*?) \|$',t,re.M)[1]; return [tuple(map(float,x.split(','))) for x in re.findall(r'\(([^)]*)\)',r)]
V=lambda g:tab('### 5.3',g,'### 5.4')
q=math.sqrt(.5); Z=(0,0,1)
import blocks as K
VC=lambda s,n:[(s*(n*q+v*q),n*q-v*q,z) for v,z in K.VC]
m4=['none','T -71.4167,0,0','T -77.0748,80.4152,0','T 5.658,80.4152,0']
def comuni(sx):
    return [('speaker_dma45_8','speaker_dma45_8',['az 0','az 270']),('cone_speaker','cone_speaker',['az 0','az 270']),('gasket_speaker','gasket_speaker',['az 0','az 270']),('gasket_duct','gasket_duct',['az 0','az 270']),
    ('foam_rest','foam_rest',['none','T -100,0,0']),('foot_adhesive','foot_adhesive',m4),('cable_usb_c','cable_usb_c',ID)]
R=lambda x,y:(x,y)
ear=[(13.5765,58.2656),(58.2656,13.5765),(-13.5765,58.2656),(-58.2656,13.5765)]
shift=['none','T -70,0,0','T -35,35,0','T -35,-35,0']
asm('main.asm','Desktop speaker','Same parts, 3D printed or injection moulded, and two SMD boards. +Y is the front',
 [(n,n,ID) for n in('dome_p',)]+[('fabric_dome','fabric_dome',ID)]+[(n,n,ID) for n in('upper_ring_p','lower_ring_p','disc_p','light_ring_p','button_p','board_control_p')]
 +[(n,n,shift) for n in('cap_p','fabric_microphone_p','gasket_microphone_p')]
 +[('duct_left','duct_p',ID,'side: 1'),('duct_right','duct_p',ID,'side: -1'),('gasket_grille_left','gasket_grille_p',ID,'side: 1'),('gasket_grille_right','gasket_grille_p',ID,'side: -1'),
 ('chamber_front_left','chamber_front_p',ID),('chamber_front_right','chamber_front_p',ID,'mirror'),('chamber_rear_left','chamber_rear_p',ID),('chamber_rear_right','chamber_rear_p',ID,'mirror'),('grommet_left','grommet_p',ID),('grommet_right','grommet_p',ID,'mirror'),
 ('washer_ear','washer_ear',[f'T {x-13.5765:.4f},{y-58.2656:.4f},0' for x,y in ear]),('board_main_p','board_main_p',ID),('cable_plate_p','cable_plate_p',ID),('base_p','base_p',ID),('bottom_p','bottom_p',ID)]+comuni(1),
 [('v1',Z,[(*rot(a)((0,73)),31.5) for a in K.AZC],'screw_pt22x10',None,'V1: lower ring on dome, clamps the fabric'),('v2',Z,V('V2'),'screw_pt22x10',None,'V2: upper ring on dome, clamps the fabric'),('v3',Z,[(x,y,79.9) for x,y in K.VS],'screw_pt2x6',None,'V3: control board on top disc, presses the four microphones'),
  ('v4',Z,[(x,y,25.8) for x,y in ear],'screw_pt22x10',None,'V4: chambers on lower ring'),('v4b',(0,0,-1),[(36,22,78.5)],'screw_pt22x8',None,'V4: left chamber at the top, rests on the closed bottom of the slot and keeps the duct gasket pressed'),('v4c',(0,0,-1),[(-36,22,78.5)],'screw_pt22x8',None,'V4: right chamber at the top, keeps the duct gasket pressed'),('v5_left',(-q,-q,0),VC(1,63.4),'screw_pt3x10',None,'V5: left speaker'),('v5_right',(q,-q,0),VC(-1,63.4),'screw_pt3x10',None,'V5: right speaker')],
 ['// The screws form their own thread in the plastic']+[f'fit thread_{a} = threaded(screw_{a}, {b}, pitch: 1 mm)' for a,b in(('v1','dome_p'),('v2','dome_p'),('v3','disc_p'),('v4','lower_ring_p'),('v4b','chamber_front_left'),('v4c','chamber_front_right'),('v5_left','chamber_front_left'),('v5_right','chamber_front_right'))]
 +['fit fabric_bite = pressed(dome_fabric, lower_ring_p, by: 0.25 mm)'])
