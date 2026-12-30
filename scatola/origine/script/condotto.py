import math,json
from shapely.geometry import Polygon,Point
# sezioni (n, [(u,z)x4 lato destro dal basso])  interno / esterno
IN=[(65.1,[(20.5,25),(20.5,34),(20.5,42),(20.5,52),(20.5,66.2)]),(65.25,[(20.5,25),(20.5,34),(20.5,42),(20.5,52),(20.5,66.2)]),(68.6,[(18.8,25.8),(20.6,32.6),(23.8,43),(28.5,54),(28.5,74)]),(71.5,[(16.5,35.2),(22,39.2),(25.4,44),(31,55),(31,81)]),(82,[(17,46),(26,48.7),(30.5,52),(34,58),(34,92)])]
OU=[(65.1,[(23,22.6),(23,34),(23,42),(23,52),(23,68.6)]),(65.25,[(23,22.6),(23,34),(23,42),(23,52),(23,68.6)]),(68.6,[(20.8,23.4),(22.8,31.5),(26.1,43),(31,53),(31,76.4)]),(71.5,[(17.5,31.65),(23.5,38.3),(27.7,43.5),(33.4,54),(33.4,83.5)]),(82,[(17.5,45.1),(28,47.9),(33,51),(36.5,57),(36.5,94.5)])]
def bordo(S): # 0.85 mm diritti dietro la flangia, poi il tetto sale piu' in fretta: niente labbro a coltello
    a,b=S[0][1],next(k for k in S if k[0]>68)[1]; t=(67.2-65.95)/(68.6-65.95)
    m=[(x+(X-x)*t,z+(Z-z)*t) for (x,z),(X,Z) in zip(a,b)]; m[-1]=(m[-1][0],70.95)
    return [S[0],(65.95,a),(67.2,m)]+[k for k in S if k[0]>68]
IN=bordo(IN)
def sez(S,n):
    i=max(k for k in range(len(S)-1) if S[k][0]<=n+1e-9); a,b=S[i],S[i+1]; t=(n-a[0])/(b[0]-a[0])
    return [(x+(X-x)*t,z+(Z-z)*t) for (x,z),(X,Z) in zip(a[1],b[1])]
# produzione: il condotto e' fatto da due anime che escono dalle due parti lungo l'asse della cassa. A si stringe andando avanti, B si allarga: nessun sottosquadro
AI=[(65.1,[(20.3,25),(20.5,25.4),(20.5,66.2)]),(66.1,[(20.2,25.05),(20.48,25.6),(20.48,66.18)]),(68.6,[(18.8,25.8),(20.44,32),(20.44,66.14)]),(71.5,[(16.5,35.2),(20.39,38.03),(20.39,66.1)]),(82,[(17,46),(20.2,46.96),(20.2,65.9)])]
BI=[(65.1,[(16.8,42.4),(19.5,44.4),(20.5,44.8),(20.5,50),(20.5,66.2)]),(68.6,[(16.8,42.35),(23.4,44.7),(26.2,50.2),(28.5,54),(28.5,74)]),(71.5,[(16.8,42.3),(24.9,44.3),(28,50.6),(31,55.2),(31,81)]),(82,[(16.8,42.2),(25.9,43.8),(29.6,51),(34,58),(34,92)])]
AO=[(65.1,[(22.8,22.6),(23,23.2),(23,68.6)]),(66.1,[(22.7,22.65),(22.98,23.4),(22.98,68.58)]),(70.3,[(20.8,24.2),(22.9,31.5),(22.9,68.5)]),(73,[(17.5,34.2),(22.85,38),(22.85,68.4)]),(82,[(17.5,44.1),(22.6,45.7),(22.6,68.2)])]
BO=[(65.1,[(17.5,39.9),(23,41),(23,43.5),(23,50),(23,68.6)]),(68.6,[(17.5,40),(25.2,41.5),(28.2,48.6),(31,53),(31,76.4)]),(71.5,[(17.5,40.1),(26.7,41.75),(30,49),(33.4,54),(33.4,83.5)]),(82,[(17.5,40.3),(27.9,42.2),(31.9,49.8),(36.5,57),(36.5,94.5)])]
BI=bordo(BI)
def poly(r): return Polygon(r+[(-u,z) for u,z in reversed(r)])
def rin(z):
    if z<=38.5: return 80.5755
    a=22.5084+math.sqrt(max(0,(60.8916-2.4)**2-(z-34)**2)); b=-2.8856+math.sqrt((88.6888-2.4)**2-(z-22.6939)**2)
    return a if math.degrees(math.atan2(z-34,a-22.5084))<24 else b
def dentro(u,z,gioco=0):
    r=rin(z)-gioco
    if r<abs(u): return False
    n=math.sqrt(r*r-u*u)
    return n>=65.9 and poly(sez(IN,n)).buffer(-.2).contains(Point(u,z)) and poly(sez(AI,n)).union(poly(sez(BI,n))).buffer(-.2).contains(Point(u,z))
if __name__=='__main__':
    best={}
    for d,p in((4.6,5.4),(4.6,5.46)):
      for k in range(47):
       for off in(0,.5):
        H=[]
        for i in range(11):
          z=40+k*.1+i*(p*.866025)
          for j in range(-8,9):
            u=(j+((i+2*off)%2)*.5)*p
            if all(dentro(u+(d/2)*math.cos(a*math.pi/12),z+(d/2)*math.sin(a*math.pi/12)) for a in range(24)): H.append((round(u,3),round(z,3)))
        if len(H)>len(best.get((d,p),[])): best[d,p]=H
      print(d,p,len(best[d,p]),len(best[d,p])*math.pi*d*d/400,sorted({h[1] for h in best[d,p]}))
    A=0
    for z in[40+.25*i for i in range(140)]:
        A+=sum(.0025*1 for u in[-30+.25*k*4 for k in range(61)] if dentro(u,z)) 
    print('bocca cm2',A); json.dump(best[4.6,5.4],open('/home/claude/cad-tools4/griglia.json','w'))
