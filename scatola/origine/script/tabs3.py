import json
D='/home/claude/cad-cb29/project/'
t=json.load(open('/home/claude/project-prima-h2/build_it.tab.txt')); q=.70710678
PR='prototipo.'
def n(x): return [n(i) for i in x] if isinstance(x,list) else (PX+x if x else x)
def A(add,on,frm,**k): return {'add':n(add),'on':n(on),'from':frm,**k}
UP=lambda on,up:{'on':n(on),'up':up}
IN=dict(by='press'); IN['with']='soldering_iron'; SC=dict(by='screw'); SC['with']='hex_key'
def S(title,note,*m,**k): return {'title':title,**({'note':note} if note else {}),**({'moves':list(m)} if m else {}),**k}
PX=PR
st=[
S('Inserti nella cupola: 16','Il saldatore scotta e il PETG fuma: arieggia e tieni le dita lontane dalla punta.\nA 220-230 °C, dritti e a filo, mai sporgenti.\nOtto sulle colonne, otto attorno alla bocca.',UP('cupola','-z'),A('inserto_v1','cupola','-z',**IN),A('inserto_v2','cupola','-z',**IN)),
S('Inserti nel disco: 4','Solo per il ponte comandi. Le staffe dei microfoni hanno perni, il disco ha tre ganci: lì niente inserti.',A('inserto_v3','disco','-z',**IN)),
S('Inserti nell\'anello basso: 7','Quattro per le camere, tre per la base, tutti dalla faccia piana.',A('inserto_v6','anello_basso','-z',**IN),A('inserto_v7','anello_basso','-z',**IN)),
S('Inserti nelle due camere: 18','Per ogni camera: quattro M2 dietro, uno M2 in alto, quattro M3 davanti attorno al foro della cassa.\nI fori sono ciechi: non forarli oltre, la camera deve restare stagna.',
  A('inserto_v4','camera_sx','-y',**IN),A('inserto_v6b','camera_sx','+z',**IN),A('inserto_v8_sx','camera_sx',[q,q,0],**IN),A('inserto_v5','camera_dx','-y',**IN),A('inserto_v6c','camera_dx','+z',**IN),A('inserto_v8_dx','camera_dx',[-q,q,0],**IN)),
S('Vesti i quattro cappucci','Stoffa centrata e tesa sul cono, bordo risvoltato sotto.',UP('disco','-z'),*[A(f'stoffa_microfono[{i}]',f'cappuccio_mic[{i}]','+z') for i in range(4)]),
S('Infila i cappucci nel disco','Da dietro, nelle quattro sedi a croce.\nIl forellino del suono va verso il bordo del disco.',A([f'cappuccio_mic[{i}]' for i in range(4)],'disco','-z')),
S('Metti schiuma e microfono','Schiuma forata sulla faccia senza chip, foro su foro.\nInfila la striscia nella tasca, schiuma verso la stoffa.\nNel forellino del microfono non devono entrare aghi, colla o aria compressa.',A('guarnizione_microfono','cappuccio_mic[0]','-z'),A('microfono_im72','guarnizione_microfono[0]','-z')),
S('Copri i microfoni e piega le code','Schiuma piena sopra ogni microfono.\nPiega la striscia verso di te almeno 1 mm oltre le saldature, mai sulle saldature.',A('schiuma_dietro_microfono','microfono_im72[0]','-z')),
S('Appoggia le quattro staffe','Niente viti: i due perni entrano nei fori delle colonnine.\nLato piatto verso il centro del disco, coda e fili fuori dalla feritoia.\nPer ora restano solo appoggiate: le ferma il ponte.',A([f'staffa_mic[{i}]' for i in range(4)],'disco','-z')),
S('Monta anello luce e tasto','Prima l\'anello, con la tacca del LED verso il microfono davanti (M3).\nPoi il tasto: deve muoversi libero.',A('anello_luce','disco','-z'),A('tasto','anello_luce','-z')),
S('Avvita il ponte comandi: 4 viti','Metti la basetta, poi il ponte: le sue otto dita premono le staffe.\nControlla che ogni dito poggi sulla staffa, poi stringi in croce.\nPremi il tasto 20 volte: deve scattare e tornare sempre.',A('basetta_comandi','anello_luce','-z'),A('ponte_comandi','disco','-z'),A('vite_v3','ponte_comandi','-z',**SC)),
S('Prova i microfoni, poi sigilla','Controlla prima che i quattro microfoni funzionino: dopo il silicone smontarli è difficile.\nPoi chiudi ogni feritoia attorno ai fili. Lascia asciugare.',show=n([f'staffa_mic[{i}]' for i in range(4)])),
S('Appoggia l\'anello alto nella cupola','Mettilo ora, da sotto: dopo non passa più.\nIl piolo guarda in su: visto da chi ascolta, sta davanti a destra.\nNon avvitarlo ancora.',UP('cupola','-z'),A('anello_alto','cupola','-z')),
S('Stendi la stoffa sulla cupola','Riga blu sulla cresta.\nPorta il bordo del foro dentro la bocca e sotto, tra cupola e anello.',UP('cupola','+z'),A('stoffa_cupola','cupola','+z')),
S('Blocca la bocca: 8 viti','Prima tutte appoggiate, poi strette in croce.',UP('cupola','-z'),A('vite_v2','anello_alto','-z',**SC)),
S('Tira la stoffa sull\'orlo','Tira dalle otto tacche, a coppie opposte.\nLa riga rossa arriva sull\'orlo inferiore.\nNiente pieghe, trama uniforme.',show=n(['stoffa_cupola']),do={'tool':'hand','on':PR+'stoffa_cupola'}),
S('Avvita l\'anello basso: 8 viti','Le due tacche larghe vanno davanti, attorno ai condotti delle casse.\nIn croce, un giro per volta, fino a battuta sulle colonne.\nSe la stoffa fa una piega, allenta e ritendi.',A('anello_basso','cupola','-z'),A('vite_v1','anello_basso','-z',**SC)),
S('Salda i cavi alle casse','Un cavo a due fili per cassa, lungo abbastanza da arrivare alla basetta principale.\nSegna il filo del più. Passalo nella camera ed esci da dietro.',show=n(['cassa_dma45_8[0]','cassa_dma45_8[1]'])),
S('Monta la cassa sinistra','Schiuma, cassa e quattro viti M3 in croce.\nPoi incolla la cornice di schiuma sul bordo della flangia: è quella che chiude il condotto.',UP('camera_sx','+z'),A('guarnizione_cassa[0]','camera_sx',[q,q,0]),A(['cassa_dma45_8[0]','membrana_cassa[0]'],'camera_sx',[q,q,0]),A('vite_v8_sx','camera_sx',[q,q,0],**SC),A('guarnizione_condotto[0]','cassa_dma45_8[0]',[q,q,0])),
S('Monta la cassa destra','Come la sinistra.',A('guarnizione_cassa[1]','camera_dx',[-q,q,0]),A(['cassa_dma45_8[1]','membrana_cassa[1]'],'camera_dx',[-q,q,0]),A('vite_v8_dx','camera_dx',[-q,q,0],**SC),A('guarnizione_condotto[1]','cassa_dma45_8[1]',[-q,q,0])),
S('Chiudi le due camere: 8 viti','Metti 1.5-2 g di ovatta di poliestere in ogni camera, lontana dal cono.\nPassa il cavo nel foro del coperchio, stringi finché i fermi toccano la cornice, poi riempi di silicone il pozzetto.\nAsciutto, premi piano ogni membrana: deve tornare lentamente. Se scatta, c\'è una perdita.',
  A('guarnizione_coperchio_sx','camera_sx','-y'),A('coperchio_sx','camera_sx','-y'),A('vite_v4','coperchio_sx','-y',**SC),A('guarnizione_coperchio_dx','camera_dx','-y'),A('coperchio_dx','camera_dx','-y'),A('vite_v5','coperchio_dx','-y',**SC)),
S('Monta la camera sinistra','Rondelle di schiuma sulle orecchie. Falla salire tenendola 3 mm arretrata, verso il centro.\nIn cima spingila in avanti contro il condotto: la schiuma si schiaccia da 3 a 1.7 mm.\nI fori si allineano solo con la schiuma schiacciata: avvita prima quella in alto, dalla bocca, poi le due sotto.',UP('cupola','-z'),A(['rondella_orecchia[0]','rondella_orecchia[1]'],'camera_sx','+z'),A('camera_sx','anello_basso','-z'),A('vite_v6b','anello_alto','+z',**SC),A(['vite_v6[0]','vite_v6[1]'],'camera_sx','-z',**SC)),
S('Monta la camera destra','Come la sinistra. Guarda dalla griglia con una luce: tra schiuma e cassa non deve passare luce.',A(['rondella_orecchia[2]','rondella_orecchia[3]'],'camera_dx','+z'),A('camera_dx','anello_basso','-z'),A('vite_v6c','anello_alto','+z',**SC),A(['vite_v6[2]','vite_v6[3]'],'camera_dx','-z',**SC)),
S('Cala il disco e giralo','Fai passare i fili dietro le camere.\nMicrofono davanti girato di 13 gradi in senso antiorario, visto dall\'alto: il disco scende a filo.\nSe resta alzato è nel verso sbagliato. Poi giralo in senso orario finché scatta: M3 sta davanti, tra le griglie.',UP('cupola','+z'),A('disco','anello_alto','+z')),
S('Avvita la base: 3 viti','La nicchia USB-C va dietro, dalla parte opposta alle casse.\nUna striscia di feltro da 0.5 mm tra base e anello toglie i ronzii.',UP('cupola','-z'),A('base','anello_basso','-z'),A('vite_v7','base','-z',**SC)),
S('Aggancia la CoreBoard al fondo','Dietro, prese USB-C verso la nicchia. Bordo dietro sotto i due labbri, fori sui quattro perni, poi premi davanti finché scattano le due linguette.\nPer toglierla apri le linguette con un\'unghia. Mai viti di metallo nel foro accanto all\'antenna.',UP('fondo','+z'),A('coreboard','fondo','+z')),
S('Aggancia la basetta principale','Davanti, H1 verso la CoreBoard: prima sotto i due labbri, poi premi davanti finché scattano le due linguette.\nIncolla i due dischetti di schiuma sugli appoggi alti.',A('millefori','fondo','+z'),A('schiuma_appoggio','fondo','+z')),
S('Collega i cavi e prova tutto','Cavo piatto da J2 a H1, ripiegato lontano dall\'antenna.\nCollega microfoni, tasto e luce, casse.\nAlimenta e prova tutto prima di chiudere. Poi stacca l\'alimentazione.',show=n(['millefori','coreboard'])),
S('Chiudi il fondo girandolo','Niente viti. Appoggia il fondo girato di circa 6 gradi, con la tacca dell\'orlo sopra l\'angolo della CoreBoard.\nPremilo a filo e giralo finché la linguetta scatta.\nPer riaprirlo tira giù la linguetta con un cacciavite piatto nella fessura e gira al contrario.\nControlla prima che nessun cavo sia schiacciato.',UP('cupola','-z'),A('fondo','base','-z')),
S('Incolla i quattro piedini','Pulisci le sedi e premi per qualche secondo.',A('piedino_adesivo','fondo','-z',glue=True)),
S('Inserisci la spina USB-C','Nella nicchia, presa sinistra vista da dietro (UART). Deve entrare fino in fondo senza forzare.\nAl volume massimo non deve vibrare né spostarsi.',UP('cupola','+z'),A('cavo_usb_c','base','-y'))]
PX=''
def Z(t_,*a,**k): return S('Produzione: '+t_,*a,**k)
st+=[
Z('tasto, luce e cappucci','Concept da rivedere con lo stampista: nessuno stampo è stato fatto.\nDisco capovolto: anello luce, tasto, poi i quattro cappucci già vestiti di stoffa.',UP('disco_p','-z'),A('anello_luce_p','disco_p','-z'),A('tasto_p','anello_luce_p','-z'),*[A(f'stoffa_microfono_p[{i}]',f'cappuccio_p[{i}]','+z') for i in range(4)],A([f'cappuccio_p[{i}]' for i in range(4)],'disco_p','-z')),
Z('scheda comandi, 4 viti','Schiuma forata nel cerchio di ogni cappuccio, poi la scheda con la faccia liscia verso il disco.\nQuattro autofilettanti da 2 × 6 in croce: premono i quattro microfoni.',A('guarnizione_microfono_p','cappuccio_p[0]','-z'),A('scheda_comandi_p','disco_p','-z'),A('vite_v3','scheda_comandi_p','-z',**SC)),
Z('salda i gusci delle camere','Casse e cavi si montano sul guscio davanti prima di saldare.\nSaldatura a ultrasuoni sul cordolo, perpendicolare al piano di giunzione, poi prova di tenuta di ogni camera.',UP('camera_davanti_sx','+z'),
  A('guarnizione_cassa[0]','camera_davanti_sx',[q,q,0]),A(['cassa_dma45_8[0]','membrana_cassa[0]'],'camera_davanti_sx',[q,q,0]),A('vite_v5_sx','camera_davanti_sx',[q,q,0],**SC),A('camera_dietro_sx','camera_davanti_sx','-y'),A('passafilo_sx','camera_dietro_sx','-y'),A('guarnizione_condotto[0]','cassa_dma45_8[0]',[q,q,0]),
  A('guarnizione_cassa[1]','camera_davanti_dx',[-q,q,0]),A(['cassa_dma45_8[1]','membrana_cassa[1]'],'camera_davanti_dx',[-q,q,0]),A('vite_v5_dx','camera_davanti_dx',[-q,q,0],**SC),A('camera_dietro_dx','camera_davanti_dx','-y'),A('passafilo_dx','camera_dietro_dx','-y'),A('guarnizione_condotto[1]','cassa_dma45_8[1]',[-q,q,0])),
Z('stoffa e anello alto, 8 viti','Autofilettanti da 2.2 × 10 nei solchi tra le costole: niente inserti.',UP('cupola_p','-z'),A('anello_alto_p','cupola_p','-z'),A('stoffa_cupola','cupola_p','+z'),A('vite_v2','anello_alto_p','-z',**SC)),
Z('condotti e anello basso','La schiuma adesiva incolla ogni condotto alla cupola, attorno alla griglia.\nPoi l\'anello basso: due ganci elastici scattano sotto le griglie e tengono la stoffa davanti, poi otto viti in croce.',A('guarnizione_griglia_sx','condotto_sx',[q,q,0]),A('condotto_sx','cupola_p',[-q,-q,0]),A('guarnizione_griglia_dx','condotto_dx',[-q,q,0]),A('condotto_dx','cupola_p',[q,-q,0]),A('anello_basso_p','cupola_p','-z'),A('vite_v1','anello_basso_p','-z',**SC)),
Z('camere, 3 viti ciascuna','Salgono arretrate di 3 mm, poi avanti contro il condotto: una dima le tiene premute mentre si avvita.\nLa vite in alto è da 2.2 × 8, le altre da 10: si appoggia sul fondo chiuso dell\'asola e la camera non arretra.',A('rondella_orecchia','camera_davanti_sx','+z'),A(['camera_davanti_sx','camera_dietro_sx'],'anello_basso_p','-z') if 0 else UP('cupola_p','-z'),A('vite_v4','anello_basso_p','-z',**SC),A('vite_v4b','anello_alto_p','+z',**SC),A('vite_v4c','anello_alto_p','+z',**SC)),
Z('disco a scatto','Cavo piatto già innestato. Microfono davanti, il piolo entra nella guida: poi premi finché scattano le sei dita.',UP('cupola_p','+z'),A('cavo_piatto_p','disco_p','-z'),A('disco_p','anello_alto_p','+z')),
Z('base a scatto','Cinque bracci passano nelle finestre dell\'anello e scattano. Si riapre da sotto, spingendoli in fuori.',UP('cupola_p','-z'),A('base_p','anello_basso_p','-z')),
Z('scheda principale a scatto','Bordo dietro sotto i labbri, quattro perni, due linguette. Nessuna vite di metallo vicino all\'antenna.',UP('fondo_p','+z'),A('scheda_principale_p','fondo_p','+z'),A('schiuma_appoggio','fondo_p','+z')),
Z('collega e chiudi il fondo','Cavo piatto e casse sui connettori, poi il fondo: 6 gradi, a filo, gira finché scatta.\nPiedini e collaudo.',UP('cupola_p','-z'),A('fondo_p','base_p','-z'),A('piedino_adesivo','fondo_p','-z',glue=True),A('cavo_usb_c','base_p','-y'))]
t['steps']=st
t['about']='Prototipo passo per passo, poi il montaggio della versione stampata a iniezione'
mv=lambda p:{'inputs':['material = PETG'],'note':'Circa {parts.mass as mass}, per: {parts}','parts':p}
t['buy'][4]['parts']=['camera_sx.part','coperchio_sx.part','staffa_mic.part','ponte_comandi.part']
for b in t['buy']:
    if b['name'].startswith('Foglio di schiuma'): b['name']='Fogli di schiuma adesiva a celle chiuse, 1.5, 2 e 3 mm'; b['note']='2 mm: microfoni, casse, coperchi e appoggi. 3 mm: le due cornici davanti alle casse. 1.5 mm: le rondelle delle orecchie. Le celle devono essere chiuse, altrimenti l\'aria passa.'
    if b['name'].startswith('Silicone'): b['note']='Chiude il foro del cavo nelle due camere e le feritoie delle quattro staffe dei microfoni.'
