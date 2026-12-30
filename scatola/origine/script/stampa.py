"""STL pronti: girati, appoggiati, sinistri e destri separati"""
from piatto import *
O='/home/claude/h2/finale/stl/'; N={'cappuccio_p':4}; AS={'camera_davanti_p','camera_dietro_p'}
import glob
for f in glob.glob(O+'*.stl'): os.remove(f)
for n,d in GIU.items():
    t=carica(n); L=[(n[:-2],t,d)]
    if n in AS:
        m=t.copy(); m.apply_transform(np.diag([-1.,1,1,1])); 
        if m.volume<0: m.invert()
        L=[(n[:-2]+'_sinistra',t,d),(n[:-2]+'_destra',m,(-d[0],d[1],d[2]))]
    if n=='condotto_p': L=[('condotto_x2',t,d)]
    if n in N: L=[(n[:-2]+f'_x{N[n]}',t,d)]
    for a,u,k in L:
        g=gira(u,k); g.export(O+a+'.stl'); print(a,'chiuso' if g.is_watertight else 'APERTO',g.extents.round(1),'cm3',round(g.volume/1000,1))
P=O+'prove/'; os.makedirs(P,exist_ok=True)
for f in glob.glob(P+'*.stl'): os.remove(f)
SU={'prova_cupola','prova_disco','prova_microfono'}
for f in sorted(glob.glob(S+'prova_*.stl')):
    n=os.path.basename(f)[:-4]; g=gira(carica(n),(0,0,1) if n in SU else (0,0,-1)); g.export(P+n+'.stl'); print(n,'chiuso' if g.is_watertight else 'APERTO',len(g.split(only_watertight=False)),g.extents.round(1),sbalzi(g)[1][:3])
import shutil; shutil.copy(O+'cappuccio_x4.stl',P+'cappuccio_x1.stl')
