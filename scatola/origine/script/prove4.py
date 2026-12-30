"""Pezzi di prova, tutti presi dai pezzi veri: seguono le modifiche"""
import math; from scrivi import testa,PETG,bedz,modi
from tr import write
PR='made by print(walls: 4, infill: 100, supports: false)'
def rit(n,t,col,da,pts,bed,z=None):
    p=', '.join(f'[{x:.3f} mm, {y:.3f} mm]' for x,y in pts)
    o=['  // Parte dal pezzo intero, così lo segue se cambia',f'  intero = import("{da}.part")','  // Tiene solo il ritaglio','  sketch ritaglio_plan on xy {',f'    contorno = polygon([{p}])','  }','  ritaglio = cut(ritaglio_plan, outside: true)']
    if z: o+=[f'  // Solo la fascia vicino al giunto',f'  taglio = cut(above: xy({z} mm))']
    write(n+'.part',testa(t,PETG,col,PR,o,bed))
def sett(a0,a1,r0,r1): 
    f=lambda r,a:(r*math.sin(math.radians(a)),r*math.cos(math.radians(a))); k=6
    return [f(r1,a0+(a1-a0)*i/k) for i in range(k+1)]+[f(r0,a1),f(r0,a0)]
G='#3f454d'
rit('prova_cupola','Prova cupola','#7a8088','cupola_p',sett(68,117,60,92),bedz(47,1),47)
rit('prova_anello_basso','Prova anello basso','#363a40','anello_basso_p',sett(68,117,54,92),bedz(29.2,-1))
rit('prova_base','Prova base',G,'base_p',sett(83,115,58,95),bedz(0,-1))
rit('prova_fondo','Prova fondo',G,'fondo_p',[(17,-37),(74,-37),(74,-2),(17,-2)],bedz(0,-1))
rit('prova_anello_alto','Prova anello alto','#363a40','anello_alto_p',sett(-1,33,40,66),bedz(73.1,-1))
rit('prova_disco','Prova disco','#f1f0ec','disco_p',sett(8,36,36,52),bedz(88.5,1))
rit('prova_microfono','Prova microfono','#f1f0ec','disco_p',[(-15,17),(15,17),(15,46),(-15,46)],bedz(88.5,1))
# giunto della camera: due mezze scatole con la stessa gola e la stessa linguetta
def giunto(n,t,masc):
    L=44; R=lambda d:f'rect({L-2*d:.3f} mm, {L-2*d:.3f} mm, corner: {max(.1,2-d):.3f} mm)'
    o=['  // Parete da 2.5 e giunto come nella camera','  sketch fondo_plan on xy {',f'    contorno = {R(0)}','  }','  scatola = extrude(fondo_plan, 10 mm)','  sketch vuoto_plan on xy(10 mm) {',f'    contorno = {R(2.5)}','  }','  vuoto = cut(vuoto_plan, depth: 7.5 mm)']
    if masc: o+=['  sketch linguetta_plan on xy(10 mm) {',f'    fuori = {R(.88)}',f'    dentro = {R(1.62)}','    corona = fuori - dentro','  }','  linguetta = extrude(linguetta_plan, 0.36 mm, draft: 42 deg)','  // Foro per soffiare con un tubicino','  tubo = hole(scatola.bottom, at: [0, 0], d: 4 mm)']
    else: o+=['  sketch gola_plan on xy(10 mm) {',f'    fuori = {R(.80)}',f'    dentro = {R(1.70)}','    corona = fuori - dentro','  }','  gola = cut(gola_plan, depth: 0.6 mm)']
    write(n+'.part',testa(t,PETG,'#cdd0d4',PR,o,bedz(0,-1)))
giunto('prova_giunto_linguetta','Prova giunto, linguetta',1); giunto('prova_giunto_gola','Prova giunto, gola',0)
# guarnizione del condotto: schiuma da 3 chiusa a 1.7 tra due cornici
F=[(x,y) for x in(-27,27) for y in(-14,14)]; fori=', '.join(f'[{x} mm, {y} mm]' for x,y in F)
o=['  // Stessa cornice della bocca del condotto: fuori 46 x 46, dentro 41 x 41.2, larga 2.5','  sketch lastra_plan on xy {','    fuori = rect(46 mm, 46 mm)',f'    orecchi = repeat(circle(d: 9 mm), at: [{fori}])','    ponti = rect(54 mm, 9 mm, center: [0, 14 mm]) + rect(54 mm, 9 mm, center: [0, -14 mm])','    sezione = fuori + orecchi + ponti','  }','  lastra = extrude(lastra_plan, 3 mm)']
A=o+['  sketch cornice_plan on xy(3 mm) {','    fuori = rect(46 mm, 46 mm)','    dentro = rect(41 mm, 41.2 mm)','    sezione = fuori - dentro','  }','  cornice = extrude(cornice_plan, 4 mm)','  // Fermi: la schiuma da 3 si chiude a 1.7','  sketch fermi_plan on xy(3 mm) {',f'    contorno = repeat(circle(d: 9 mm), at: [{fori}])','  }','  fermi = extrude(fermi_plan, 5.7 mm)','  sketch fori_plan on xy {',f'    fori = repeat(circle(d: 2.6 mm), at: [{fori}])','    tubo = circle(d: 4 mm)','    sezione = fori + tubo','  }','  // Quattro fori per le viti 3 x 10 delle casse e uno al centro per soffiare','  fori = cut(fori_plan)']
B=o+['  sketch fori_plan on xy {',f'    contorno = repeat(circle(d: 3.4 mm), at: [{fori}])','  }','  fori = cut(fori_plan)']
write('prova_tenuta_a.part',testa('Prova tenuta, cornice',PETG,'#7a8088',PR,A,bedz(0,-1))); write('prova_tenuta_b.part',testa('Prova tenuta, coperchio',PETG,'#e08a45',PR,B,bedz(0,-1)))