t['buy'].append({'name':'Ovatta di poliestere e striscia di feltro da 0.5 mm','note':'Ovatta: 1.5-2 g per camera. Feltro: tra base e anello, contro i ronzii.'})
t['flexible']=['prototipo.'+x for x in ['stoffa_cupola']+[f'stoffa_microfono[{i}]' for i in range(4)]+[f'microfono_im72[{i}]' for i in range(4)]+['coreboard','millefori','staffa_mic[0]','staffa_mic[1]','staffa_mic[2]','staffa_mic[3]']]+['stoffa_cupola']+[f'stoffa_microfono_p[{i}]' for i in range(4)]
t.pop('outdated',None)
for b in t['before']: print(b['title'],'|',b['note'][:300].replace('\n',' / '))
for b in t['buy']: print('BUY',b['name'],'|',b['note'][:260])
json.dump(t,open(D+'build_it.tab.txt','w'),ensure_ascii=False,indent=1)
s=json.load(open('/home/claude/project-prima-h2/try_it.tab.txt')); s.pop('outdated',None)
j=json.dumps(s,ensure_ascii=False)
for a in('tasto','anello_luce','stoffa_cupola','cupola'): j=j.replace(f'"{a}"',f'"prototipo.{a}"').replace(f'"{a}.zmax"',f'"prototipo.{a}.zmax"')
s=json.loads(j)
json.dump(s,open(D+'try_it.tab.txt','w'),ensure_ascii=False,indent=1)
t=json.load(open(D+'build_it.tab.txt'))
def sub(l,k,a,b):
    for x in l:
        if x.get('title',x.get('name')).startswith(k): assert a in x['note'],(k,x['note']); x['note']=x['note'].replace(a,b); return
    raise KeyError(k)
