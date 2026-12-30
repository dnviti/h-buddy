import json
D='/home/claude/cad-cb29/project/'; q=.70710678
v=json.load(open('/home/claude/project-bak-579a/build_it.tab.txt')); B={b['title']:b for b in v['before']}
def A(add,on,frm,**k): return {'add':add,'on':on,'from':frm,**k}
UP=lambda on,up:{'on':on,'up':up}
SC={'by':'screw','with':'hex_key'}; SN={'by':'snap'}
def S(t,n,*m,**k): return {'title':t,'note':n,**({'moves':list(m)} if m else {}),**k}
def cam(s,i):
    x=1 if s=='sx' else -1; d=[x*q,q,0]
    return A(f'guarnizione_cassa[{i}]',f'camera_davanti_{s}',d),A([f'cassa_dma45_8[{i}]',f'membrana_cassa[{i}]'],f'camera_davanti_{s}',d),A(f'vite_v5_{s}',f'camera_davanti_{s}',d,**SC)
st=[
S('Pulisci i pezzi stampati','Togli il bordo di adesione dalla cupola.\nTogli i supporti: stanno solo fuori, sotto i due condotti e sotto l\'ala dei due gusci davanti.\nPassa a mano una punta da 1.9 nei fori delle viti da 2.2, da 2.6 in quelli da 3 e da 1.8 in quelli da 2: devono solo ripulirsi.\nPezzi da stampo: salta questo passo.',show=['cupola_p','condotto_sx','condotto_dx','camera_davanti_sx','camera_davanti_dx']),
S('Monta luce e tasto nel disco','Disco a faccia in giù su un panno.\nPrima l\'anello luce, poi il tasto: deve muoversi libero.',UP('disco_p','-z'),A('anello_luce_p','disco_p','-z'),A('tasto_p','anello_luce_p','-z')),
S('Vesti i quattro cappucci','Stoffa centrata e tesa, bordo risvoltato sotto.\nInfilali nelle quattro sedi a croce del disco.',*[A(f'stoffa_microfono_p[{i}]',f'cappuccio_p[{i}]','+z') for i in range(4)],A([f'cappuccio_p[{i}]' for i in range(4)],'disco_p','-z')),
S('Avvita la scheda comandi: 4 viti','Una schiuma forata nel cerchio di ogni cappuccio, foro su foro.\nScheda con la faccia liscia verso il disco. Nel forellino dei microfoni non devono entrare colla o aria compressa.\nViti da 2 × 6 in croce, senza forzare: premono i quattro microfoni.\nPremi il tasto 20 volte: deve scattare e tornare sempre.',A('guarnizione_microfono_p','cappuccio_p[0]','-z'),A('scheda_comandi_p','disco_p','-z'),A('vite_v3','scheda_comandi_p','-z',**SC)),
S('Prepara i cavi delle casse','Un cavo a due fili per cassa, col connettore JST-PH a 2 poli dalla parte della scheda, lungo circa 15 cm.\nSalda i fili alla cassa e segna il più.',show=['cassa_dma45_8[0]','cassa_dma45_8[1]']),
S('Monta la cassa sinistra','Schiuma, cassa e quattro viti da 3 × 10, in croce e senza forzare: la vite si scava il filetto.\nI fori sono ciechi, non forarli oltre.',UP('camera_davanti_sx','+z'),*cam('sx',0)),
S('Monta la cassa destra','Come la sinistra.',*cam('dx',1)),
S('Incolla i gusci delle camere','I vapori della colla fanno male: arieggia e usa i guanti. L\'acetone prende fuoco: niente fiamme o scintille.\nMetti 1.5-2 g di ovatta lontano dal cono e passa il cavo nel foro dietro.\nPETG: carteggia il giunto e usa epossidica a due componenti. ASA: epossidica, oppure ASA sciolto in acetone.\nRiempi la gola in un cordolo continuo, chiudi, tieni premuto con nastro finché è dura.\nPezzi da stampo: qui si salda a ultrasuoni.',A('camera_dietro_sx','camera_davanti_sx','-y',glue=True),A('camera_dietro_dx','camera_davanti_dx','-y',glue=True)),
S('Chiudi i fori e prova la tenuta','Incolla i passafili e riempi di silicone attorno al cavo. Lascia asciugare.\nPremi piano e dritta la membrana: deve tornare lentamente. Se scatta indietro, cerca la perdita con acqua e sapone lungo il giunto, a cassa asciutta.\nPoi incolla le due cornici di schiuma da 3 mm sul bordo delle casse.',A('passafilo_sx','camera_dietro_sx','-y',glue=True),A('passafilo_dx','camera_dietro_dx','-y',glue=True),A('guarnizione_condotto[0]','cassa_dma45_8[0]',[q,q,0]),A('guarnizione_condotto[1]','cassa_dma45_8[1]',[-q,q,0])),
S('Appoggia l\'anello alto nella cupola','Mettilo ora, da sotto: dopo non passa più.\nPer chi ascolta, il piolo sta davanti a destra. Non avvitarlo ancora.',UP('cupola_p','-z'),A('anello_alto_p','cupola_p','-z')),
S('Stendi la stoffa sulla cupola','Riga blu sulla cresta.\nPorta il bordo del foro dentro la bocca e sotto, tra cupola e anello.',UP('cupola_p','+z'),A('stoffa_cupola','cupola_p','+z')),
S('Blocca la bocca: 8 viti','Viti da 2.2 × 10, prima tutte appoggiate, poi strette in croce.\nFermati quando l\'anello tocca: nella plastica il filetto si strappa se insisti.',UP('cupola_p','-z'),A('vite_v2','anello_alto_p','-z',**SC)),
S('Incolla i due condotti','Schiuma adesiva da 3 mm sul bordo curvo, poi il condotto contro la cupola, centrato sui fori della griglia.\nLa schiuma deve toccare tutto attorno: da lì passa il suono.',A('guarnizione_griglia_sx','condotto_sx',[q,q,0]),A('condotto_sx','cupola_p','-z',glue=True),A('guarnizione_griglia_dx','condotto_dx',[-q,q,0]),A('condotto_dx','cupola_p','-z',glue=True)),
S('Tira la stoffa sull\'orlo','Tira dalle otto tacche, a coppie opposte.\nLa riga rossa arriva sull\'orlo inferiore. Niente pieghe, trama uniforme.',show=['stoffa_cupola'],do={'tool':'hand','on':'stoffa_cupola'}),
S('Avvita l\'anello basso: 8 viti','Le due tacche larghe vanno davanti, attorno ai condotti.\nI due ganci elastici scattano sotto le griglie e tengono lì la stoffa.\nPoi otto viti da 2.2 × 10, in croce, un giro per volta. Se la stoffa fa una piega, allenta e ritendi.',A('anello_basso_p','cupola_p','-z',**SN),A('vite_v1','anello_basso_p','-z',**SC)),
S('Monta la camera sinistra','Rondelle di schiuma sulle orecchie. Falla salire tenendola 3 mm arretrata, verso il centro, poi spingila in avanti contro il condotto.\nI fori si allineano solo con la schiuma schiacciata. Prima la vite in alto, da 2.2 × 8, passando dalla bocca.',UP('cupola_p','-z'),A(['rondella_orecchia[0]','rondella_orecchia[1]'],'camera_davanti_sx','+z'),A('camera_davanti_sx','anello_basso_p','-z'),A('vite_v4b','anello_alto_p','+z',**SC)),
S('Monta la camera destra','Come la sinistra. Poi le quattro viti di sotto, da 2.2 × 10.\nGuarda dalla griglia con una luce: tra schiuma e cassa non deve passare luce.',A(['rondella_orecchia[2]','rondella_orecchia[3]'],'camera_davanti_dx','+z'),A('camera_davanti_dx','anello_basso_p','-z'),A('vite_v4c','anello_alto_p','+z',**SC),A('vite_v4','anello_basso_p','-z',**SC)),
S('Premi il disco finché scatta','Innesta prima il cavo piatto e fallo scendere dietro le camere.\nIl piolo entra nella guida: c\'è un solo verso. Poi premi sul bordo finché scattano le sei linguette.\nPer riaprirlo, da sotto, spingi le linguette verso il centro.',UP('cupola_p','+z'),A('cavo_piatto_p','disco_p','-z'),A('disco_p','anello_alto_p','+z',**SN)),
S('Premi la base finché scatta','La nicchia USB-C va dietro, dalla parte opposta alle casse.\nStriscia di feltro da 0.5 mm tra base e anello, contro i ronzii.\nCinque bracci entrano nelle finestre dell\'anello e scattano.',UP('cupola_p','-z'),A('base_p','anello_basso_p','-z',**SN)),
S('Aggancia la scheda al fondo','Bordo dietro sotto i due labbri, fori sui quattro perni, poi premi davanti finché scattano le due linguette.\nNiente viti di metallo: disturberebbero l\'antenna.\nIncolla i due dischetti di schiuma sugli appoggi alti.',UP('fondo_p','+z'),A('scheda_principale_p','fondo_p','+z',**SN),A('schiuma_appoggio','fondo_p','+z')),
S('Collega i cavi e prova tutto','Cavo piatto su J2, casse su J4 e J5, più con più.\nAlimenta dalla USB-C e prova microfoni, tasto, luce e casse prima di chiudere. Poi stacca l\'alimentazione.',show=['scheda_principale_p']),
S('Chiudi il fondo girandolo','Appoggialo girato di circa 6 gradi, premilo a filo e giralo finché la lingua scatta.\nPer riaprirlo tira giù la lingua con un cacciavite piatto nella fessura e gira al contrario.\nControlla prima che nessun cavo sia schiacciato.',UP('cupola_p','-z'),A('fondo_p','base_p','-z',**SN)),
S('Incolla i quattro piedini','Pulisci le sedi e premi per qualche secondo.',A('piedino_adesivo','fondo_p','-z',glue=True)),
S('Inserisci la spina USB-C','Nella nicchia dietro. Deve entrare fino in fondo senza forzare.\nAl primo ascolto alza il volume poco per volta: se ronza, cerca una vite lenta o una schiuma che non tocca.\nDopo due ore di musica controlla che la plastica non sia calda o molle.',UP('cupola_p','+z'),A('cavo_usb_c','base_p','-y'))]
def ren(t,**k): b=json.loads(json.dumps(B[t])); b.update(k); return b
pr={'tool':'printer_3d','scrap':['72 mm','19 mm','8 mm','#7a8088']}
before=[
ren('Misura stoffa, inserti e microfono',title='Misura stoffa e componenti',note='Con il calibro, prima di stampare.\nStoffa: 0.6 mm, ammessa da 0.45 a 0.8.\nCassa: flangia 3 mm, profondità 26.1 mm.\nGomma della spina USB-C: al massimo 13.6 × 8 mm.\nSe una misura è diversa, fermati: vanno rifatti i pezzi che la usano.'),
{'title':'Stampa prima i pezzi di prova','note':'Sono i file che iniziano con prova_.\nUgello 0.4, strati 0.2, 4 pareti, pieni al 100%, senza supporti, stesso filamento dei pezzi veri.','do':pr},
{'title':'Prova stoffa e viti','note':'Avvolgi la stoffa sull\'orlo di prova_cupola e avvita prova_anello_basso con due viti da 2.2 × 10.\nL\'anello deve arrivare a battuta. Tira forte: la stoffa non deve scivolare né tagliarsi.\nLe costole della cupola non devono spaccarsi.'},
{'title':'Prova gli scatti','note':'prova_base in prova_anello_basso: il braccio entra e scatta.\nprova_fondo sotto prova_base: il gancio gira e tira a filo.\nprova_disco in prova_anello_alto: la linguetta scatta.\nMonta e smonta dieci volte. Se un pezzo si crepa o non tiene, cambia prima filamento o temperatura.'},
{'title':'Prova il posto del microfono','note':'Vesti un cappuccio e infilalo in prova_microfono: stoffa tesa e senza pieghe, a filo entro 0.2 mm.'},
{'title':'Prova colla e tenuta','note':'Guanti e aria: i vapori della colla fanno male.\nIncolla prova_giunto_linguetta e prova_giunto_gola come faresti con la camera.\nMetti la schiuma da 3 mm tra prova_tenuta_a e prova_tenuta_b e chiudi con quattro viti da 3 × 10.\nImmergi e soffia piano dal foro con un tubicino: niente bolle.'},
B['Segna e taglia la stoffa grande'],
ren('Taglia la stoffa dei microfoni',note='Quattro cerchi Ø38.\nIl centro è la parte che resta in vista: tienilo pulito.'),
ren('Taglia le guarnizioni di schiuma',note='Microfoni: 4 dischi da 2 mm, Ø6.4 con foro Ø2.5.\nCasse: 2 quadrati da 2 mm, 46 × 46, foro Ø40.5, quattro fori Ø3.6 a interasse 35.5.\nAppoggi: 2 dischi da 2 mm, Ø9.\nCornici delle casse: 2 da 3 mm, fuori 46 × 46, dentro 41 × 41.\nBordo curvo dei condotti: strisce da 3 mm, larghe 2.5.\nOrecchie: 4 anelli da 1.5 mm, Ø8 con foro Ø5.2.')]
k=.8878971 # 19/21.4
import re
sc=lambda a:[f'{float(x.split()[0])*k:.2f} mm' if i<2 else x for i,x in enumerate(a)]
d=before[7]['do']; d=d if isinstance(d,list) else [d]
for x in d:
    if 'along' in x: x['along']=[sc(p) for p in x['along']]
