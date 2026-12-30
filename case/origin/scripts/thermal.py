"""Steady-state thermal estimate: a single inner air volume, walls, draught between slots. Stated assumptions; expected error +-30%."""
import trimesh,numpy as np,math,sys
D='/home/claude/h2/final/stl_model/'
def outer(names,zmin=1.):
    t=trimesh.util.concatenate([trimesh.load(D+n+'.stl') for n in names]); r=np.hypot(*t.triangles_center[:,:2].T); z=t.triangles_center[:,2]; n=t.face_normals; er=t.triangles_center[:,:2]/r[:,None]
    outer=((n[:,:2]*er).sum(1)>.1)&(r>50)|((n[:,2]>.5)&(z>78.5)&(r<60)); return t.area_faces[outer&(z>zmin)].sum()
A=.0515 # m2, silhouette: cone 84-54 high 60, base high 29, top face
def interno(P,Ta=25,inl=0,out=0,H=.0):
    dT=20.
    for _ in range(200):
        hi=5.5; ho=3.2*(max(dT*.35,.5)/10)**.25+5.0 # natural + radiation
        R=(1/hi+.0024/.19+.0006/.05+1/ho)/A
        a=0 if not(inl and out) else 1/math.sqrt(1/inl**2+1/out**2)*1e-6
        Q=.6*a*math.sqrt(2*9.81*H*max(dT,.1)/(273+Ta)); G=1.15*1007*Q*.8
        Rf=(1/3.+.0025/.19+1/6.)/.0142 # bottom, 3.5 mm from the table
        dT=.5*dT+.5*P/(1/R+1/Rf+G)
    return dT,G*dT
if __name__=='__main__':
    casi={'normale, 0.85 A':4.25,'worst, 1.3 A fixed':6.5}
    V={'prototype now':(280*.95,165,.015),'prototype with more holes underneath':(280*.95+520,165,.015),'production now':(270,155,.014),'production with more holes underneath':(270+520,155,.014),'and taller slots at the back':(790,255,.0165)}
    for k,(i,o,h) in V.items():
        for c,P in casi.items():
            d,w=interno(P,30,i,o,h); print(f'{k:32s} {c:22s} air +{d:.0f} K (a 30 C: {30+d:.0f}) of which through the slots {w:.2f} W')