sub(t['before'],'Prova il posto','chiudi con la staffa.','tieni premuta la staffa a mano.')
sub(t['before'],'Misura gli altri','\nBottone microfoni: testa 13.9 mm, filetto M12, lungo 26.75 mm.','')
sub(t['before'],'Taglia le guarnizioni','Coperchi: usa il coperchio stampato come dima, cornice larga circa 6 mm e sei fori Ø4.2.','Condotti: 2 cornici da 3 mm, fuori 46 × 46, dentro 41 × 41.\nOrecchie: 4 anelli da 1.5 mm, Ø8 con foro Ø5.2.\nCoperchi: usa il coperchio stampato come dima, cornice larga circa 7 mm e quattro fori Ø4.2.')
sub(t['buy'],'Filo elettrico','Schema dei collegamenti e valori di resistenze, diodo e condensatori non sono nelle specifiche: procurateli prima di saldare.','Valori, fori e collegamenti sono nel capitolo 10 delle specifiche e nella guida di cablaggio.')
sub(t['buy'],'Cavo piatto','Contatti e lunghezza non sono nelle specifiche: ricavali dallo schema.','Contatti e collegamenti: capitolo 10 delle specifiche.')
for s in t['steps']:
    if s['title'].startswith('Produzione: camere'):
        PX=''; s['moves']=[UP('cupola_p','-z'),A(['rondella_orecchia[0]','rondella_orecchia[1]'],'camera_davanti_sx','+z'),A('camera_davanti_sx','anello_basso_p','-z'),A(['rondella_orecchia[2]','rondella_orecchia[3]'],'camera_davanti_dx','+z'),A('camera_davanti_dx','anello_basso_p','-z'),A('vite_v4b','anello_alto_p','+z',**SC),A('vite_v4c','anello_alto_p','+z',**SC),A('vite_v4','anello_basso_p','-z',**SC)]
