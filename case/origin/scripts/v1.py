from verifica import *
import blocks as K
q=math.sqrt(.5)
def close(names,extra):
    s=m3.Manifold()
    for n in names: s+=M(n)
    for e in extra: s+=e
    box=m3.Manifold.cube([90,140,70]).translate([-10,-65,10]); return [round(x,1) for x in sorted([k.volume()/1000 for k in (box-s).decompose()],reverse=True)[:3]]
wire=m3.Manifold.cube([6,6,6]).translate([18.5,-52,39]); tap=m3.Manifold()
for v,z in K.VC+[(0,45.5)]:
    c=m3.Manifold.cylinder(3.0,3,3,32) if v else m3.Manifold.cylinder(3.0,19.5,19.5,48)
    c=c.rotate([0,90,0]).rotate([0,0,45]); d=58 if v else 61.2
    tap+=c.translate([d*q+v*q,d*q-v*q,z])
print('volume cm3',close(['chamber_front_p','chamber_rear_p','gasket_speaker','speaker_dma45_8','cone_speaker'],[wire,tap]))
# the welded joint is closed with a 0.02 mm sheet, only for the volume calculation
if True:
    A_=K.off(K.sec,.3); B_=K.off(K.sec,2.2); cs=m3.CrossSection([A_])-m3.CrossSection([B_])
    if cs.area()<0 or cs.is_empty(): cs=m3.CrossSection([A_[::-1]])-m3.CrossSection([B_[::-1]])
    lam=m3.Manifold.extrude(cs,.04).transform(np.array([[K.tx,0,-K.mx if 0 else K.ty,K.SA[0]],[K.ty,0,-K.tx,K.SA[1]],[0,1,0,0]],float)).translate([-K.ty*.02,K.tx*.02,0])
    print('with closed joint',close(['chamber_front_p','chamber_rear_p','gasket_speaker','speaker_dma45_8','cone_speaker'],[wire,tap,lam]))
for name,fo,ba,sch,cam in (('bottom','bottom_p','base_p',['board_main_p'],M('chamber_front_p')+M('chamber_rear_p')),):
    ps=[(f'sale z={z}',lambda m,z=z:T(R(m,6.3),(0,0,z))) for z in np.arange(-32,.1,1.)]+[(f'turns {a:.1f}',lambda m,a=a:R(m,a)) for a in np.linspace(6.3,0,22)]
    path(name,{fo:M(fo)}|{s:M(s) for s in sch},{ba:M(ba),'chamber_left':cam,'chamber_right':mir(cam)},ps)
# chamber: goes up set back by 3 and slides forward
for name,cam,others,x in (('chamber',[M('chamber_front_p')+M('chamber_rear_p')],['dome_p','lower_ring_p','upper_ring_p','duct_p'],0),):
    mob={'chamber':cam[0]+(cam[1] if len(cam)>1 else m3.Manifold()),'speaker':M('speaker_dma45_8'),'gasket':M('gasket_duct')}
    ps=[(f'sale z={z}',lambda m,z=z:T(m,(-3*q,-3*q,z))) for z in np.arange(-62,.1,2.)]+[(f'forward {a}',lambda m,a=a:T(m,(-a*q,-a*q,0))) for a in (2.5,2,1.5,1,.5,0)]
    path(name,mob,{b:M(b) for b in others}|{'other chamber':mir(mob['camera'])},ps)
# lower ring goes up around the ducts
for a,c in(('lower_ring_p',['dome_p','duct_p']),):
    path(a+' sale',{a:M(a)},{x:M(x) for x in c},[(f'z={z}',lambda m,z=z:T(m,(0,0,z))) for z in np.arange(-40,.1,1.)])
path('disc',{'disc':M('disc_p')+M('board_control_p')},{'ring':M('upper_ring_p'),'dome':M('dome_p')},[(f'goes_down {z}',lambda m,z=z:T(m,(0,0,z))) for z in np.arange(20,-.1,-.5)])
for g in(90,180,270):
    v=max((collision(T(R(M('disc_p'),g),(0,0,z)),M('upper_ring_p'))[0],z) for z in(3,2,1.5)); print('disc turned by',g,v)
path('base',{'base':M('base_p')},{'ring':M('lower_ring_p'),'dome':M('dome_p'),'duct':M('duct_p')},[(f'sale {z}',lambda m,z=z:T(m,(0,0,z))) for z in np.arange(-12,.1,.5)])
