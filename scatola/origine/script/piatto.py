"""posizione di stampa di ogni pezzo: gira la maglia e la appoggia sul piatto"""
import trimesh,numpy as np,math,sys,os
S='/home/claude/h2/finale/stl_modello/'
q=math.sqrt(.5)
# direzione del modello che va in giu' sul piatto
GIU={'cupola_p':(0,0,1),'anello_alto_p':(0,0,-1),'anello_basso_p':(0,0,-1),'disco_p':(0,0,1),'anello_luce_p':(0,0,1),'tasto_p':(0,0,1),'cappuccio_p':(0,0,1),'condotto_p':(-q,-q,0),'camera_davanti_p':(q,q,0),'camera_dietro_p':(0,-1,0),'base_p':(0,0,-1),'fondo_p':(0,0,-1)}
def gira(t,d):
    t=t.copy(); t.apply_transform(trimesh.geometry.align_vectors(np.array(d,float),[0,0,-1.])); b=t.bounds; t.apply_translation([-(b[0][0]+b[1][0])/2,-(b[0][1]+b[1][1])/2,-b[0][2]]); return t
def carica(n): t=trimesh.load(S+n+'.stl'); t.merge_vertices(digits_vertex=5); return t
def sbalzi(t,lim=50,mn=2):
    n=t.face_normals; ang=np.degrees(np.arcsin(np.clip(-n[:,2],-1,1))); c=t.triangles_center; k=(ang>lim)&(t.triangles[:,:,2].min(1)>.05); idx=np.where(k)[0]; out=[]
    if len(idx):
        adj=t.face_adjacency; adj=adj[k[adj].all(axis=1)]
        for g in sorted(trimesh.graph.connected_components(adj,nodes=idx),key=lambda g:-t.area_faces[g].sum()):
            a=t.area_faces[g].sum()
            if a>mn: v=t.triangles[g].reshape(-1,3); out.append((round(a,1),round(ang[g].max()),v.min(0).round(1).tolist(),v.max(0).round(1).tolist()))
    return round(t.area_faces[k].sum(),1),out
if __name__=='__main__':
    for n in sys.argv[1:] or GIU:
        t=gira(carica(n),GIU[n]); a=t.area_faces[(t.face_normals[:,2]<-.999)&(t.triangles_center[:,2]<.02)].sum()
        s,o=sbalzi(t); print(n,'chiuso' if t.is_watertight else 'APERTO',t.extents.round(1),'appoggio',round(a),'cm3',round(t.volume/1000,1),'| sbalzi',s)
        for x in o[:9]: print('    ',x)