json.dump(t,open(D+'build_it.tab.txt','w'),ensure_ascii=False,indent=1)
s=json.load(open(D+'try_it.tab.txt'))
s['design']['at']=['105 mm',0,0]; s['actors']['gatto']['at']=['395 mm','70 mm',0]
s['props']['mug']['at']=['-262 mm','110 mm',0]; s['props']['book']['at']=['-345 mm','-90 mm',0]
s['camera'].update(at=['20 mm',0,'75 mm'],span='800 mm')
s['about']='Tocco il tasto del prototipo: si accende l\'anello e parte la musica'
for c in s['scenes']:
    c['inputs']=['370 mm <= all.xsize <= 390 mm','80 mm <= all.zsize <= 100 mm']
    for x in c['steps']:
        if x.get('actor')=='gatto' and 'to' in x: x['to']=['282 mm','-10 mm',0]
    if 'camera' in c: c['camera'].update(span='560 mm')
    if c['title']=='Guarda dentro':
        E=[]
        for x in c['steps']:
            E.append(x); 
            if str(x.get('change','')).startswith('prototipo.'):
                y=json.loads(json.dumps(x)); y.pop('button',None); y['change']=x['change'].replace('prototipo.stoffa_cupola','stoffa_cupola').replace('prototipo.cupola','cupola_p'); E.append(y)
        c['steps']=E
