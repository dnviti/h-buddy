"""Calcolo degli scatti: trave a sbalzo e lingua piana. E e limiti: valori tipici di letteratura per pezzi solidi, da verificare con una prova."""
import math
PETG=dict(E=1700,mu=.3); ABS=dict(E=2300,mu=.35)
def trave(b,t,L,y,m,alfa,beta):
    F=m['E']*b*t**3*y/(4*L**3); eps=1.5*t*y/L**2
    W=lambda a:F*(m['mu']+math.tan(math.radians(a)))/max(1e-9,(1-m['mu']*math.tan(math.radians(a))))
    return eps*100,F,W(alfa),(W(beta) if beta<65 else None)
def lingua(b,t,L,h,ta,y,m,alfa,beta): # braccio verticale h su lingua piana lunga L
    EI=m['E']*b*t**3/12; EA=m['E']*b*ta**3/12; C=h*h*L/EI+h**3/(3*EA); F=y/C; M=F*h
    eps=M*t/2/EI; sig=M/(b*ta*ta/6); a=math.tan(math.radians(alfa)); r=math.tan(math.radians(beta)); mu=m['mu']
    return eps*100,F,F*(mu+a)/(1-mu*a),F*(mu+r)/(1-mu*r),sig
print('PROTOTIPO PETG (limite: 2.5% nel piano degli strati, 1.25% tra gli strati)')
print('linguetta CoreBoard destra: eps %.2f%% F %.1f N entra %.1f N tiene %.1f N, radice %.1f MPa'%lingua(7,1.9,11.4,10.7,2.5,.75,PETG,29,60))
print('linguetta CoreBoard sinistra: eps %.2f%% F %.1f N entra %.1f N tiene %.1f N, radice %.1f MPa'%lingua(5.8,1.9,12,10.7,2.5,.75,PETG,29,60))
print('linguetta millefori: eps %.2f%% F %.1f N entra %.1f N tiene %.1f N, radice %.1f MPa'%lingua(5,1.9,16,6.9,2.5,.75,PETG,29,60))
e=trave(6,2.6,20.5,1.3,PETG,36,89); print('lingua del fondo: eps %.2f%% F %.1f N'%e[:2])
e=trave(5,2.4,13.5,.55,PETG,0,0); print('dita del ponte: eps %.2f%% F %.1f N ciascuna, due per microfono'%e[:2])
e=trave(7.6,3,14,.25,PETG,0,0); print('gancio del disco oltre la costola: eps %.2f%% F %.1f N per gancio; coppia circa %.2f Nm'%(e[0],e[1],3*e[1]*(PETG['mu']+.9)*.044))
def gancio(w,spess,sig,off=4.0,h=2.9): Z=w*spess**2/6; return sig*Z/(off+h)
print('ganci del fondo: %.0f N ciascuno a 12 MPa tra gli strati, %.0f N in cinque'%(gancio(6,4.9,12),5*gancio(6,4.9,12)))
print('PRODUZIONE (limite usato: 2% ABS/PC-ABS ripetuto, 3% una volta)')
for n,b,t,L,y in(('dito del disco x6',8,1.25,6.9,.35),('braccio della base x5',8,2,17.5,1.3)):
    e=trave(b,t,L,y,ABS,35,0); print(n,'eps %.2f%% F %.1f N entra %.1f N'%e[:3])
print('linguetta scheda destra: eps %.2f%% F %.1f N entra %.1f N tiene %.1f N, radice %.1f MPa'%lingua(4.2,1.6,10.3,11,1.8,.75,ABS,29,60))
print('linguetta scheda sinistra: eps %.2f%% F %.1f N entra %.1f N tiene %.1f N, radice %.1f MPa'%lingua(5.8,1.6,10.3,11,1.8,.75,ABS,29,60))
e=trave(6,2.4,20.5,1.3,ABS,36,89); print('lingua del fondo: eps %.2f%% F %.1f N'%e[:2])
print('cordolo del disco, estrazione dallo stampo: %.1f%%'%(.55/47.2*100))
A=46*46-41*41.2; print('guarnizione condotto: area %.0f mm2; a 43%% di schiacciamento e 30-60 kPa: %.0f-%.0f N per camera'%(A,A*.03,A*.06))
