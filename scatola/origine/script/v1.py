from verifica import *
import blocchi as K
q=math.sqrt(.5)
def chiudi(nomi,extra):
    s=m3.Manifold()
    for n in nomi: s+=M(n)
    for e in extra: s+=e
    box=m3.Manifold.cube([90,140,70]).translate([-10,-65,10]); return [round(x,1) for x in sorted([k.volume()/1000 for k in (box-s).decompose()],reverse=True)[:3]]
filo=m3.Manifold.cube([6,6,6]).translate([18.5,-52,39]); tap=m3.Manifold()
for v,z in K.VC+[(0,45.5)]:
    c=m3.Manifold.cylinder(3.0,3,3,32) if v else m3.Manifold.cylinder(3.0,19.5,19.5,48)
    c=c.rotate([0,90,0]).rotate([0,0,45]); d=58 if v else 61.2
    tap+=c.translate([d*q+v*q,d*q-v*q,z])
print('volume cm3',chiudi(['camera_davanti_p','camera_dietro_p','guarnizione_cassa','cassa_dma45_8','membrana_cassa'],[filo,tap]))
# la giunzione saldata si chiude con una lamina di 0.02 mm, solo per il calcolo del volume
if True:
    A_=K.off(K.sec,.3); B_=K.off(K.sec,2.2); cs=m3.CrossSection([A_])-m3.CrossSection([B_])
    if cs.area()<0 or cs.is_empty(): cs=m3.CrossSection([A_[::-1]])-m3.CrossSection([B_[::-1]])
    lam=m3.Manifold.extrude(cs,.04).transform(np.array([[K.tx,0,-K.mx if 0 else K.ty,K.SA[0]],[K.ty,0,-K.tx,K.SA[1]],[0,1,0,0]],float)).translate([-K.ty*.02,K.tx*.02,0])
    print('con giunto chiuso',chiudi(['camera_davanti_p','camera_dietro_p','guarnizione_cassa','cassa_dma45_8','membrana_cassa'],[filo,tap,lam]))
for nome,fo,ba,sch,cam in (('fondo','fondo_p','base_p',['scheda_principale_p'],M('camera_davanti_p')+M('camera_dietro_p')),):
    ps=[(f'sale z={z}',lambda m,z=z:T(R(m,6.3),(0,0,z))) for z in np.arange(-32,.1,1.)]+[(f'gira {a:.1f}',lambda m,a=a:R(m,a)) for a in np.linspace(6.3,0,22)]
    percorso(nome,{fo:M(fo)}|{s:M(s) for s in sch},{ba:M(ba),'camera_sx':cam,'camera_dx':mir(cam)},ps)
# camera: sale arretrata di 3 e scorre in avanti
for nome,cam,altri,x in (('camera',[M('camera_davanti_p')+M('camera_dietro_p')],['cupola_p','anello_basso_p','anello_alto_p','condotto_p'],0),):
    mob={'camera':cam[0]+(cam[1] if len(cam)>1 else m3.Manifold()),'cassa':M('cassa_dma45_8'),'guarnizione':M('guarnizione_condotto')}
    ps=[(f'sale z={z}',lambda m,z=z:T(m,(-3*q,-3*q,z))) for z in np.arange(-62,.1,2.)]+[(f'avanti {a}',lambda m,a=a:T(m,(-a*q,-a*q,0))) for a in (2.5,2,1.5,1,.5,0)]
    percorso(nome,mob,{b:M(b) for b in altri}|{'altra camera':mir(mob['camera'])},ps)
# anello basso sale attorno ai condotti
for a,c in(('anello_basso_p',['cupola_p','condotto_p']),):
    percorso(a+' sale',{a:M(a)},{x:M(x) for x in c},[(f'z={z}',lambda m,z=z:T(m,(0,0,z))) for z in np.arange(-40,.1,1.)])
percorso('disco',{'disco':M('disco_p')+M('scheda_comandi_p')},{'anello':M('anello_alto_p'),'cupola':M('cupola_p')},[(f'scende {z}',lambda m,z=z:T(m,(0,0,z))) for z in np.arange(20,-.1,-.5)])
for g in(90,180,270):
    v=max((urto(T(R(M('disco_p'),g),(0,0,z)),M('anello_alto_p'))[0],z) for z in(3,2,1.5)); print('disco girato di',g,v)
percorso('base',{'base':M('base_p')},{'anello':M('anello_basso_p'),'cupola':M('cupola_p'),'condotto':M('condotto_p')},[(f'sale {z}',lambda m,z=z:T(m,(0,0,z))) for z in np.arange(-12,.1,.5)])