json.dump(s,open(D+'try_it.tab.txt','w'),ensure_ascii=False,indent=1)
d=json.load(open(D+'design.json')); d['suggest']=[{"title":"Try it","about":"Premi il tasto e guarda la luce"},{"title":"Build it","about":"Stampa, incastri e montaggio in ordine"},{"title":"Prova appoggio","about":"Regge una spinta di lato sul tavolo?"}]
json.dump(d,open(D+'design.json','w'),ensure_ascii=False)
t=json.load(open(D+'build_it.tab.txt'))
SN={'prototipo.disco','prototipo.fondo','prototipo.coreboard','prototipo.millefori','base_p','fondo_p','scheda_principale_p','disco_p'}
for s in t['steps']:
    for m in s.get('moves',[]):
        if isinstance(m.get('add'),str) and m['add'] in SN: m['by']='snap'
        if isinstance(m.get('add'),str) and m['add'] in('condotto_sx','condotto_dx'): m['from']='-z'
    if s['title']=='Produzione: stoffa e anello alto, 8 viti': pass
t['steps'].append({'title':'Metti a confronto le due versioni','note':'Fuori sono uguali: cambiano i pezzi, gli incastri e le schede.\nNessuna delle due è stata ancora costruita: misura la prima prima di farne altre.','moves':[{'on':'prototipo.cupola','up':'+z'},{'add':'cupola_p','on':'prototipo.cupola','from':'+x'}]})
t['flexible']+=['scheda_principale_p']
json.dump(t,open(D+'build_it.tab.txt','w'),ensure_ascii=False,indent=1)
s=json.load(open(D+'try_it.tab.txt')); s['result']='illustrated'; json.dump(s,open(D+'try_it.tab.txt','w'),ensure_ascii=False,indent=1)

t=json.load(open(D+'build_it.tab.txt'))
sh=json.loads(json.dumps(t['before'][0])); print('campi before',list(sh))
t['before'].append({'title':'Stampa prima i pezzi di prova','note':'Stoffa: prova_cupola e prova_anello.\nMicrofono: prova_disco con un cappuccio e una staffa.\nScatti: prova_fondo, con una linguetta e un gancio, e prova_base, col suo dente.\nTenuta: prova_condotto e prova_flangia, con la schiuma da 3 mm in mezzo. Quattro viti M3, poi soffia con un tubicino: non deve perdere.'})
json.dump(t,open(D+'build_it.tab.txt','w'),ensure_ascii=False,indent=1)
