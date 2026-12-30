import json
D='/home/claude/cad-cb29/project/'
t=json.load(open('/home/claude/project-prima-h2/build_it.tab.txt')); q=.70710678
PR='prototype.'
def n(x): return [n(i) for i in x] if isinstance(x,list) else (PX+x if x else x)
def A(add,on,frm,**k): return {'add':n(add),'on':n(on),'from':frm,**k}
UP=lambda on,up:{'on':n(on),'up':up}
IN=dict(by='press'); IN['with']='soldering_iron'; SC=dict(by='screw'); SC['with']='hex_key'
def S(title,note,*m,**k): return {'title':title,**({'note':note} if note else {}),**({'moves':list(m)} if m else {}),**k}
PX=PR
st=[
S('Inserts in the dome: 16','The soldering iron burns and PETG fumes: ventilate and keep your fingers away from the tip.\nAt 220-230 °C, straight and flush, never protruding.\nEight on the columns, eight around the mouth.',UP('dome','-z'),A('insert_v1','dome','-z',**IN),A('insert_v2','dome','-z',**IN)),
S('Inserts in the disc: 4','Only for the control bridge. The microphone brackets have pegs, the disc has three hooks: no inserts there.',A('insert_v3','disc','-z',**IN)),
S('Inserts in the lower ring: 7','Four for the chambers, three for the base, all from the flat face.',A('insert_v6','lower_ring','-z',**IN),A('insert_v7','lower_ring','-z',**IN)),
S('Inserts in the two chambers: 18','For each chamber: four M2 at the back, one M2 at the top, four M3 at the front around the speaker hole.\nThe holes are blind: do not drill them further, the chamber must stay tight.',
  A('insert_v4','chamber_left','-y',**IN),A('insert_v6b','chamber_left','+z',**IN),A('insert_v8_left','chamber_left',[q,q,0],**IN),A('insert_v5','chamber_right','-y',**IN),A('insert_v6c','chamber_right','+z',**IN),A('insert_v8_right','chamber_right',[-q,q,0],**IN)),
S('Dress the four caps','Fabric centered and taut on the cone, edge folded underneath.',UP('disc','-z'),*[A(f'fabric_microphone[{i}]',f'mic_cap[{i}]','+z') for i in range(4)]),
S('Fit the caps into the disc','From behind, into the four seats in a cross.\nThe small sound hole goes towards the edge of the disc.',A([f'mic_cap[{i}]' for i in range(4)],'disc','-z')),
S('Put in foam and microphone','Holed foam on the face without the chip, hole on hole.\nSlide the strip into the pocket, foam towards the fabric.\nNo needles, glue or compressed air may enter the microphone hole.',A('gasket_microphone','mic_cap[0]','-z'),A('microphone_im72','gasket_microphone[0]','-z')),
S('Cover the microphones and fold the tails','Full foam on top of each microphone.\nFold the strip towards you at least 1 mm beyond the solder joints, never on them.',A('foam_rear_microphone','microphone_im72[0]','-z')),
S('Set down the four brackets','No screws: the two pegs go into the holes of the small columns.\nFlat side towards the center of the disc, tail and wires out of the slot.\nFor now they only rest there: the bridge holds them.',A([f'bracket_mic[{i}]' for i in range(4)],'disc','-z')),
S('Fit light ring and button','First the ring, with the LED notch towards the front microphone (M3).\nThen the button: it must move freely.',A('light_ring','disc','-z'),A('button','light_ring','-z')),
S('Screw on the control bridge: 4 screws','Put in the small board, then the bridge: its eight fingers press the brackets.\nCheck that every finger rests on its bracket, then tighten crosswise.\nPress the button 20 times: it must always click and return.',A('small_board_control','light_ring','-z'),A('bridge_control','disc','-z'),A('screw_v3','bridge_control','-z',**SC)),
S('Test the microphones, then seal','First check that the four microphones work: after the silicone it is hard to take them apart.\nThen close every slot around the wires. Let it dry.',show=n([f'bracket_mic[{i}]' for i in range(4)])),
S('Set the upper ring into the dome','Put it in now, from below: later it no longer passes.\nThe pin points up: as seen by the listener, it is at the front right.\nDo not screw it yet.',UP('dome','-z'),A('upper_ring','dome','-z')),
S('Spread the fabric on the dome','Blue line on the crest.\nTake the edge of the hole into the mouth and underneath, between dome and ring.',UP('dome','+z'),A('fabric_dome','dome','+z')),
S('Lock the mouth: 8 screws','First all set in place, then tightened crosswise.',UP('dome','-z'),A('screw_v2','upper_ring','-z',**SC)),
S('Pull the fabric onto the rim','Pull from the eight notches, in opposite pairs.\nThe red line reaches the lower rim.\nNo folds, even weave.',show=n(['fabric_dome']),do={'tool':'hand','on':PR+'fabric_dome'}),
S('Screw on the lower ring: 8 screws','The two wide notches go to the front, around the ducts of the speakers.\nCrosswise, one turn at a time, until they stop on the columns.\nIf the fabric makes a fold, loosen and stretch again.',A('lower_ring','dome','-z'),A('screw_v1','lower_ring','-z',**SC)),
S('Solder the cables to the speakers','One two-wire cable per speaker, long enough to reach the small main board.\nMark the plus wire. Pass it into the chamber and out at the back.',show=n(['speaker_dma45_8[0]','speaker_dma45_8[1]'])),
S('Fit the left speaker','Foam, speaker and four M3 screws crosswise.\nThen glue the foam frame on the edge of the flange: it is the one that closes the duct.',UP('chamber_left','+z'),A('gasket_speaker[0]','chamber_left',[q,q,0]),A(['speaker_dma45_8[0]','cone_speaker[0]'],'chamber_left',[q,q,0]),A('screw_v8_left','chamber_left',[q,q,0],**SC),A('gasket_duct[0]','speaker_dma45_8[0]',[q,q,0])),
S('Fit the right speaker','Like the left one.',A('gasket_speaker[1]','chamber_right',[-q,q,0]),A(['speaker_dma45_8[1]','cone_speaker[1]'],'chamber_right',[-q,q,0]),A('screw_v8_right','chamber_right',[-q,q,0],**SC),A('gasket_duct[1]','speaker_dma45_8[1]',[-q,q,0])),
S('Close the two chambers: 8 screws','Put 1.5-2 g of polyester wadding in each chamber, away from the cone.\nPass the cable through the hole of the lid, tighten until the stops touch the frame, then fill the well with silicone.\nWhen dry, press each cone gently: it must come back slowly. If it springs back, there is a leak.',
  A('gasket_lid_left','chamber_left','-y'),A('lid_left','chamber_left','-y'),A('screw_v4','lid_left','-y',**SC),A('gasket_lid_right','chamber_right','-y'),A('lid_right','chamber_right','-y'),A('screw_v5','lid_right','-y',**SC)),
S('Fit the left chamber','Foam washers on the ears. Take it up keeping it set back 3 mm, towards the center.\nAt the top push it forward against the duct: the foam squeezes from 3 to 1.7 mm.\nThe holes line up only with the foam squeezed: screw the top one first, from the mouth, then the two underneath.',UP('dome','-z'),A(['washer_ear[0]','washer_ear[1]'],'chamber_left','+z'),A('chamber_left','lower_ring','-z'),A('screw_v6b','upper_ring','+z',**SC),A(['screw_v6[0]','screw_v6[1]'],'chamber_left','-z',**SC)),
S('Fit the right chamber','Like the left one. Look from the grille with a light: no light must pass between foam and speaker.',A(['washer_ear[2]','washer_ear[3]'],'chamber_right','+z'),A('chamber_right','lower_ring','-z'),A('screw_v6c','upper_ring','+z',**SC),A(['screw_v6[2]','screw_v6[3]'],'chamber_right','-z',**SC)),
S('Lower the disc and turn it','Pass the wires behind the chambers.\nFront microphone turned 13 degrees counterclockwise, seen from above: the disc goes down flush.\nIf it stays raised it is the wrong way round. Then turn it clockwise until it clicks: M3 is at the front, between the grilles.',UP('dome','+z'),A('disc','upper_ring','+z')),
S('Screw on the base: 3 screws','The USB-C recess goes to the back, opposite the speakers.\nA 0.5 mm felt strip between base and ring removes buzzing.',UP('dome','-z'),A('base','lower_ring','-z'),A('screw_v7','base','-z',**SC)),
S('Hook the CoreBoard to the bottom','At the back, USB-C sockets towards the recess. Back edge under the two lips, holes on the four pegs, then press at the front until the two tabs click.\nTo remove it open the tabs with a fingernail. Never metal screws in the hole next to the antenna.',UP('bottom','+z'),A('coreboard','bottom','+z')),
S('Hook the small main board','At the front, H1 towards the CoreBoard: first under the two lips, then press at the front until the two tabs click.\nGlue the two foam dots on the high supports.',A('perfboard','bottom','+z'),A('foam_rest','bottom','+z')),
S('Connect the cables and test everything','Ribbon cable from J2 to H1, folded away from the antenna.\nConnect microphones, button and light, speakers.\nPower up and test everything before closing. Then unplug the power.',show=n(['perfboard','coreboard'])),
S('Close the bottom by turning it','No screws. Set the bottom on turned by about 6 degrees, with the notch of the rim over the corner of the CoreBoard.\nPress it flush and turn it until the tab clicks.\nTo reopen it pull the tab down with a flat screwdriver in the slot and turn the other way.\nFirst check that no cable is crushed.',UP('dome','-z'),A('bottom','base','-z')),
S('Glue the four feet','Clean the seats and press for a few seconds.',A('foot_adhesive','bottom','-z',glue=True)),
S('Plug in the USB-C plug','In the recess, left socket seen from behind (UART). It must go all the way in without forcing.\nAt maximum volume it must neither vibrate nor move.',UP('dome','+z'),A('cable_usb_c','base','-y'))]
PX=''
def Z(t_,*a,**k): return S('Production: '+t_,*a,**k)
st+=[
Z('button, light and caps','Concept to be reviewed with the mould maker: no mould has been made.\nDisc upside down: light ring, button, then the four caps already dressed in fabric.',UP('disc_p','-z'),A('light_ring_p','disc_p','-z'),A('button_p','light_ring_p','-z'),*[A(f'fabric_microphone_p[{i}]',f'cap_p[{i}]','+z') for i in range(4)],A([f'cap_p[{i}]' for i in range(4)],'disc_p','-z')),
Z('control board, 4 screws','Holed foam in the circle of each cap, then the board with the smooth face towards the disc.\nFour 2 × 6 thread-forming screws crosswise: they press the four microphones.',A('gasket_microphone_p','cap_p[0]','-z'),A('board_control_p','disc_p','-z'),A('screw_v3','board_control_p','-z',**SC)),
Z('weld the chamber shells','Speakers and cables are fitted on the front shell before welding.\nUltrasonic welding on the bead, perpendicular to the joint plane, then a tightness test of each chamber.',UP('chamber_front_left','+z'),
  A('gasket_speaker[0]','chamber_front_left',[q,q,0]),A(['speaker_dma45_8[0]','cone_speaker[0]'],'chamber_front_left',[q,q,0]),A('screw_v5_left','chamber_front_left',[q,q,0],**SC),A('chamber_rear_left','chamber_front_left','-y'),A('grommet_left','chamber_rear_left','-y'),A('gasket_duct[0]','speaker_dma45_8[0]',[q,q,0]),
  A('gasket_speaker[1]','chamber_front_right',[-q,q,0]),A(['speaker_dma45_8[1]','cone_speaker[1]'],'chamber_front_right',[-q,q,0]),A('screw_v5_right','chamber_front_right',[-q,q,0],**SC),A('chamber_rear_right','chamber_front_right','-y'),A('grommet_right','chamber_rear_right','-y'),A('gasket_duct[1]','speaker_dma45_8[1]',[-q,q,0])),
Z('fabric and upper ring, 8 screws','2.2 × 10 thread-forming screws in the grooves between the ribs: no inserts.',UP('dome_p','-z'),A('upper_ring_p','dome_p','-z'),A('fabric_dome','dome_p','+z'),A('screw_v2','upper_ring_p','-z',**SC)),
Z('ducts and lower ring','The adhesive foam glues each duct to the dome, around the grille.\nThen the lower ring: two spring hooks snap under the grilles and hold the fabric at the front, then eight screws crosswise.',A('gasket_grille_left','duct_left',[q,q,0]),A('duct_left','dome_p',[-q,-q,0]),A('gasket_grille_right','duct_right',[-q,q,0]),A('duct_right','dome_p',[q,-q,0]),A('lower_ring_p','dome_p','-z'),A('screw_v1','lower_ring_p','-z',**SC)),
Z('chambers, 3 screws each','They go up set back by 3 mm, then forward against the duct: a jig keeps them pressed while screwing.\nThe top screw is 2.2 × 8, the others 10: it rests on the closed bottom of the slot and the chamber does not move back.',A('washer_ear','chamber_front_left','+z'),A(['chamber_front_left','chamber_rear_left'],'lower_ring_p','-z') if 0 else UP('dome_p','-z'),A('screw_v4','lower_ring_p','-z',**SC),A('screw_v4b','upper_ring_p','+z',**SC),A('screw_v4c','upper_ring_p','+z',**SC)),
Z('disc a snap','Ribbon cable already plugged in. Microphone at the front, the pin enters the guide: then press until the six fingers click.',UP('dome_p','+z'),A('cable_plate_p','disc_p','-z'),A('disc_p','upper_ring_p','+z')),
Z('base a snap','Five arms pass into the windows of the ring and snap. It is reopened from below, pushing them outwards.',UP('dome_p','-z'),A('base_p','lower_ring_p','-z')),
Z('main board snapped in','Back edge under the lips, four pegs, two tabs. No metal screw near the antenna.',UP('bottom_p','+z'),A('board_main_p','bottom_p','+z'),A('foam_rest','bottom_p','+z')),
Z('connect and close the bottom','Ribbon cable and speakers on the connectors, then the bottom: 6 degrees, flush, turn until it clicks.\nFeet and final test.',UP('dome_p','-z'),A('bottom_p','base_p','-z'),A('foot_adhesive','bottom_p','-z',glue=True),A('cable_usb_c','base_p','-y'))]
t['steps']=st
t['about']='Prototype step by step, then the assembly of the injection moulded version'
mv=lambda p:{'inputs':['material = PETG'],'note':'About {parts.mass as mass}, for: {parts}','parts':p}
t['buy'][4]['parts']=['chamber_left.part','lid_left.part','bracket_mic.part','bridge_control.part']
for b in t['buy']:
    if b['name'].startswith('Sheet of foam'): b['name']='Sheets of closed-cell adhesive foam, 1.5, 2 and 3 mm'; b['note']='2 mm: microphones, speakers, lids and supports. 3 mm: the two frames in front of the speakers. 1.5 mm: the ear washers. The cells must be closed, otherwise air passes.'
    if b['name'].startswith('Silicone'): b['note']='Closes the cable hole in the two chambers and the slots of the four microphone brackets.'
