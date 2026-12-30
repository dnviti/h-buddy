"""Snap calculation: cantilever beam and flat tongue. E and limits: typical literature values for solid parts, to be verified with a test."""
import math
PETG=dict(E=1700,mu=.3); ABS=dict(E=2300,mu=.35)
def beam(b,t,L,y,m,alfa,beta):
    F=m['E']*b*t**3*y/(4*L**3); eps=1.5*t*y/L**2
    W=lambda a:F*(m['mu']+math.tan(math.radians(a)))/max(1e-9,(1-m['mu']*math.tan(math.radians(a))))
    return eps*100,F,W(alfa),(W(beta) if beta<65 else None)
def tongue(b,t,L,h,ta,y,m,alfa,beta): # vertical arm h on a flat tongue of length L
    EI=m['E']*b*t**3/12; EA=m['E']*b*ta**3/12; C=h*h*L/EI+h**3/(3*EA); F=y/C; M=F*h
    eps=M*t/2/EI; sig=M/(b*ta*ta/6); a=math.tan(math.radians(alfa)); r=math.tan(math.radians(beta)); mu=m['mu']
    return eps*100,F,F*(mu+a)/(1-mu*a),F*(mu+r)/(1-mu*r),sig
print('PETG PROTOTYPE (limit: 2.5% in the layer plane, 1.25% across the layers)')
print('right CoreBoard tab: eps %.2f%% F %.1f N goes in %.1f N holds %.1f N, root %.1f MPa'%tongue(7,1.9,11.4,10.7,2.5,.75,PETG,29,60))
print('left CoreBoard tab: eps %.2f%% F %.1f N goes in %.1f N holds %.1f N, root %.1f MPa'%tongue(5.8,1.9,12,10.7,2.5,.75,PETG,29,60))
print('perfboard tab: eps %.2f%% F %.1f N goes in %.1f N holds %.1f N, root %.1f MPa'%tongue(5,1.9,16,6.9,2.5,.75,PETG,29,60))
e=beam(6,2.6,20.5,1.3,PETG,36,89); print('bottom tongue: eps %.2f%% F %.1f N'%e[:2])
e=beam(5,2.4,13.5,.55,PETG,0,0); print('bridge fingers: eps %.2f%% F %.1f N each, two per microphone'%e[:2])
e=beam(7.6,3,14,.25,PETG,0,0); print('disc hook past the rib: eps %.2f%% F %.1f N per hook; torque about %.2f Nm'%(e[0],e[1],3*e[1]*(PETG['mu']+.9)*.044))
def hook(w,thick,sig,off=4.0,h=2.9): Z=w*thick**2/6; return sig*Z/(off+h)
print('bottom hooks: %.0f N each at 12 MPa across the layers, %.0f N with five'%(hook(6,4.9,12),5*hook(6,4.9,12)))
print('PRODUCTION (limit used: 2% ABS/PC-ABS repeated, 3% once)')
for n,b,t,L,y in(('disc finger x6',8,1.25,6.9,.35),('base arm x5',8,2,17.5,1.3)):
    e=beam(b,t,L,y,ABS,35,0); print(n,'eps %.2f%% F %.1f N enters %.1f N'%e[:3])
print('right board tab: eps %.2f%% F %.1f N goes in %.1f N holds %.1f N, root %.1f MPa'%tongue(4.2,1.6,10.3,11,1.8,.75,ABS,29,60))
print('left board tab: eps %.2f%% F %.1f N goes in %.1f N holds %.1f N, root %.1f MPa'%tongue(5.8,1.6,10.3,11,1.8,.75,ABS,29,60))
e=beam(6,2.4,20.5,1.3,ABS,36,89); print('bottom tongue: eps %.2f%% F %.1f N'%e[:2])
print('disc bead, ejection from the mould: %.1f%%'%(.55/47.2*100))
A=46*46-41*41.2; print('duct gasket: area %.0f mm2; at 43%% compression and 30-60 kPa: %.0f-%.0f N per chamber'%(A,A*.03,A*.06))
