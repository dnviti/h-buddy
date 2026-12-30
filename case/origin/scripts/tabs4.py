import json
D='/home/claude/cad-cb29/project/'; q=.70710678
v=json.load(open('/home/claude/project-bak-579a/build_it.tab.txt')); B={b['title']:b for b in v['before']}
def A(add,on,frm,**k): return {'add':add,'on':on,'from':frm,**k}
UP=lambda on,up:{'on':on,'up':up}
SC={'by':'screw','with':'hex_key'}; SN={'by':'snap'}
def S(t,n,*m,**k): return {'title':t,'note':n,**({'moves':list(m)} if m else {}),**k}
def cam(s,i):
    x=1 if s=='left' else -1; d=[x*q,q,0]
    return A(f'gasket_speaker[{i}]',f'chamber_front_{s}',d),A([f'speaker_dma45_8[{i}]',f'cone_speaker[{i}]'],f'chamber_front_{s}',d),A(f'screw_v5_{s}',f'chamber_front_{s}',d,**SC)
st=[
S('Clean the printed parts','Remove the brim from the dome.\nRemove the supports: they are only outside, under the two ducts and under the wing of the two front shells.\nRun a 1.9 drill bit by hand through the holes of the 2.2 screws, 2.6 in those of the 3 and 1.8 in those of the 2: they only need cleaning.\nMoulded parts: skip this step.',show=['dome_p','duct_left','duct_right','chamber_front_left','chamber_front_right']),
S('Fit light and button in the disc','Disc face down on a cloth.\nFirst the light ring, then the button: it must move freely.',UP('disc_p','-z'),A('light_ring_p','disc_p','-z'),A('button_p','light_ring_p','-z')),
S('Dress the four caps','Fabric centered and taut, edge folded underneath.\nFit them into the four seats in a cross of the disc.',*[A(f'fabric_microphone_p[{i}]',f'cap_p[{i}]','+z') for i in range(4)],A([f'cap_p[{i}]' for i in range(4)],'disc_p','-z')),
S('Screw on the control board: 4 screws','One holed foam in the circle of each cap, hole on hole.\nBoard with the smooth face towards the disc. No glue or compressed air may enter the microphone holes.\n2 × 6 screws crosswise, without forcing: they press the four microphones.\nPress the button 20 times: it must always click and return.',A('gasket_microphone_p','cap_p[0]','-z'),A('board_control_p','disc_p','-z'),A('screw_v3','board_control_p','-z',**SC)),
S('Prepare the speaker cables','One two-wire cable per speaker, with the 2-pin JST-PH connector on the board side, about 15 cm long.\nSolder the wires to the speaker and mark the plus.',show=['speaker_dma45_8[0]','speaker_dma45_8[1]']),
S('Fit the left speaker','Foam, speaker and four 3 × 10 screws, crosswise and without forcing: the screw cuts its thread.\nThe holes are blind, do not drill them further.',UP('chamber_front_left','+z'),*cam('left',0)),
S('Fit the right speaker','Like the left one.',*cam('right',1)),
S('Glue the chamber shells','Glue vapours are harmful: ventilate and wear gloves. Acetone catches fire: no flames or sparks.\nPut 1.5-2 g of wadding away from the cone and pass the cable through the rear hole.\nPETG: sand the joint and use two-part epoxy. ASA: epoxy, or ASA dissolved in acetone.\nFill the groove with a continuous bead, close, keep it pressed with tape until hard.\nMoulded parts: here they are ultrasonically welded.',A('chamber_rear_left','chamber_front_left','-y',glue=True),A('chamber_rear_right','chamber_front_right','-y',glue=True)),
S('Close the holes and test tightness','Glue the grommets and fill around the cable with silicone. Let it dry.\nPress the cone gently and straight: it must come back slowly. If it springs back, look for the leak with soapy water along the joint, with the speaker dry.\nThen glue the two 3 mm foam frames on the edge of the speakers.',A('grommet_left','chamber_rear_left','-y',glue=True),A('grommet_right','chamber_rear_right','-y',glue=True),A('gasket_duct[0]','speaker_dma45_8[0]',[q,q,0]),A('gasket_duct[1]','speaker_dma45_8[1]',[-q,q,0])),
S('Set the upper ring into the dome','Put it in now, from below: later it no longer passes.\nFor the listener, the pin is at the front right. Do not screw it yet.',UP('dome_p','-z'),A('upper_ring_p','dome_p','-z')),
S('Spread the fabric on the dome','Blue line on the crest.\nTake the edge of the hole into the mouth and underneath, between dome and ring.',UP('dome_p','+z'),A('fabric_dome','dome_p','+z')),
S('Lock the mouth: 8 screws','2.2 × 10 screws, first all set in place, then tightened crosswise.\nStop when the ring touches: in plastic the thread strips if you insist.',UP('dome_p','-z'),A('screw_v2','upper_ring_p','-z',**SC)),
S('Glue the two ducts','3 mm adhesive foam on the curved edge, then the duct against the dome, centered on the grille holes.\nThe foam must touch all around: the sound passes there.',A('gasket_grille_left','duct_left',[q,q,0]),A('duct_left','dome_p','-z',glue=True),A('gasket_grille_right','duct_right',[-q,q,0]),A('duct_right','dome_p','-z',glue=True)),
S('Pull the fabric onto the rim','Pull from the eight notches, in opposite pairs.\nThe red line reaches the lower rim. No folds, even weave.',show=['fabric_dome'],do={'tool':'hand','on':'fabric_dome'}),
S('Screw on the lower ring: 8 screws','The two wide notches go to the front, around the ducts.\nThe two spring hooks snap under the grilles and hold the fabric there.\nThen eight 2.2 × 10 screws, crosswise, one turn at a time. If the fabric makes a fold, loosen and stretch again.',A('lower_ring_p','dome_p','-z',**SN),A('screw_v1','lower_ring_p','-z',**SC)),
S('Fit the left chamber','Foam washers on the ears. Take it up keeping it set back 3 mm, towards the center, then push it forward against the duct.\nThe holes line up only with the foam squeezed. First the top screw, 2.2 × 8, going through the mouth.',UP('dome_p','-z'),A(['washer_ear[0]','washer_ear[1]'],'chamber_front_left','+z'),A('chamber_front_left','lower_ring_p','-z'),A('screw_v4b','upper_ring_p','+z',**SC)),
S('Fit the right chamber','Like the left one. Then the four lower screws, 2.2 × 10.\nLook from the grille with a light: no light must pass between foam and speaker.',A(['washer_ear[2]','washer_ear[3]'],'chamber_front_right','+z'),A('chamber_front_right','lower_ring_p','-z'),A('screw_v4c','upper_ring_p','+z',**SC),A('screw_v4','lower_ring_p','-z',**SC)),
S('Press the disc until it clicks','First plug in the ribbon cable and let it down behind the chambers.\nThe pin enters the guide: there is only one way round. Then press on the edge until the six tabs click.\nTo reopen it, from below, push the tabs towards the center.',UP('dome_p','+z'),A('cable_plate_p','disc_p','-z'),A('disc_p','upper_ring_p','+z',**SN)),
S('Press the base until it clicks','The USB-C recess goes to the back, opposite the speakers.\n0.5 mm felt strip between base and ring, against buzzing.\nFive arms enter the windows of the ring and snap.',UP('dome_p','-z'),A('base_p','lower_ring_p','-z',**SN)),
S('Hook the board to the bottom','Back edge under the two lips, holes on the four pegs, then press at the front until the two tabs click.\nNo metal screws: they would disturb the antenna.\nGlue the two foam dots on the high supports.',UP('bottom_p','+z'),A('board_main_p','bottom_p','+z',**SN),A('foam_rest','bottom_p','+z')),
S('Connect the cables and test everything','Ribbon cable on J2, speakers on J4 and J5, plus to plus.\nPower from USB-C and test microphones, button, light and speakers before closing. Then unplug the power.',show=['board_main_p']),
S('Close the bottom by turning it','Set it on turned by about 6 degrees, press it flush and turn it until the tongue clicks.\nTo reopen it pull the tongue down with a flat screwdriver in the slot and turn the other way.\nFirst check that no cable is crushed.',UP('dome_p','-z'),A('bottom_p','base_p','-z',**SN)),
S('Glue the four feet','Clean the seats and press for a few seconds.',A('foot_adhesive','bottom_p','-z',glue=True)),
S('Plug in the USB-C plug','In the recess at the back. It must go all the way in without forcing.\nAt the first listen raise the volume a little at a time: if it buzzes, look for a loose screw or a foam that does not touch.\nAfter two hours of music check that the plastic is not hot or soft.',UP('dome_p','+z'),A('cable_usb_c','base_p','-y'))]
def ren(t,**k): b=json.loads(json.dumps(B[t])); b.update(k); return b
pr={'tool':'printer_3d','scrap':['72 mm','19 mm','8 mm','#7a8088']}
before=[
ren('Measure fabric, inserts and microphone',title='Measure fabric and components',note='With the caliper, before printing.\nFabric: 0.6 mm, allowed from 0.45 to 0.8.\nSpeaker: flange 3 mm, depth 26.1 mm.\nOvermould of the USB-C plug: at most 13.6 × 8 mm.\nIf a measure is different, stop: the parts that use it must be redone.'),
{'title':'Print the test pieces first','note':'These are the files starting with test_.\n0.4 nozzle, 0.2 layers, 4 walls, 100% infill, without supports, same filament as the real parts.','do':pr},
{'title':'Test fabric and screws','note':'Wrap the fabric on the rim of test_dome and screw on test_lower_ring with two 2.2 × 10 screws.\nThe ring must reach the stop. Pull hard: the fabric must not slip or tear.\nThe ribs of the dome must not split.'},
{'title':'Test the snaps','note':'test_base into test_lower_ring: the arm goes in and snaps.\ntest_bottom under test_base: the hook turns and pulls flush.\ntest_disc into test_upper_ring: the tab snaps.\nAssemble and take apart ten times. If a part cracks or does not hold, change filament or temperature first.'},
{'title':'Test the microphone seat','note':'Dress a cap and fit it into test_mic: fabric taut and without folds, flush within 0.2 mm.'},
{'title':'Test glue and tightness','note':'Gloves and air: glue vapours are harmful.\nGlue test_joint_tongue and test_joint_groove as you would with the chamber.\nPut the 3 mm foam between test_seal_a and test_seal_b and close with four 3 × 10 screws.\nImmerse and blow gently through the hole with a thin tube: no bubbles.'},
B['Mark and cut the large fabric'],
ren('Cut the microphone fabric',note='Four Ø38 circles.\nThe center is the part that stays visible: keep it clean.'),
ren('Cut the foam gaskets',note='Microphones: 4 discs of 2 mm, Ø6.4 with Ø2.5 hole.\nSpeakers: 2 squares of 2 mm, 46 × 46, Ø40.5 hole, four Ø3.6 holes at 35.5 spacing.\nSupports: 2 discs of 2 mm, Ø9.\nSpeaker frames: 2 of 3 mm, outside 46 × 46, inside 41 × 41.\nCurved edge of the ducts: 3 mm strips, 2.5 wide.\nEars: 4 rings of 1.5 mm, Ø8 with Ø5.2 hole.')]
k=.8878971 # 19/21.4
import re
sc=lambda a:[f'{float(x.split()[0])*k:.2f} mm' if i<2 else x for i,x in enumerate(a)]
d=before[7]['do']; d=d if isinstance(d,list) else [d]
for x in d:
    if 'along' in x: x['along']=[sc(p) for p in x['along']]
