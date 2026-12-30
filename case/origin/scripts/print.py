"""STLs ready: turned, set down, left and right separate"""
from plate import *
O='/home/claude/h2/final/stl/'; N={'cap_p':4}; AS={'chamber_front_p','chamber_rear_p'}
import glob
for f in glob.glob(O+'*.stl'): os.remove(f)
for n,d in DOWN.items():
    t=load(n); L=[(n[:-2],t,d)]
    if n in AS:
        m=t.copy(); m.apply_transform(np.diag([-1.,1,1,1])); 
        if m.volume<0: m.invert()
        L=[(n[:-2]+'_left',t,d),(n[:-2]+'_right',m,(-d[0],d[1],d[2]))]
    if n=='duct_p': L=[('duct_x2',t,d)]
    if n in N: L=[(n[:-2]+f'_x{N[n]}',t,d)]
    for a,u,k in L:
        g=turns(u,k); g.export(O+a+'.stl'); print(a,'closed' if g.is_watertight else 'OPEN',g.extents.round(1),'cm3',round(g.volume/1000,1))
P=O+'tests/'; os.makedirs(P,exist_ok=True)
for f in glob.glob(P+'*.stl'): os.remove(f)
SU={'test_dome','test_disc','test_microphone'}
for f in sorted(glob.glob(S+'test_*.stl')):
    n=os.path.basename(f)[:-4]; g=turns(load(n),(0,0,1) if n in SU else (0,0,-1)); g.export(P+n+'.stl'); print(n,'closed' if g.is_watertight else 'OPEN',len(g.split(only_watertight=False)),g.extents.round(1),overhangs(g)[1][:3])
import shutil; shutil.copy(O+'cap_x4.stl',P+'cap_x1.stl')
