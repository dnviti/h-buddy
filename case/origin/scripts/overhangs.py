"""overhanging faces of an STL already turned onto the bed: slope beyond LIM degrees from vertical"""
import sys,numpy as np,trimesh
def sb(f,lim=50):
    t=trimesh.load(f); n=t.face_normals; ang=np.degrees(np.arcsin(np.clip(-n[:,2],-1,1))); c=t.triangles_center
    k=(ang>lim)&(c[:,2]>.35); print(f.split('/')[-1],'overhangs beyond',lim,':',round(t.area_faces[k].sum(),1),'mm2')
    idx=np.where(k)[0]
    if not len(idx): return
    adj=t.face_adjacency; adj=adj[k[adj].all(axis=1)]
    for g in sorted(trimesh.graph.connected_components(adj,nodes=idx),key=lambda g:-t.area_faces[g].sum())[:10]:
        a=t.area_faces[g].sum()
        if a>1: v=t.triangles[g].reshape(-1,3); print('   %.1f mm2 ang %.0f'%(a,ang[g].max()),v.min(0).round(1),v.max(0).round(1))
if __name__=='__main__':
    for f in sys.argv[1:]: sb(f)
