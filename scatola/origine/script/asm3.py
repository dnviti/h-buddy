import sys,json,math,re; sys.argv=sys.argv[:1]
import tr; from tr import *
S=tr.txt
A4=['az 0','az 180','az 270','az 90']; ID='nessuno'
def asm(file,titolo,intro,corpi,viti,fit):
    U=[];F=[];J=[]
    for v,fl,mv,*x in corpi:
        mir='mirror' in x; par=[p for p in x if p!='mirror']; q=len(mv) if isinstance(mv,list) else 1; mv=mv if isinstance(mv,list) else [mv]
        U.append(f'  use {v} = part("{fl}.part"'+(', mirror: yz' if mir else '')+''.join(', '+p for p in par)+(f', copies: {q}' if q>1 else '')+')')
        for i,m in enumerate(mv):
            ref=f'{v}[{i}]' if q>1 else v; jn=f'{v}_{i+1}' if q>1 else 'monta_'+v; fr=f'{v}_posto_{i+1}' if q>1 else v+'_posto'
            if mir: F.append(f'  frame {fr} = place(origin: [0, 0, 0], z: [0, 0, 1], x: [-1, 0, 0])')
            elif m in(ID,'az 0'): fr='world'
            else:
                if m.startswith('az'): a=math.radians(float(m[3:])); O=(0,0,0); X=(math.cos(a),-math.sin(a),0)
                else: O=tuple(map(float,m[2:].split(','))); X=(1,0,0)
                F.append(f'  frame {fr} = place(origin: {pt(O)}, z: [0, 0, 1], x: {dr(X)})')
            J.append(f'  joint {jn} = fixed({fr}, {ref}.origine, same_way: true)')
    for tag,d,pts,vite,ins,cm in viti:
        k=len(pts); z1=k==1; X=(1,0,0) if abs(d[2])>.5 else (-d[1],d[0],0)
        U+=[f'  // {cm}',f'  use vite_{tag} = part("{vite}.part"{f", copies: {k}" if k>1 else ""})']+([f'  use inserto_{tag} = part("{ins}.part"{f", copies: {k}" if k>1 else ""})'] if ins else [])
        for i,p in enumerate(pts):
            F.append(f'  frame asse_{tag}_{i+1} = place(origin: {pt(p)}, z: {dr(d)}, x: {dr(X)})')
            for n in ['vite_'+tag]+(['inserto_'+tag] if ins else []): J.append(f'  joint {n}_{i+1} = fixed(asse_{tag}_{i+1}, {n}{"" if z1 else f"[{i}]"}.sotto_testa, same_way: true)')
    write(file,f'partdown 3\nassembly "{titolo}" {{\n  // {intro}\n'+'\n'.join(U)+'\n\n'+'\n'.join(F)+'\n\n'+'\n'.join(J)+'\n\n'+'\n'.join('  '+x for x in fit)+'\n}\n')
def tab(sec,g,fine):
    t=S[S.index(sec):S.index(fine)]; r=re.search(rf'^\| {g} \| .*\| (.*?) \|$',t,re.M)[1]; return [tuple(map(float,x.split(','))) for x in re.findall(r'\(([^)]*)\)',r)]
V=lambda g:tab('### 5.3',g,'### 5.4')
q=math.sqrt(.5); Z=(0,0,1)
import blocchi as K
VC=lambda s,n:[(s*(n*q+v*q),n*q-v*q,z) for v,z in K.VC]
m4=['nessuno','T -71.4167,0,0','T -77.0748,80.4152,0','T 5.658,80.4152,0']
def comuni(sx):
    return [('cassa_dma45_8','cassa_dma45_8',['az 0','az 270']),('membrana_cassa','membrana_cassa',['az 0','az 270']),('guarnizione_cassa','guarnizione_cassa',['az 0','az 270']),('guarnizione_condotto','guarnizione_condotto',['az 0','az 270']),
    ('schiuma_appoggio','schiuma_appoggio',['nessuno','T -100,0,0']),('piedino_adesivo','piedino_adesivo',m4),('cavo_usb_c','cavo_usb_c',ID)]
