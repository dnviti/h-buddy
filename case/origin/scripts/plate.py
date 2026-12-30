"""printing position of each part: turns the mesh and sets it on the bed"""
import trimesh,numpy as np,math,sys,os
S='/home/claude/h2/final/stl_model/'
q=math.sqrt(.5)
# direction of the model that points down on the bed
DOWN={'dome_p':(0,0,1),'upper_ring_p':(0,0,-1),'lower_ring_p':(0,0,-1),'disc_p':(0,0,1),'light_ring_p':(0,0,1),'button_p':(0,0,1),'cap_p':(0,0,1),'duct_p':(-q,-q,0),'chamber_front_p':(q,q,0),'chamber_rear_p':(0,-1,0),'base_p':(0,0,-1),'bottom_p':(0,0,-1)}
def turns(t,d):
    t=t.copy(); t.apply_transform(trimesh.geometry.align_vectors(np.array(d,float),[0,0,-1.])); b=t.bounds; t.apply_translation([-(b[0][0]+b[1][0])/2,-(b[0][1]+b[1][1])/2,-b[0][2]]); return t
def load(n): t=trimesh.load(S+n+'.stl'); t.merge_vertices(digits_vertex=5); return t
def overhangs(t,lim=50,mn=2):
    n=t.face_normals; ang=np.degrees(np.arcsin(np.clip(-n[:,2],-1,1))); c=t.triangles_center; k=(ang>lim)&(t.triangles[:,:,2].min(1)>.05); idx=np.where(k)[0]; out=[]
    if len(idx):
        adj=t.face_adjacency; adj=adj[k[adj].all(axis=1)]
        for g in sorted(trimesh.graph.connected_components(adj,nodes=idx),key=lambda g:-t.area_faces[g].sum()):
            a=t.area_faces[g].sum()
            if a>mn: v=t.triangles[g].reshape(-1,3); out.append((round(a,1),round(ang[g].max()),v.min(0).round(1).tolist(),v.max(0).round(1).tolist()))
    return round(t.area_faces[k].sum(),1),out
if __name__=='__main__':
    for n in sys.argv[1:] or DOWN:
        t=turns(load(n),DOWN[n]); a=t.area_faces[(t.face_normals[:,2]<-.999)&(t.triangles_center[:,2]<.02)].sum()
        s,o=overhangs(t); print(n,'closed' if t.is_watertight else 'OPEN',t.extents.round(1),'rest',round(a),'cm3',round(t.volume/1000,1),'| overhangs',s)
        for x in o[:9]: print('    ',x)