F=lambda n,p,mat='material = PETG or ASA':{'name':n,'parts':[x+'.part' for x in p],'note':'Circa {parts.mass as mass}, per: {parts}','inputs':[mat]}
buy=[F('Filamento {material} grigio',['cupola_p','cappuccio_p']),F('Filamento {material} scuro',['anello_basso_p','anello_alto_p','base_p','fondo_p']),F('Filamento {material} bianco',['disco_p','tasto_p']),F('Filamento {material} naturale o traslucido',['anello_luce_p'],'material = PETG'),F('Filamento {material} di qualsiasi colore',['camera_davanti_p','camera_dietro_p','condotto_p']),
{'name':'Pezza di rete elastica in 4 direzioni, 40 × 30 cm','note':'Spessa circa 0.6 mm, deve allungarsi almeno del 50%. Prendine il doppio per le prove.','count':1},
{'name':'Fogli di schiuma adesiva a celle chiuse, 1.5, 2 e 3 mm','note':'Le celle devono essere chiuse, altrimenti l\'aria passa.','count':1},
{'name':'Colla epossidica a due componenti, 25 ml','note':'Per il giunto delle camere. Lenta: servono alcuni minuti per chiudere. Per pezzi in ASA va bene anche ASA sciolto in acetone.','count':1},
{'name':'Silicone neutro','note':'Chiude il foro del cavo nelle due camere.'},
{'name':'Cavo a due fili e 2 connettori JST-PH a 2 poli','note':'Circa 40 cm in tutto, per le due casse.'},
{'name':'Viti autofilettanti di scorta','note':'Una decina per misura: servono anche per i pezzi di prova.'},
{'name':'Ovatta di poliestere e striscia di feltro da 0.5 mm','note':'Ovatta: 1.5-2 g per camera. Feltro: tra base e anello, contro i ronzii.'}]
t={'title':'Build it','about':'Stampa i pezzi, ordina le due schede e monta tutto','show':'build','format':'4.163','buy':buy,'tools':['Stampante 3D, piano almeno 180 × 180 mm','Calibro','Saldatore','Chiave a brugola 1.5 mm, gambo di almeno 60 mm','Chiave a brugola 2 mm','Punte da 1.8, 1.9 e 2.6 mm','Forbici affilate','Taglierino','Carta vetrata grana 120','Nastro di carta','Guanti','Compasso o dima di carta','Pinzetta','Pennarello rosso e blu, lavabili'],
 'before':before,'steps':st,'flexible':['stoffa_cupola']+[f'stoffa_microfono_p[{i}]' for i in range(4)]+['scheda_principale_p']}
json.dump(t,open(D+'build_it.tab.txt','w'),ensure_ascii=False,indent=1)
json.dump({"name":"Bambu A1, P1 or X1","bed":["256 mm","256 mm","250 mm"]},open('/tmp/printer.txt','w'))
d=json.load(open(D+'design.json')); d['suggest']=[{"title":"Try it","about":"Premi il tasto e guarda la luce"},{"title":"Build it","about":"Stampa, incolla e monta in ordine"},{"title":"Prova appoggio","about":"Regge una spinta di lato sul tavolo?"}]; json.dump(d,open(D+'design.json','w'),ensure_ascii=False)
json.dump({"title":"Stampabile e da stampo","reason":"Le linguette del disco erano troppo corte e il fondo troppo debole per la stampa 3D."},open(D+'change.json','w'),ensure_ascii=False)