t['buy'].append({'name':'Polyester wadding and 0.5 mm felt strip','note':'Wadding: 1.5-2 g per chamber. Felt: between base and ring, against buzzing.'})
t['flexible']=['prototype.'+x for x in ['fabric_dome']+[f'fabric_microphone[{i}]' for i in range(4)]+[f'microphone_im72[{i}]' for i in range(4)]+['coreboard','perfboard','bracket_mic[0]','bracket_mic[1]','bracket_mic[2]','bracket_mic[3]']]+['fabric_dome']+[f'fabric_microphone_p[{i}]' for i in range(4)]
t.pop('outdated',None)
for b in t['before']: print(b['title'],'|',b['note'][:300].replace('\n',' / '))
for b in t['buy']: print('BUY',b['name'],'|',b['note'][:260])
json.dump(t,open(D+'build_it.tab.txt','w'),ensure_ascii=False,indent=1)
s=json.load(open('/home/claude/project-prima-h2/try_it.tab.txt')); s.pop('outdated',None)
j=json.dumps(s,ensure_ascii=False)
for a in('button','light_ring','fabric_dome','dome'): j=j.replace(f'"{a}"',f'"prototype.{a}"').replace(f'"{a}.zmax"',f'"prototype.{a}.zmax"')
s=json.loads(j)
json.dump(s,open(D+'try_it.tab.txt','w'),ensure_ascii=False,indent=1)
t=json.load(open(D+'build_it.tab.txt'))
def sub(l,k,a,b):
    for x in l:
        if x.get('title',x.get('name')).startswith(k): assert a in x['note'],(k,x['note']); x['note']=x['note'].replace(a,b); return
    raise KeyError(k)
