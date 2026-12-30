import numpy as np, trimesh, manifold3d as m3, math, sys, os
D='/home/claude/h2/finale/stl_modello/'
def L(n):
    t=trimesh.load(D+n+'.stl'); t.merge_vertices(digits_vertex=5)
    m=m3.Manifold(m3.Mesh64(np.asarray(t.vertices,float),np.asarray(t.faces,np.uint64)))
    if m.status()!=m3.Error.NoError: print('maglia',n,m.status())
    return m
C={}
def M(n):
    if n not in C: C[n]=L(n)
    return C[n]
R=lambda m,a: m.rotate([0,0,-a]); T=lambda m,v: m.translate(list(v)); mir=lambda m: m.mirror([1,0,0])
def urto(a,b):
    k=a^b; v=k.volume()
    return (0,None) if v<.02 else (round(v,2),[round(x,1) for x in k.bounding_box()])
def percorso(nome,mob,fissi,passi):
    peg={}
    for et,fn in passi:
        for a,ma in mob.items():
            mm=fn(ma)
            for b,mb in fissi.items():
                v,bb=urto(mm,mb)
                if v and v>peg.get((a,b),(0,))[0]: peg[a,b]=(v,et,bb)
    print('==',nome,'| nessun urto' if not peg else '',flush=True)
    for k,v in sorted(peg.items(),key=lambda x:-x[1][0]): print('   ',k,v)
