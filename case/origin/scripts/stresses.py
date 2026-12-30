"""stress tests: writes the test files. The snap forces are those that give the required travel."""
import json,math
from tr import rot
import os; D=os.environ.get('WHERE','/home/claude/cad-cb29/project')+'/'
def P(az,x,y,z): r=rot(az); a=r((x,y)); return [f'{a[0]:.3f} mm',f'{a[1]:.3f} mm',f'{z} mm']
def V(az,x,y,z): r=rot(az); a=r((x,y)); return [f'{a[0]:.3f} N',f'{a[1]:.3f} N',f'{z} N']
def test(n,t,body,cl,fo,tg,**k):
    json.dump(dict(title=t,format='5.0',body=body,target=tg,inputs=k.pop('inputs',[]),down=[0,0,-1],clamps=cl,forces=fo,**k),open(D+n+'.test.txt','w'),ensure_ascii=False,indent=1)
import sys
F=dict(bayonet=16,tongue=2.8,arm=3.5,finger=3.4,hook=1.8,cb=1.85)
for a in sys.argv[1:]: k,v=a.split('='); F[k]=float(v)

q=math.sqrt(.5)
PIE=[{'name':'Feet seats','faces':[[f'{x} mm',f'{y} mm','1 mm'] for x,y in((35.7084,-45.7046),(-35.7084,-45.7046),(-41.3664,34.7105),(41.3664,34.7105))]}]
CEN=[{'name':'Pulling area, at the center','faces':[['8 mm','20 mm',0]],'between':{'x':['-22 mm','22 mm'],'y':['-22 mm','22 mm']}}]
AZL=[22,58,104,256,302,338]
def dur(k): return {'loadDuration':k} if PRINT else {}
PRINT=F.pop('print',1)
f=F['bayonet']; test('hooks_bottom_p','Pull-off on the bottom','bottom_p',PIE,[{'name':f'Hook {i+1}','faces':[P(a,s_,65.5,5.4) for s_ in(2.2,-2.2)],'force':V(a,0,-f*5/6,f*5/6),'supports':False} for i,a in enumerate(AZL)],2,**dur('1 s'))
f=F['tongue']; test('tongue_bottom','Bottom tongue','bottom_p',PIE,[{'name':'Finger pushing down','spot':P(72,-1.5,62.25,2.4),'force':[0,0,f'-{f} N'],'supports':False}],1.2,**dur('5 s'))
f=F['cb']; test('tab_board','Board tab','bottom_p',PIE,[{'name':'Board going in','faces':[['31 mm','-16.7 mm','13.6 mm']],'force':[f'{f} N',0,0],'supports':False}],1.2,**dur('5 s'))
f=F['arm']; test('arm_base','Base arm','base_p',[{'name':'Upper rim','faces':[P(45,0,82.8,29.2)]}],[{'name':'Window that opens it','faces':[P(0,0,69.6,33.2)],'force':V(0,0,f,0),'supports':False}],1.2,**dur('5 s'))
f=F['finger']; test('finger_disc','Disc finger','upper_ring_p',[{'name':'Screwed crown','faces':[P(22.5,0,58.5,78.5)]}],[{'name':'Passing bead','faces':[P(22.5,0,47,80.5)],'force':V(22.5,0,-f,0),'supports':False}],1.2,**dur('5 s'))
f=F['hook']; test('hook_fabric','Fabric hook','lower_ring_p',[{'name':'Screwed flange','faces':[P(160,0,74,29.2)],'between':{'y':['-90 mm','35 mm']}}],[{'name':'Passing rim','faces':[P(45,0,81.29,38.9)],'force':V(45,0,-f,0),'supports':False}],1.2,**dur('5 s'))