sub(t['before'],'Test the seat','close with the bracket.','hold the bracket down by hand.')
sub(t['before'],'Measure the others','\nMicrophone button: head 13.9 mm, M12 thread, 26.75 mm long.','')
sub(t['before'],'Cut the gaskets','Lids: use the printed lid as a template, frame about 6 mm wide and six Ø4.2 holes.','Ducts: 2 frames of 3 mm, outside 46 × 46, inside 41 × 41.\nEars: 4 rings of 1.5 mm, Ø8 with Ø5.2 hole.\nLids: use the printed lid as a template, frame about 7 mm wide and four Ø4.2 holes.')
sub(t['buy'],'Electrical wire','Wiring diagram and values of resistors, diode and capacitors are not in the specification: get them before soldering.','Values, holes and connections are in chapter 10 of the specification and in the wiring guide.')
sub(t['buy'],'Ribbon cable','Contacts and length are not in the specification: take them from the diagram.','Contacts and connections: chapter 10 of the specification.')
for s in t['steps']:
    if s['title'].startswith('Production: chambers'):
        PX=''; s['moves']=[UP('dome_p','-z'),A(['washer_ear[0]','washer_ear[1]'],'chamber_front_left','+z'),A('chamber_front_left','lower_ring_p','-z'),A(['washer_ear[2]','washer_ear[3]'],'chamber_front_right','+z'),A('chamber_front_right','lower_ring_p','-z'),A('screw_v4b','upper_ring_p','+z',**SC),A('screw_v4c','upper_ring_p','+z',**SC),A('screw_v4','lower_ring_p','-z',**SC)]
