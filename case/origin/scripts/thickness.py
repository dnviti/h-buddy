"""local thickness: ray inwards from the surface; uses the STL mesh. thickness.py name [x y z r]"""
import sys,numpy as np,trimesh
D='/home/claude/h2/final/stl_model/'
def sp(n,N=40000,smin=.8,show=7,D=D):
    t=trimesh.load(D+n+'.stl'); t.merge_vertices(digits_vertex=5); np.random.seed(1)
    p,f=trimesh.sample.sample_surface(t,N); nn=t.face_normals[f]
    o=p-nn*1e-4; loc,ir,it=t.ray.intersects_location(o,-nn,multiple_hits=False)
    d=np.full(N,99.); L=np.linalg.norm(loc-o[ir],axis=1); K=(t.face_normals[it]*nn[ir]).sum(1)<-.82; d[ir[K]]=L[K]  # walls only: the other face almost parallel, sharp edges do not count
    k=np.where(d<smin)[0]; a=t.area*len(k)/N
    print(n,'min %.2f'%d.min(),'area below %.1f: %.1f mm2'%(smin,a)); 
    seen=[]
    for i in k[np.argsort(d[k])]:
        if all(np.linalg.norm(p[i]-q)>4 for q in seen): seen.append(p[i]); print('   ',p[i].round(1),'%.2f'%d[i],nn[i].round(2),'r%.1f'%np.hypot(*p[i][:2]))
        if len(seen)>=show: break
if __name__=='__main__':
    for n in sys.argv[1:]: sp(n)