R=lambda x,y:(x,y)
ear=[(13.5765,58.2656),(58.2656,13.5765),(-13.5765,58.2656),(-58.2656,13.5765)]
tras=['nessuno','T -70,0,0','T -35,35,0','T -35,-35,0']
asm('main.asm','Altoparlante da tavolo','Stessi pezzi, stampati in 3D o a iniezione, e due schede SMD. +Y è il davanti',
 [(n,n,ID) for n in('cupola_p',)]+[('stoffa_cupola','stoffa_cupola',ID)]+[(n,n,ID) for n in('anello_alto_p','anello_basso_p','disco_p','anello_luce_p','tasto_p','scheda_comandi_p')]
 +[(n,n,tras) for n in('cappuccio_p','stoffa_microfono_p','guarnizione_microfono_p')]
 +[('condotto_sx','condotto_p',ID,'lato: 1'),('condotto_dx','condotto_p',ID,'lato: -1'),('guarnizione_griglia_sx','guarnizione_griglia_p',ID,'lato: 1'),('guarnizione_griglia_dx','guarnizione_griglia_p',ID,'lato: -1'),
 ('camera_davanti_sx','camera_davanti_p',ID),('camera_davanti_dx','camera_davanti_p',ID,'mirror'),('camera_dietro_sx','camera_dietro_p',ID),('camera_dietro_dx','camera_dietro_p',ID,'mirror'),('passafilo_sx','passafilo_p',ID),('passafilo_dx','passafilo_p',ID,'mirror'),
 ('rondella_orecchia','rondella_orecchia',[f'T {x-13.5765:.4f},{y-58.2656:.4f},0' for x,y in ear]),('scheda_principale_p','scheda_principale_p',ID),('cavo_piatto_p','cavo_piatto_p',ID),('base_p','base_p',ID),('fondo_p','fondo_p',ID)]+comuni(1),
 [('v1',Z,[(*rot(a)((0,73)),31.5) for a in K.AZC],'vite_pt22x10',None,'V1: anello basso su cupola, blocca la stoffa'),('v2',Z,V('V2'),'vite_pt22x10',None,'V2: anello alto su cupola, blocca la stoffa'),('v3',Z,[(x,y,79.9) for x,y in K.VS],'vite_pt2x6',None,'V3: scheda comandi su disco, preme i quattro microfoni'),
  ('v4',Z,[(x,y,25.8) for x,y in ear],'vite_pt22x10',None,'V4: camere su anello basso'),('v4b',(0,0,-1),[(36,22,78.5)],'vite_pt22x8',None,'V4: camera sinistra in alto, si appoggia sul fondo chiuso dell\'asola e tiene premuta la guarnizione del condotto'),('v4c',(0,0,-1),[(-36,22,78.5)],'vite_pt22x8',None,'V4: camera destra in alto, tiene premuta la guarnizione del condotto'),('v5_sx',(-q,-q,0),VC(1,63.4),'vite_pt3x10',None,'V5: cassa sinistra'),('v5_dx',(q,-q,0),VC(-1,63.4),'vite_pt3x10',None,'V5: cassa destra')],
 ['// Le viti si formano il filetto nella plastica']+[f'fit filetto_{a} = threaded(vite_{a}, {b}, pitch: 1 mm)' for a,b in(('v1','cupola_p'),('v2','cupola_p'),('v3','disco_p'),('v4','anello_basso_p'),('v4b','camera_davanti_sx'),('v4c','camera_davanti_dx'),('v5_sx','camera_davanti_sx'),('v5_dx','camera_davanti_dx'))]
 +['fit morso_stoffa = pressed(stoffa_cupola, anello_basso_p, by: 0.25 mm)'])
