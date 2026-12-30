"""Test pieces, all taken from the real parts: they follow the changes"""
import math; from write import head,PETG,bedz,modes
from tr import write
PR='made by print(walls: 4, infill: 100, supports: false)'
def cut_out(n,t,col,da,pts,bed,z=None):
    p=', '.join(f'[{x:.3f} mm, {y:.3f} mm]' for x,y in pts)
    o=['  // Starts from the whole part, so it follows it if it changes',f'  whole = import("{da}.part")','  // Keeps only the cut-out','  sketch cutout_plan on xy {',f'    outline = polygon([{p}])','  }','  cutout = cut(cutout_plan, outside: true)']
    if z: o+=[f'  // Only the band near the joint',f'  cut = cut(above: xy({z} mm))']
    write(n+'.part',head(t,PETG,col,PR,o,bed))
def sector(a0,a1,r0,r1): 
    f=lambda r,a:(r*math.sin(math.radians(a)),r*math.cos(math.radians(a))); k=6
    return [f(r1,a0+(a1-a0)*i/k) for i in range(k+1)]+[f(r0,a1),f(r0,a0)]
G='#3f454d'
cut_out('test_dome','Dome test','#7a8088','dome_p',sector(68,117,60,92),bedz(47,1),47)
cut_out('test_lower_ring','Lower ring test','#363a40','lower_ring_p',sector(68,117,54,92),bedz(29.2,-1))
cut_out('test_base','Base test',G,'base_p',sector(83,115,58,95),bedz(0,-1))
cut_out('test_bottom','Bottom test',G,'bottom_p',[(17,-37),(74,-37),(74,-2),(17,-2)],bedz(0,-1))
cut_out('test_upper_ring','Upper ring test','#363a40','upper_ring_p',sector(-1,33,40,66),bedz(73.1,-1))
cut_out('test_disc','Disc test','#f1f0ec','disc_p',sector(8,36,36,52),bedz(88.5,1))
cut_out('test_microphone','Microphone test','#f1f0ec','disc_p',[(-15,17),(15,17),(15,46),(-15,46)],bedz(88.5,1))
# chamber joint: two half boxes with the same groove and the same tongue
def joint(n,t,masc):
    L=44; R=lambda d:f'rect({L-2*d:.3f} mm, {L-2*d:.3f} mm, corner: {max(.1,2-d):.3f} mm)'
    o=['  // 2.5 wall and joint as in the chamber','  sketch bottom_plan on xy {',f'    outline = {R(0)}','  }','  case = extrude(bottom_plan, 10 mm)','  sketch void_plan on xy(10 mm) {',f'    outline = {R(2.5)}','  }','  void = cut(void_plan, depth: 7.5 mm)']
    if masc: o+=['  sketch tab_plan on xy(10 mm) {',f'    outer = {R(.88)}',f'    inside = {R(1.62)}','    crown = outer - inside','  }','  tab = extrude(tab_plan, 0.36 mm, draft: 42 deg)','  // Hole for blowing with a thin tube','  tube = hole(case.bottom, at: [0, 0], d: 4 mm)']
    else: o+=['  sketch groove_plan on xy(10 mm) {',f'    outer = {R(.80)}',f'    inside = {R(1.70)}','    crown = outer - inside','  }','  groove = cut(groove_plan, depth: 0.6 mm)']
    write(n+'.part',head(t,PETG,'#cdd0d4',PR,o,bedz(0,-1)))
joint('test_joint_tab','Joint test, tongue',1); joint('test_joint_groove','Joint test, groove',0)
# duct gasket: 3 mm foam squeezed to 1.7 between two frames
F=[(x,y) for x in(-27,27) for y in(-14,14)]; holes=', '.join(f'[{x} mm, {y} mm]' for x,y in F)
o=['  // Same frame as the mouth of the duct: outside 46 x 46, inside 41 x 41.2, 2.5 wide','  sketch plate_plan on xy {','    outer = rect(46 mm, 46 mm)',f'    ears = repeat(circle(d: 9 mm), at: [{holes}])','    bridges = rect(54 mm, 9 mm, center: [0, 14 mm]) + rect(54 mm, 9 mm, center: [0, -14 mm])','    section = outer + ears + bridges','  }','  plate = extrude(plate_plan, 3 mm)']
A=o+['  sketch frame_plan on xy(3 mm) {','    outer = rect(46 mm, 46 mm)','    inside = rect(41 mm, 41.2 mm)','    section = outer - inside','  }','  frame = extrude(frame_plan, 4 mm)','  // Stops: the 3 mm foam squeezes to 1.7','  sketch stops_plan on xy(3 mm) {',f'    outline = repeat(circle(d: 9 mm), at: [{holes}])','  }','  stops = extrude(stops_plan, 5.7 mm)','  sketch holes_plan on xy {',f'    holes = repeat(circle(d: 2.6 mm), at: [{holes}])','    tube = circle(d: 4 mm)','    section = holes + tube','  }','  // Four holes for the 3 x 10 screws of the speakers and one in the center for blowing','  holes = cut(holes_plan)']
B=o+['  sketch holes_plan on xy {',f'    outline = repeat(circle(d: 3.4 mm), at: [{holes}])','  }','  holes = cut(holes_plan)']
write('test_seal_a.part',head('Tightness test, frame',PETG,'#7a8088',PR,A,bedz(0,-1))); write('test_seal_b.part',head('Tightness test, lid',PETG,'#e08a45',PR,B,bedz(0,-1)))