F=lambda n,p,mat='material = PETG or ASA':{'name':n,'parts':[x+'.part' for x in p],'note':'About {parts.mass as mass}, for: {parts}','inputs':[mat]}
buy=[F('Filament {material} gray',['dome_p','cap_p']),F('Filament {material} dark',['lower_ring_p','upper_ring_p','base_p','bottom_p']),F('Filament {material} white',['disc_p','button_p']),F('Filament {material} natural o translucent',['light_ring_p'],'material = PETG'),F('{material} filament of any color',['chamber_front_p','chamber_rear_p','duct_p']),
{'name':'Piece of 4-way stretch mesh, 40 × 30 cm','note':'About 0.6 mm thick, it must stretch at least 50%. Get twice as much for the tests.','count':1},
{'name':'Sheets of closed-cell adhesive foam, 1.5, 2 and 3 mm','note':'The cells must be closed, otherwise air passes.','count':1},
{'name':'Two-part epoxy glue, 25 ml','note':'For the chamber joint. Slow: closing takes a few minutes. For ASA parts, ASA dissolved in acetone is end too.','count':1},
{'name':'Neutral silicone','note':'Closes the cable hole in the two chambers.'},
{'name':'Two-wire cable and 2 JST-PH 2-pin connectors','note':'About 40 cm in all, for the two speakers.'},
{'name':'Spare thread-forming screws','note':'About ten per size: the test pieces need them too.'},
{'name':'Polyester wadding and 0.5 mm felt strip','note':'Wadding: 1.5-2 g per chamber. Felt: between base and ring, against buzzing.'}]
t={'title':'Build it','about':'Print the parts, order the two boards and assemble everything','show':'build','format':'4.163','buy':buy,'tools':['3D printer, bed at least 180 × 180 mm','Caliper','SolderingIron','1.5 mm hex key, shank at least 60 mm','Key a hex 2 mm','1.8, 1.9 and 2.6 mm drill bits','Sharp scissors','CraftKnife','120 grit sandpaper','Paper tape','Gloves','Compass or paper template','Tweezers','Red and blue marker, washable'],
 'before':before,'steps':st,'flexible':['fabric_dome']+[f'fabric_microphone_p[{i}]' for i in range(4)]+['board_main_p']}
json.dump(t,open(D+'build_it.tab.txt','w'),ensure_ascii=False,indent=1)
json.dump({"name":"Bambu A1, P1 or X1","bed":["256 mm","256 mm","250 mm"]},open('/tmp/printer.txt','w'))
d=json.load(open(D+'design.json')); d['suggest']=[{"title":"Try it","about":"Press the button and watch the light"},{"title":"Build it","about":"Print, glue and assemble in order"},{"title":"Stability test","about":"Does it stand a sideways push on the table?"}]; json.dump(d,open(D+'design.json','w'),ensure_ascii=False)
json.dump({"title":"Printable and mouldable","reason":"The disc tabs were too short and the bottom too weak for 3D printing."},open(D+'change.json','w'),ensure_ascii=False)