json.dump(t,open(D+'build_it.tab.txt','w'),ensure_ascii=False,indent=1)
s=json.load(open(D+'try_it.tab.txt'))
s['design']['at']=['105 mm',0,0]; s['actors']['cat']['at']=['395 mm','70 mm',0]
s['props']['mug']['at']=['-262 mm','110 mm',0]; s['props']['book']['at']=['-345 mm','-90 mm',0]
s['camera'].update(at=['20 mm',0,'75 mm'],span='800 mm')
s['about']='I touch the button of the prototype: the light rings up and the music starts'
for c in s['scenes']:
    c['inputs']=['370 mm <= all.xsize <= 390 mm','80 mm <= all.zsize <= 100 mm']
    for x in c['steps']:
        if x.get('actor')=='cat' and 'to' in x: x['to']=['282 mm','-10 mm',0]
    if 'camera' in c: c['camera'].update(span='560 mm')
    if c['title']=='Look inside':
        E=[]
        for x in c['steps']:
            E.append(x); 
            if str(x.get('change','')).startswith('prototype.'):
                y=json.loads(json.dumps(x)); y.pop('button',None); y['change']=x['change'].replace('prototype.fabric_dome','fabric_dome').replace('prototype.dome','dome_p'); E.append(y)
        c['steps']=E
