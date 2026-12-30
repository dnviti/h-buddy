"""summarises the draft samples: area per band and places below 0.4 degrees (excluding the points where a curved face changes side)"""
import re,numpy as np
t=open('/tmp/dr.txt').read(); b=None
for l in t.split('\n'):
    m=re.search(r'DRAFT body: "production\.(.*?)"',l); b=m[1] if m else b
    m=re.search(r'SAMPLES file: "(.*?)"',l)
    if not m: continue
    a=np.loadtxt(m[1]); A,fc,d,p=a[:,6],a[:,7],a[:,8],a[:,9]; u=p<0
    print(f'{b}: totale {A.sum():.0f} mm2 | undercut {A[u].sum():.1f} | 0-0.4 gradi {A[~u&(d<.4)].sum():.1f} | 0.4-0.9 {A[~u&(d>=.4)&(d<.9)].sum():.0f} | beyond {A[~u&(d>=.9)].sum():.0f}')
    for name,k in(('BELOW',u),('zero',~u&(d<.4))):
        g=[(A[k&(fc==f)].sum(),f) for f in set(fc[k])]; g.sort(reverse=True)
        for s,f in g[:9]:
            if s<1.5: break
            i=np.where(k&(fc==f))[0]; tot=A[fc==f].sum(); c=a[i,:3]; j=i[len(i)//2]
            print(f'   {name} face {int(f)} {s:.1f} di {tot:.0f} mm2, x {c[:,0].min():.1f}..{c[:,0].max():.1f} y {c[:,1].min():.1f}..{c[:,1].max():.1f} z {c[:,2].min():.1f}..{c[:,2].max():.1f}, n {a[j,3:6].round(2)}')