json.dump(s,open(D+'try_it.tab.txt','w'),ensure_ascii=False,indent=1)
d=json.load(open(D+'design.json')); d['suggest']=[{"title":"Try it","about":"Press the button and watch the light"},{"title":"Build it","about":"Printing, joints and assembly in order"},{"title":"Stability test","about":"Does it stand a sideways push on the table?"}]
json.dump(d,open(D+'design.json','w'),ensure_ascii=False)
t=json.load(open(D+'build_it.tab.txt'))
SN={'prototype.disc','prototype.bottom','prototype.coreboard','prototype.perfboard','base_p','bottom_p','board_main_p','disc_p'}
for s in t['steps']:
    for m in s.get('moves',[]):
        if isinstance(m.get('add'),str) and m['add'] in SN: m['by']='snap'
        if isinstance(m.get('add'),str) and m['add'] in('duct_left','duct_right'): m['from']='-z'
    if s['title']=='Production: fabric and upper ring, 8 screws': pass
t['steps'].append({'title':'Compare the two versions','note':'Outside they are the same: parts, joints and boards change.\nNeither has been built yet: measure the first before making more.','moves':[{'on':'prototype.dome','up':'+z'},{'add':'dome_p','on':'prototype.dome','from':'+x'}]})
t['flexible']+=['board_main_p']
json.dump(t,open(D+'build_it.tab.txt','w'),ensure_ascii=False,indent=1)
s=json.load(open(D+'try_it.tab.txt')); s['result']='illustrated'; json.dump(s,open(D+'try_it.tab.txt','w'),ensure_ascii=False,indent=1)

t=json.load(open(D+'build_it.tab.txt'))
sh=json.loads(json.dumps(t['before'][0])); print('fields before',list(sh))
t['before'].append({'title':'Print the test pieces first','note':'Fabric: test_dome and test_ring.\nMicrophone: test_disc with a cap and a bracket.\nSnaps: test_bottom, with a tab and a hook, and test_base, with its tooth.\nTightness: test_duct and test_flange, with the 3 mm foam in between. Four M3 screws, then blow with a thin tube: it must not leak.'})
json.dump(t,open(D+'build_it.tab.txt','w'),ensure_ascii=False,indent=1)
