"""Testo del manuale. Le tabelle di dati (acquisti, viti, pezzi, schede) le costruisce fonti.py leggendo i file del progetto.

Blocchi: h1 h2 h3 p ul passi (numerati) spunta (caselle) nota (riquadro) tab fig affianca codice orizz vert.
Nel testo: **grassetto**, `codice`, [testo](url), {cap:x} {fig:x} {tab:x} = rimandi.
"""
import fonti as F

C = []


def b(tipo, *a, **k):
    C.append((tipo, a, k))


h1 = lambda id_, t: b("h", 1, id_, t)
h2 = lambda id_, t, **k: b("h", 2, id_, t, **k)
p = lambda *t: [b("p", x) for x in t]
ul = lambda *t: b("lista", "ul", t)
passi = lambda *t, **k: b("lista", "ol", t, **k)
spunta = lambda *t: b("lista", "ck", t)
nota = lambda titolo, t, tono="info": b("nota", titolo, t, tono)
tab = lambda id_, cap, testa, righe, largh, **k: b("tab", id_, cap, testa, righe, largh, **k)
fig = lambda id_, file, cap, mm, alt="", **k: b("fig", id_, file, cap, mm, alt or cap, **k)
orizz = lambda: b("sezione", "orizz")
vert = lambda: b("sezione", "vert")

# ================================================================ 1
h1("cosa", "Che cosa si costruisce")
h2("oggetto", "L'oggetto")
p("**H-Buddy** è un altoparlante da tavolo per parlare con un assistente di casa e ascoltare musica. È un sasso tondo da circa **168 × 92 mm**, piedini compresi, con la cupola rivestita di stoffa.")
fig("chiuso", "chiuso", "H-Buddy finito. Disegno al computer: non è ancora stato costruito.", 118)
tab("dentro", "Che cosa c'è dentro", ["Parte", "Quanti", "A che cosa serve"], [
    ["Scheda principale, 65 × 55 mm", "1", "Fa funzionare tutto: chip ESP32-S31, Wi-Fi, due amplificatori, presa USB-C. Niente batteria"],
    ["Scheda comandi, Ø 79 mm", "1", "Quattro microfoni a croce, dodici luci e il tasto. Sta sotto il disco in alto"],
    ["Cavo piatto a 10 fili", "1", "Unisce le due schede"],
    ["Cassa Dayton Audio DMA45-8, 8 Ω", "2", "Ognuna nella sua camera chiusa, davanti"]], [58, 16, 96])
fig("sezione", "sezione_cassa", "H-Buddy tagliato a metà, in diagonale. In rosso la stoffa.", 160)

h2("stato", "A che punto è il progetto")
nota("Stato al 30 dicembre 2026", "Scatola, schede e programma sono **progettati e controllati al computer**. Niente è stato stampato, ordinato, montato o provato. "
     "**Le forze e le temperature di questo manuale sono stime**, non misure.", "pericolo")
nota("La voce non è ancora per tutti", "Per parlare con H-Buddy serve un'integrazione di Home Assistant che segua le regole di `documenti/protocollo.md`. Quella di riferimento è privata "
     "e **non è ancora pubblicata**: oggi nessun altro può usare la voce. Quella manda l'audio a un servizio in cloud; chi ne scrive una può sceglierne uno in casa.", "pericolo")
p("Quindi chi costruisce il primo H-Buddy fa anche il collaudo del progetto. Per questo il manuale ti ferma spesso con una prova.")
h2("attenzione", "Cinque cose da sapere prima di spendere")
nota("1. Prima il prototipo sul banco", "Quattro microfoni letti insieme alle casse: la documentazione lo permette, ma nessuno l'ha ancora provato. Si prova su una breadboard, **prima** di ordinare le schede: {cap:prototipo}.", "pericolo")
nota("2. Fondo e base hanno tre punti deboli", "Con i pezzi rigidi la scheda principale non entra nel fondo, la finestra della USB-C è stretta per molte spine, e i denti della base si stampano nel vuoto. I file 3D **non sono ancora corretti**. Che cosa fare è in {cap:difetti}.", "pericolo")
nota("3. Dopo il disco non si torna indietro", "Quando il disco è scattato al suo posto le camere delle casse coprono le sue linguette. Non c'è un modo provato per toglierlo senza rischiare di romperlo. **Prova tutta l'elettronica prima di premere il disco:** {cap:m_prova}.", "pericolo")
nota("4. Il calore", "Con uso normale, in una stanza a 30 °C, dentro si stimano circa 52 °C. Al massimo senza pause circa 63 °C: il PETG comincia ad ammorbidirsi. Vedi {cap:calore}.", "attento")
nota("5. Le viti sono per plastica", "La scatola usa {n_viti} viti **autofilettanti per plastica**. Le viti normali con il dado non vanno bene: {cap:viti}.", "attento")

h2("fasi", "Le fasi, in ordine")
tab("fasi", "Percorso di lavoro", ["Fase", "Che cosa fai", "Quando puoi passare alla successiva"], [
    ["1", "Provi il circuito sul banco: {cap:prototipo}", "I quattro microfoni sentono mentre le casse suonano"],
    ["2", "Compri i pezzi: {cap:distinta}", "Hai tutto"],
    ["3", "Misuri i pezzi e stampi il piatto delle prove: {cap:prima}", "Tutte le prove di {tab:leggere} sono buone"],
    ["4", "Ordini le due schede: {cap:ordine}", "Sono arrivate"],
    ["5", "Collaudi le schede nude e carichi il programma: {cap:nude}", "Tutti i valori sono giusti"],
    ["6", "Stampi gli altri piatti: {cap:stampa}", "Pezzi puliti, fori ripuliti"],
    ["7", "Tagli stoffa e schiuma: {cap:taglio}", "Hai tutti i ritagli di {tab:schiuma}"],
    ["8", "Monti: {cap:montaggio}", "La lingua del fondo è scattata"],
    ["9", "Primo accesso e prove con il programma: {cap:programma}", "Le prove di {tab:prove_base} sono giuste"],
    ["10", "Controlli finali: {cap:finale}", "La lista è tutta spuntata"]], [12, 90, 68], centro=(0,))

h2("sicurezza", "Sicurezza")
nota("Prima di toccare fili o schede", "Scollega **sempre** il cavo USB prima di saldare o di spostare un collegamento.", "pericolo")
ul("La punta del saldatore è a più di 220 °C. Rimettila sul suo supporto ogni volta che la lasci.",
   "I vapori della colla epossidica fanno male: finestra aperta e guanti.",
   "Se incolli l'ASA con l'acetone, niente fiamme o scintille: **prende fuoco**.",
   "Quando limi o carteggi, non respirare la polvere.",
   "Le punte da trapano si girano **a mano**, mai con il trapano.",
   "Le prime ore non lasciare H-Buddy acceso da solo. Non è un prodotto certificato: è solo per uso personale.")

h2("versi", "Come leggere questo manuale")
ul("**Davanti** è il lato delle casse. **Dietro** è il lato della presa USB-C.",
   "**Destra e sinistra** sono quelle di **chi ascolta**, cioè di chi guarda H-Buddy da davanti.",
   "**M1, M2, M3, M4** sono i microfoni: M1 a sinistra, M2 a destra, M3 davanti, M4 dietro.",
   "**In croce** vuol dire: dopo una vite stringi quella di fronte, mai quella accanto.",
   "**Le caselle** ☐ sono controlli: spuntale con la penna.",
   "**§ 3.1** vuol dire: vai al paragrafo 3.1. Nel PDF e nel file Word basta un clic.",
   "I nomi dei pezzi stampati sono quelli dei file: `cupola`, `base`, `fondo`.")
tab("file", "Dove sono i file, nella cartella `h-buddy`", ["Cartella", "Che cosa c'è"], [
    ["`scatola/`", "Progetto della scatola, file da stampare, cartamodello, immagini"], ["`pcb/`", "Le due schede e i file per ordinarle"], ["`prototipo/`", "Il prototipo da banco, senza scatola"],
    ["`firmware/`", "Il programma"], ["`documenti/`", "Questo manuale e le regole tra H-Buddy e Home Assistant"]], [40, 130])
p("Le licenze del progetto sono in `LICENSE.md`, nella cartella principale: hardware **CERN-OHL-S-2.0**, programma **GPL-3.0-or-later** con un'eccezione per le librerie di Espressif, documenti **CC BY-SA 4.0**.")
h2("esploso", "Tutti i pezzi")
fig("esploso_sopra", "esploso_sopra", "I pezzi, dall'alto verso il basso: la parte di sopra.", 128)
fig("esploso_sotto", "esploso_sotto", "I pezzi, dall'alto verso il basso: la parte di sotto.", 140)
# ================================================================ 2
FA, PREV, HW, NO = ("**Fa**", "D9EFDF"), ("**Previsto, da provare**", "FFF0CC"), ("**Solo con hardware diverso**", "DEE6F5"), ("**Non lo farà**", "F8DAD7")
DOPO = ("**Previsto più avanti**", "E9E3F4")
h1("capacita", "Che cosa può fare e che cosa non può fare H-Buddy")
nota("Oggi nessuna voce è «Fa»", "Una voce passa a «Fa» **solo dopo che è stata provata** su H-Buddy montato. Oggi non è montato e il programma non è mai stato provato su questa scheda. "
     "I numeri di questo capitolo sono obiettivi, calcoli o misure al computer.", "attento")
tab("stati", "Che cosa vogliono dire i cinque stati", ["Stato", "Significato"], [
    [FA, "Provato: funziona"], [PREV, "È nel progetto. Va provato con i componenti veri: potrebbe funzionare meno bene del previsto"],
    [DOPO, "Oggi non è nel programma. È un'idea per una versione futura"],
    [HW, "Con questi pezzi non è possibile. Servirebbero pezzi diversi, per esempio casse più grandi"],
    [NO, "Il progetto non lo prevede"]], [46, 124])
S = [44, 38, 88]
T = ["Che cosa", "Stato", "In parole semplici"]
h2("cap_voce", "Parlare e ascoltare")
tab("cap_voce", "Voce e microfoni", T, [
    ["Rispondere alle domande", PREV, "Manda la tua domanda all'assistente e legge la risposta. Usa solo i dati di casa che scegli di mostrargli"],
    ["Attivarsi con una parola", PREV, "«Okay Nabu», oppure «Hey Jarvis». La riconosce la scheda. Obiettivo: 9 volte su 10 a 3 metri, in silenzio, e al massimo un'attivazione falsa al giorno"],
    ["Attivarsi con il tasto", PREV, "Premi, parli, ascolti. Serve anche se la parola non viene sentita"],
    ["Attivarsi a distanza, con «Parla»", PREV, "Un tasto uguale a quello vero, nella pagina web, in Home Assistant e via MQTT. A microfoni spenti **non ascolta**"],
    ["Sentirti da lontano", PREV, "Si proverà a 1, 3 e 5 metri, in silenzio e con la TV. Nessuna distanza è garantita"],
    ["Interromperlo mentre risponde", PREV, "Ripeti la **parola di attivazione**, oppure premi il tasto"],
    ["Fermarlo parlando e basta", NO, "Senza la parola di attivazione continua a rispondere"],
    ["Sentirti sopra la musica", PREV, "Sa che cosa esce dalle sue casse e lo toglie dai microfoni. Più è forte, più è difficile"],
    ["Togliere dai microfoni il suono di una cassa Bluetooth", NO, "Quel suono arriva in ritardo e il ritardo cambia. Con la cassa esterna accesa **può non sentirti**: usa il tasto"],
    ["Usare quattro microfoni insieme", PREV, "Servono a separare la tua voce dalle altre. Nei dati di Espressif, su un altro chip e con voci cinesi, gli errori con un'altra persona che parla scendono dal 44% con 2 microfoni al 6,6% con 4. Qui si misurerà. Se la scheda non ce la fa, il programma può usarne 3 o 2"],
    ["Continuare il discorso", PREV, "Se la risposta è una domanda, riapre i microfoni da solo"],
    ["Riconoscere chi parla", DOPO, "Per ora no: per lui siete tutti la stessa persona, anche gli ospiti e la televisione. Più avanti, con l'impronta della voce"]], S)
p("La pulizia della voce usa **ESP-SR**, un programma di Espressif, il produttore della scheda. Non è scritto da noi, funziona solo sui suoi chip e la versione per questo chip è di dicembre 2026.")
h2("cap_casa", "Comandare la casa", nuova=True)
p("**Una regola sola: può fare quello che abiliti in Home Assistant, e niente altro.** Decidi tu. C'è **una sola eccezione**: le protezioni interne di un impianto, per esempio i blocchi di sicurezza del riscaldamento, non si comandano, nemmeno se le esponi. Il termostato di casa si comanda normalmente.")
tab("cap_casa", "Comandi di casa", T, [
    ["Luci e altre cose innocue", PREV, "Se le abiliti partono subito, senza conferma"],
    ["Ricarica dell'auto e termostati", PREV, "Se li abiliti. Prima chiede conferma"],
    ["Porta di casa e serrature", PREV, "Se le abiliti. Chiede **sempre** conferma"],
    ["Cancello, garage, tapparelle e allarme", PREV, "Se li abiliti. Le azioni di impatto chiedono conferma"],
    ["Scene e script", PREV, "Se li abiliti. Valgono quanto l'azione più rischiosa che contengono"],
    ["Telecamere", PREV, "Se le esponi e l'interruttore «Telecamere» è acceso"],
    ["Archivio di casa", PREV, "Due interruttori: uno per leggere, uno per modificare"],
    ["Dati riservati ad alta voce", PREV, "Se il suo interruttore è acceso. Li sente chi è nella stanza"],
    ["Cercare su internet", PREV, "Cerca, legge le pagine e risponde. Le parole cercate escono di casa. Si spegne con il suo interruttore"],
    ["Conferma a voce", PREV, "Rispondi «sì, confermo» entro 2 minuti. Se taci o dici altro, il comando si annulla"],
    ["Protezioni interne degli impianti", NO, "L'unica eccezione. Non si comandano nemmeno se esposte"],
    ["Quello che non hai abilitato", NO, "Non parte, nemmeno se lo chiedi bene"]], S)
nota("Il rischio, detto semplice", "**Chiunque sia a portata di voce può chiedere:** un ospite, un bambino, la televisione, una voce da una finestra aperta. "
     "La conferma evita gli errori, **non riconosce le persone**: anche un estraneo può dire «sì, confermo». Se abiliti la porta, chi si fa sentire può farla aprire.", "pericolo")
nota("Dopo una ricerca su internet diventa più prudente", "Una pagina può contenere testi scritti per ingannarlo. Per questo, **nello stesso messaggio**, non legge dati riservati né telecamere: chiedili con una domanda a parte. "
     "Vale anche al contrario: letti quelli, non va su internet. Nel resto di quella conversazione ogni comando chiede conferma, **tranne luci e musica**.", "attento")
h2("cap_permessi", "Decidere che cosa può fare", nuova=True)
p("Si fa in Home Assistant, non su H-Buddy.")
tab("cap_permessi", "Dove si decide", ["Che cosa vuoi", "Che cosa fai in Home Assistant"], [
    ["Permettere un oggetto", "Lo aggiungi in «Assistenti vocali», scheda «Esponi»"],
    ["Escluderlo", "Lo togli da «Esponi», oppure gli metti l'etichetta **`assistente: mai`**"],
    ["Chiedere sempre conferma", "Etichetta `assistente: con conferma`"],
    ["Non chiedere conferma", "Etichetta `assistente: senza conferma`. Porta di casa e serrature la chiedono lo stesso"],
    ["Spegnere un'intera funzione", "Un interruttore: {tab:cap_interruttori}"]], [56, 114])
b("h", 3, "cap_interruttori", "I sei interruttori")
p("Ogni H-Buddy ha i suoi. **All'inizio sono tutti accesi**: guardali quando lo abbini e spegni quelli che non vuoi. "
  "Si trovano nelle opzioni dell'integrazione «{ha_nome}», voce **«{ha_permessi}»**. Il cambio vale da subito, anche se è collegato: se sta rispondendo si ferma e devi rifare la domanda.")
tab("cap_interruttori", "Interruttori di ogni H-Buddy", ["Interruttore", "Che cosa permette"], [
    ["Comandi alla casa", "Comandare quello che hai esposto"],
    ["Telecamere", "Dire che cosa vedono e che cosa hanno rilevato, accenderle e spegnerle"],
    ["Archivio: lettura", "Leggere ricette, manutenzioni, oggetti e scadenze salvate"],
    ["Archivio: modifica", "Salvare, correggere e annullare. Serve accesa anche la lettura"],
    ["Dati riservati ad alta voce", "Chi è in casa, bollette, contatti, documenti, targhe e nomi riconosciuti"],
    ["Ricerca su internet", "Cercare e leggere pagine"]], [56, 114])
nota("Se hai un dubbio, togli", "Lascia esposto e acceso solo quello che faresti fare a chiunque entri in casa. Porta, cancello, garage e allarme si possono tenere solo sul telefono.", "attento")
nota("Attenzione alle automazioni", "Se in Home Assistant un'automazione parte quando si accende una luce, può fare anche altro. H-Buddy non lo vede e non può fermarla.", "attento")
b("h", 3, "cap_chi", "Chi sta parlando")
p("Per ora non riconosce le persone. In Home Assistant si presenta come **«H-Buddy»** con il suo indirizzo MAC, cioè il numero di serie della sua scheda di rete, per esempio `aa:bb:cc:dd:ee:ff`. "
  "Nel registro delle azioni trovi quel nome: sai **quale H-Buddy** ha chiesto, non **chi**. Se lo perdi o non lo vuoi più, da Home Assistant gli togli l'accesso.")
h2("cap_rete", "Privacy, rete e impostazioni", nuova=True)
nota("«Funziona solo dalla rete di casa»", "H-Buddy parla con Home Assistant solo quando è collegato al Wi-Fi di casa. Se qualcuno lo porta via e lo collega a un'altra rete, Home Assistant non lo fa entrare. "
     "Vuol dire anche che non puoi usarlo in vacanza o in ufficio. Per comandare la casa da fuori c'è il telefono.")
tab("cap_rete", "Privacy, rete e impostazioni", T, [
    ["Spegnere i microfoni", PREV, "Dalla pagina, da Home Assistant o tenendo premuto il tasto 3 secondi. È **un comando del programma, non uno stacco elettrico**"],
    ["Tenere tutto l'audio in casa", NO, "La parola di attivazione resta sulla scheda. La domanda invece va all'integrazione: quella di riferimento la fa trascrivere a un servizio in cloud. Un'altra integrazione può usarne uno in casa"],
    ["Funzionare da fuori casa", NO, "Solo dalla rete di casa"],
    ["Funzionare senza internet", NO, "Con l'integrazione di riferimento trascrizione, risposta e voce usano servizi in cloud"],
    ["Funzionare senza Wi-Fi", NO, "Senza rete non raggiunge l'assistente e non riceve musica"],
    ["Pagina web per le impostazioni", PREV, "Si apre dal telefono o dal computer di casa, con una password"],
    ["Aggiornarsi dal Wi-Fi", PREV, "Se la versione nuova non parte bene, torna da solo a quella di prima"]], S)
h2("cap_musica", "Musica e suono", nuova=True)
nota("Da confermare con le misure", "Le righe su musica e Bluetooth descrivono il progetto. Vanno confermate, o tolte, dopo le prove sulla scheda.", "attento")
tab("cap_musica", "Musica e suono", T, [
    ["Musica sulle sue casse", PREV, "Arriva dal Wi-Fi e suona a 48 kHz. Home Assistant lo vede come un lettore: riproduci, pausa, avanti, volume"],
    ["«Metti della musica»", PREV, "Riprende **l'ultimo ascolto**"],
    ["Cercare a voce un brano o un artista", NO, "Non cerca brani. Si scelgono da Home Assistant"],
    ["Abbassare la musica quando parli", PREV, "Scende al 10% in circa 0,2 secondi. A conversazione chiusa torna in circa 0,8 secondi al volume che avevi scelto. Tempi misurati al computer"],
    ["Musica su una cassa Bluetooth", PREV, "Qualità SBC a 44,1 kHz. Lì resta stereo. Va solo la musica: **la voce resta sulle sue casse**. Resta nel progetto solo se le prove reggono"],
    ["Ricevere musica dal telefono in Bluetooth", NO, "Il progetto prevede solo di mandare musica, non di riceverla"],
    ["Stereo dalle sue casse", NO, "Le due casse suonano **la stessa cosa**: così il programma riesce a togliere il loro suono dai microfoni. A pochi centimetri una dall'altra lo stereo si sentirebbe comunque poco"],
    ["Volume da festa", HW, "Al massimo circa 76 dB per cassa a un metro (calcolo). Basta per ascoltare in cucina"],
    ["Bassi profondi", HW, "Sotto circa 200 Hz calano in fretta: è il limite di una cassa da 45 mm. Per i bassi usa una cassa Bluetooth grande"]], S)

# ================================================================ 3
h1("distinta", "Distinta base")
p("Prezzi con IVA letti il {letti} sulle pagine collegate. I nomi dei pezzi sono link: nel PDF e nel file Word si aprono con un clic. **L'asterisco * vuol dire: prezzo da verificare.**")
h2("spesa", "Quanto si spende per un H-Buddy")
tab("spesa", "Tutto tranne le schede, negozio per negozio", ["Negozio", "Che cosa", "Pezzi", "Spedizione"], F.spesa(), [38, 62, 28, 42], destra=(2, 3), ultima=True)
p("Le spedizioni pesano più di un terzo. Colla, carta vetrata e schiuma si trovano anche in ferramenta.")
tab("conto", "Il conto del primo H-Buddy", ["Voce", "Circa"], F.conto(), [130, 40], destra=(1,), ultima=True)
ul("**Le schede si ordinano a gruppi.** Cinque coppie montate costano circa {cinque} $, cioè {cinque_e} €: {a_testa} € per ogni H-Buddy. Montandone due se ne spendono {due} $, cioè {due_e} €.",
   "Facendone cinque, **ognuno** costa circa **{tot_media} €** (in media, con le spedizioni lette). **Il primo, invece, costa circa {primo} €**: le schede si ordinano comunque a gruppi.",
   "**Mancano:** spedizione, IVA e dogana delle schede, le spedizioni «non letta», e i pezzi senza prezzo di {tab:senza_prezzo}.",
   "Il filamento è contato a consumo. Quattro bobine nuove da un chilo costano circa {bobine} €.",
   "**Il prototipo è a parte:** circa 175 € di pezzi. Le due casse e l'alimentatore si riusano qui.")
h2("viti", "Viti")
p("Servono viti **per plastica**: filetto largo e tagliente, che si scava il posto da solo. Si cercano come «PT», «per termoplastici» o «WN 1452».")
tab("viti", "Dove vanno le viti", ["Giunto", "Misura, mm", "Quante", "Si montano in"], F.viti(), [66, 34, 26, 44], centro=(2,), ultima=True)
tab("viti_compra", "Dove comprarle: ScrewsAndMore, Germania", ["Confezione", "Servono", "Note", "Prezzo"], F.acquisti_viti(), [62, 20, 66, 22], destra=(3,), centro=(1,))
ul("Il disegno prevede la testa con esagono incassato, ma viti così per plastica non si trovano. **Torx o croce vanno bene.**",
   "Testa delle viti da 2,2: **al massimo 4,2 mm**. La sede è larga 4,4 mm. Sulla pagina del negozio la misura della testa non era scritta: chiedila o misurala.",
   "Le PT vere da 2,2 × 10 e 2,2 × 8 le ha [online-schrauben.de](https://online-schrauben.de/shop/Schrauben/PT-Schrauben-fuer-Thermoplaste/AM-1452-Innenvielzahn-TX-TP-Schrauben-mit-Linsenkopf-und-Innenvielzahn-TX-fuer-Thermoplaste-Kunststoffe-aehnlich-WN-1452/Edelstahl-Rostfrei-A2/2,2-mm-Schraubendurchmesser): testa da 4,0 mm, circa 1 € l'una, 22,78 € in tutto più 18,90 € di spedizione.",
   "Tienine una decina di scorta per misura. Per le prove ne servono 2 da 2,2 × 10 e 4 da 3 × 10.")
h2("elettronica", "Elettronica e cavi")
p("Le due schede arrivano montate dalla fabbrica: {cap:ordine}. Questi sono gli altri pezzi.")
tab("elettronica", "Elettronica da comprare", ["Pezzo", "Quanti", "Note", "Negozio", "Totale"], F.acquisti("elettronica"), [48, 16, 62, 26, 18], destra=(4,), centro=(1,))
nota("Due misure che decidono", "**Cavo piatto:** con la spina innestata al massimo **14,5 mm** sopra la scheda. A 16 urta le camere. Per questo va preso senza il fermo in plastica sopra. "
     "**Spina USB-C:** se la base non è corretta, la gomma deve essere al massimo **12,4 × 7,0 mm** con gli angoli tondi: {cap:difetti}.", "attento")
h2("materiali", "Stoffa, schiuma, piedini e colla")
tab("materiali", "Materiali da comprare", ["Pezzo", "Quanti", "Note", "Negozio", "Totale"], F.acquisti("materiali"), [48, 18, 60, 26, 18], destra=(4,), centro=(1,))
nota("La stoffa va provata", "Deve allungarsi **almeno del {allunga}% in tutti i versi** ed essere spessa circa 0,6 mm, da 0,45 a 0,8. La pagina del negozio non dà né l'uno né l'altro: ordina prima un campione. La tela normale per casse non va bene.", "attento")
tab("senza_prezzo", "Serve anche, ma senza prezzo letto", ["Pezzo", "Quanto", "A che cosa serve"], [
    ["Schiuma a celle chiuse da **1,5 mm**", "4 dischetti da 8 mm", "Orecchie delle camere. **Negozio non trovato**"],
    ["Silicone neutro", "Un tubetto", "Chiude il foro del cavo nelle due camere"],
    ["Ovatta di poliestere", "1,5–2 g per camera", "Dentro le camere, lontano dal cono"],
    ["Passafilo morbido, Ø 4,4 mm, foro 2,4, lungo 2,5", "2", "Tiene il cavo nel foro della camera. In gomma o TPU. **Va comprato:** non c'è un file da stampare"]], [58, 38, 74])
h2("pezzi", "Pezzi stampati")
tab("pezzi", "Pezzi da stampare", ["Pezzo", "Quanti", "Faccia sul piatto", "Supporti", "Pieno", "Piatto"], F.pezzi(), [38, 17, 42, 42, 15, 16], centro=(1, 4, 5))
tab("filamento", "Filamento per colore, prove comprese", ["Colore", "Piatti", "Peso"], F.filamento(), [90, 40, 40], destra=(2,), ultima=True)
p("Grammi calcolati dal programma di stampa ElegooSlicer, supporti compresi. Il colore è libero: conta solo che `anello_luce` lasci passare la luce.")
h2("attrezzi", "Attrezzi")
spunta("Stampante 3D con piatto da almeno 180 × 180 mm e ugello da 0,4", "Calibro", "Tester", "Meglio se hai un alimentatore da banco con limite di corrente: serve per il primo collaudo", "Saldatore a punta fine e stagno: cavi delle casse e tasto",
       "Cacciavite della forma delle tue viti, con il **gambo lungo almeno 60 mm**", "Cacciavite piatto piccolo", "Punte da trapano da **1,8, 1,9 e 2,6 mm**, da girare a mano", "Lima fine e carta vetrata da 120", "Forbici affilate e taglierino",
       "Pennarello lavabile rosso e blu, nastro di carta", "Guanti, pinzetta, un secchio d'acqua e un tubicino da 4 mm per la prova di tenuta")
h2("verificare", "Da verificare prima di pagare")
spunta("Misura della testa delle viti: al massimo 4,2 mm per quelle da 2,2.", "Allungamento e spessore della stoffa, sul campione.", "Prezzo vero della schiuma e dove trovare quella da 1,5 mm.", "Misura della gomma della spina USB-C dell'alimentatore.",
       "Cavo piatto senza fermo sopra la spina.", "Prezzo del tasto: letto solo nel riassunto di un motore di ricerca.", "Preventivo vero delle schede, con spedizione, IVA e dogana.")
# ================================================================ 4
h1("prima", "Prima di cominciare")
h2("prototipo", "Fai prima il prototipo sul banco")
p("Il prototipo è lo stesso circuito fatto con moduli già pronti, su una breadboard. Non ha una scatola. Usa gli stessi piedini delle schede vere, quindi quello che impari vale anche dopo.")
tab("prototipo", "Che cosa dimostra", ["Domanda", "Perché serve saperlo prima"], [
    ["I quattro microfoni sentono insieme, mentre suonano le casse?", "Nessuno l'ha ancora provato su questo chip. Se non funziona, le schede vanno cambiate"],
    ["Il programma toglie dai microfoni il suono delle casse?", "Senza, H-Buddy non sente la voce sopra la musica"],
    ["Il chip regge quattro microfoni, Wi-Fi e musica insieme?", "Se no, si usano tre o due microfoni"],
    ["La musica verso una cassa Bluetooth funziona?", "Se le prove non reggono si toglie dal progetto"]], [80, 90])
passi("Leggi `h-buddy/prototipo/README.md`: elenco dei pezzi, circa 175 € più le spedizioni.",
      "Segui la guida da stampare `h-buddy/prototipo/breadboard/h-buddy-breadboard.pdf`. Sono cinque blocchi, con una prova dopo ognuno.",
      "Se una prova non torna, fermati a quel blocco.")
nota("La prova che decide", "Se i quattro microfoni non danno un segnale pulito mentre suonano le casse, **non ordinare le schede**.", "pericolo")
h2("calibro", "Misura i pezzi veri")
p("Fallo con il calibro, quando arrivano i pezzi e prima di stampare la scatola.")
tab("calibro", "Misure da controllare", ["☐", "Che cosa misuri", "Nel progetto", "Limite"], [
    ["☐", "Stoffa, spessore appena schiacciata", "0,6 mm", "da 0,45 a 0,8 mm"], ["☐", "Cassa: spessore della flangia", "3 mm", "uguale"], ["☐", "Cassa: profondità dietro la flangia", "26,1 mm", "non di più"],
    ["☐", "Gomma della spina USB-C, larghezza e altezza", "–", "12,4 × 7,0 mm; con la base corretta 13,6 × 8,0"], ["☐", "Spina del cavo piatto innestata, sopra la scheda", "13 mm", "**massimo 14,5 mm**"],
    ["☐", "Tasto: altezza totale dalla scheda", "4,3 mm", "**non di più**, o resta premuto"], ["☐", "Testa delle viti da 2,2", "3,8 mm", "massimo 4,2 mm"], ["☐", "Spessore delle due schede", "1,6 mm", "da 1,44 a 1,76 mm"]], [8, 76, 32, 54], centro=(2,))
p("Se una misura è fuori limite **fermati**: va corretto il disegno del pezzo che la usa, prima di stamparlo.")
h2("difetti", "Decidi che cosa fare di fondo e base")
p("I controlli al computer hanno trovato tre punti deboli della scatola. Le schede vanno bene così. Per ogni punto hai due strade.")
tab("difetti", "I tre punti deboli", ["Pezzo", "Il problema", "Correzione del disegno", "Se stampi il pezzo com'è"], [
    ["`fondo`", "I due perni dietro bloccano la scheda principale sotto i labbri", "Labbri 0,3 mm più indietro. I due perni dietro 1,2 mm più bassi", "Lima le bave della scheda e infilala inclinata di 45–50 gradi. I labbri devono cedere di 0,2–0,3 mm: **possono rompersi**"],
    ["`base`", "La finestra della USB-C, 13,8 × 8,2 mm, è stretta e ha gli angoli molto tondi", "Finestra da circa 14,6 × 9,0 mm, angoli da 1,5", "Usa una spina con gomma fino a 12,4 × 7,0 mm e angoli da 2,5. Una da 13,6 × 8,0 passa solo se ha i **lati corti a semicerchio**"],
    ["`base`", "I denti che reggono il fondo sporgono 6,9 mm nel vuoto, a 2,7 mm dal piatto. Quello della lingua 9,1 mm", "Supporti sulla base: 61 g e 2 h 16 min, invece di 53 g e 1 h 43 min", "Guarda i denti di `prova_base`, nel piatto 1. Se sono molli o sfilacciati, **attiva i supporti**"]], [18, 48, 48, 56])
nota("La strada consigliata", "Fai correggere i disegni di fondo e finestra **prima** di stampare i piatti 3 e 5. Quel giorno ricontrolla anche questo manuale. Il 30 dicembre 2026 i file nella cartella `scatola/` sono ancora quelli da correggere.", "attento")
h2("prove", "Stampa e fai le prove")
p("Il piatto 1 contiene solo pezzi di prova, ritagliati da quelli veri: {ore_prove} e {g_prove} g. Le impostazioni sono in {cap:impostazioni}. **Usa lo stesso filamento dei pezzi veri.**")
fig("prove", "prove", "I dodici pezzi di prova.", 150)
tab("prove", "Quali pezzi vanno insieme", ["Prova", "Pezzi", "Che cosa ti serve"], [
    ["Stoffa in basso", "`prova_cupola` + `prova_anello_basso`", "Un ritaglio di stoffa, 2 viti 2,2 × 10"], ["Scatto del disco", "`prova_anello_alto` + `prova_disco`", "–"], ["Scatto della base", "`prova_base` + `prova_anello_basso`", "–"],
    ["Gancio del fondo", "`prova_fondo` + `prova_base`", "–"], ["Microfono", "`prova_microfono` + `cappuccio_x1`", "Un cerchio di stoffa"], ["Colla", "`prova_giunto_linguetta` + `prova_giunto_gola`", "Colla, carta vetrata"],
    ["Tenuta della schiuma", "`prova_tenuta_a` + `prova_tenuta_b`", "Schiuma da 3 mm, 4 viti 3 × 10"]], [38, 74, 58])
b("h", 3, "prova_stoffa", "Stoffa e viti")
passi("Avvolgi la stoffa sull'orlo di `prova_cupola`.", "Appoggia `prova_anello_basso` e avvita le 2 viti da 2,2 × 10, un giro per volta.", "Fermati quando l'anello tocca.", "Tira forte la stoffa.")
b("h", 3, "prova_scatti", "Scatti")
passi("Infila `prova_base` in `prova_anello_basso`: il braccio entra e scatta.", "Appoggia `prova_fondo` sotto `prova_base` e giralo: il gancio tira a filo.", "Premi `prova_disco` in `prova_anello_alto`: la linguetta scatta.", "Monta e smonta ogni coppia **dieci volte**.")
b("h", 3, "prova_mic", "Posto del microfono")
passi("Copri `cappuccio_x1` con un cerchio di stoffa, bordo girato sotto.", "Infilalo in `prova_microfono`: la stoffa deve restare tesa, senza pieghe e a filo.")
b("h", 3, "prova_acqua", "Colla e tenuta dell'aria, con l'acqua")
passi("Incolla `prova_giunto_linguetta` e `prova_giunto_gola` come faresti con una camera: {cap:m_casse}, dal passo della colla in poi.",
      "Aspetta il tempo scritto sulla confezione della colla.",
      "Metti la schiuma da 3 mm tra `prova_tenuta_a` e `prova_tenuta_b`. Chiudi con 4 viti da 3 × 10.",
      "Infila il tubicino nel foro da 4 mm del primo pezzo e chiudi attorno con le dita o con un po' di silicone.",
      "Immergi il pezzo e soffia **piano**.",
      "Guarda per dieci secondi: non devono uscire bolle dal giunto.",
      "Ripeti con il secondo pezzo.")
tab("leggere", "Come leggere le prove", ["Che cosa vedi", "Che cosa vuol dire", "Che cosa fare"], [
    ["La stoffa scivola", "Stoffa troppo sottile", "Mettine due strati, o cambia stoffa"], ["L'anello non arriva a battuta, o la stoffa si taglia", "Stoffa troppo spessa", "Cambia stoffa"],
    ["Una costola si spacca avvitando", "Foro sporco o vite sbagliata", "Ripulisci il foro a mano con la punta. Controlla la vite"], ["La vite gira a vuoto", "Filetto strappato", "Stringi meno. Usa le PT vere"],
    ["Uno scatto si crepa o si sbianca", "Strati che non aderiscono", "Alza la temperatura dell'ugello, abbassa la ventola, asciuga il filamento"], ["Bolle dal giunto incollato", "Colla scarsa o plastica che perde", "Carteggia meglio, cordolo continuo. Controlla che il pezzo sia pieno al 100%"],
    ["I denti di `prova_base` sono molli o sfilacciati", "Si stampano nel vuoto", "Attiva i supporti sulla `base` prima del piatto 3: {cap:nicchia}"], ["Bolle dalla schiuma", "Schiuma storta o a celle aperte", "Rimettila o cambiala"]], [54, 46, 70])
nota("Non andare avanti con una prova andata male", "I pezzi veri hanno gli stessi giunti e costano molte più ore di stampa.", "pericolo")
# ================================================================ 5
h1("ordine", "Ordina le due schede")
p("Le schede si ordinano già montate. Qui c'è la strada JLCPCB, che chiede **due ordini**, uno per scheda. PCBWay è più semplice, e sta in {cap:pcbway}. I file sono in `h-buddy/pcb/produzione/`.")
fig("schede", ["principale_3d", "comandi_3d"], "A sinistra la scheda principale, a destra quella dei comandi vista da sotto.", 160)
nota("Prima di pagare", "La scheda tecnica del modulo ESP32-S31 è ancora provvisoria: riscaricala e controlla che i piedini non siano cambiati. Se puoi, fanne montare **due**, provale, e solo dopo ordina le altre.", "attento")
h2("integri", "Controlla i file")
p("Nella cartella `h-buddy/pcb` dai questo comando. I due numeri devono essere uguali a quelli qui sotto. Se sono diversi i file sono cambiati e vanno rivisti prima di ordinare.")
b("codice", ["sha256sum produzione/*/gerber.zip"])
b("codice", [x for h, n in F.IMPRONTE for x in (n + ":", h)])
h2("modulo", "Prima il modulo ESP32-S31")
p("Il modulo si chiama `ESP32-S31-WROOM-1-N16R16V`. Il 30 dicembre 2026 JLCPCB ne aveva zero, quindi va procurato prima:")
passi("Nel sito apri *Parts Manager*, poi *Order Parts*, poi *Global Sourcing Parts*.".replace("*", ""), "Cerca `ESP32-S31-WROOM-1-N16R16V`.", "Ordinane **uno più** delle schede da montare.", "Aspetta che arrivi in magazzino: 9–15 giorni lavorativi. Solo allora ordina la scheda principale.")
h2("ordine_scheda", "La scheda nuda")
p("Carica `gerber.zip` e controlla questi campi. Quelli non citati restano come sono.")
tab("ordine_scheda", "Campi dell'ordine", ["Campo", "Principale", "Comandi"], F.ORDINE_SCHEDA, [60, 55, 55])
h2("ordine_montaggio", "Il montaggio")
tab("ordine_montaggio", "Campi del montaggio", ["Campo", "Valore"], F.MONTAGGIO, [60, 110])
p("Nel campo «PCBA Remark» copia queste frasi. Per la **principale**:")
b("codice", F.spezza(F.NOTE_ORDINE["principale"]))
p("Per i **comandi**:")
b("codice", F.spezza(F.NOTE_ORDINE["comandi"]))
h2("anteprima", "L'anteprima dei pezzi")
p("Prima di pagare il sito mostra i pezzi sulla scheda. Guardali uno per uno. Tieni la principale con la USB in basso, i comandi con il connettore in alto.")
tab("anteprima", "Dove deve stare il piedino 1, o il segno", ["Pezzi", "Posizione giusta"], F.ANTEPRIMA, [60, 110])
passi("Se un pezzo è girato, usa «Rotate» finché il punto del piedino 1 coincide.",
      "**U1, il modulo, è il più incerto:** può apparire girato o spostato di circa 3,8 mm. Chiedi conferma scritta, come dice la frase da copiare.")
h2("tasto", "Il tasto")
p("Nell'ordine JLCPCB il tasto della scheda comandi non c'è: lo saldi tu. È un Omron `B3F-4000`, 12 × 12, **alto 4,3 mm**.")
passi("Infila il tasto dalla faccia con la scritta «DIETRO».", "Controlla che sia appoggiato piatto.", "Salda i 4 piedini dall'altra faccia.")
h2("pcbway", "Oppure da PCBWay")
p("Fanno tutto loro, modulo e tasto compresi. Usa gli stessi valori di {tab:ordine_scheda}, poi «Assembly Service»:")
tab("pcbway", "Montaggio da PCBWay", ["Campo", "Valore"], F.PCBWAY, [60, 110])
p("Nelle note metti le due frasi di {cap:ordine_montaggio} e aggiungi:")
b("codice", ["SW1 is through-hole on the bottom side"])
nota("Non scambiare i file", "`cpl_jlcpcb.csv` è solo per JLCPCB, `cpl_pcbway.csv` solo per PCBWay. Le rotazioni sono diverse.", "attento")
h2("costo_schede", "Quanto costano")
tab("costo_schede", "Stima per 5 coppie da JLCPCB, in dollari", ["Voce", "Principale", "Comandi"], F.COSTI, [90, 40, 40], destra=(1, 2))
p("In tutto {cinque} $, circa {cinque_e} €. Montandone due: {due} $. Fuori dalla stima: spedizione, IVA, dogana, sponde, raggi X e sovrapprezzo per il modulo. **Fa fede il preventivo sul sito.**")
# ================================================================ 6
h1("nude", "Collauda le schede nude")
p("Fallo appena arrivano, **prima** di montarle. Niente cavo piatto e niente casse. Al primo valore fuori tabella fermati.")
h2("sponde", "Pulisci i bordi")
p("La scheda principale arriva con due strisce di scarto ai lati, le sponde. Dove si staccano restano delle bave.")
passi("Se le sponde ci sono ancora, tieni la scheda vicino al taglio e piega la sponda **verso il basso**, poco per volta. Non fare leva sull'antenna né sulla USB-C.",
      "Lima **a filo** tutto il bordo dalla parte della USB. Attento ai due tratti dove vanno i labbri del fondo: da 11,9 a 15,8 mm e da 54,4 a 57,8 mm dall'angolo dell'antenna.",
      "Lima anche i due lati, dove scattano le linguette.",
      "Togli la polvere con un pennello asciutto. **Mai aria compressa sulla scheda comandi:** rompe i microfoni.")
h2("senza_corrente", "Senza corrente")
p("Tester in ohm, puntale nero sul punto `GND`.")
tab("senza_corrente", "Prima prova: nessun corto", ["☐", "Punto", "Giusto", "Sbagliato"], F.SENZA_CORRENTE, [8, 44, 72, 46])
p("Le soglie sono stime prudenti. Scrivi i valori della prima scheda buona e usali per le altre.")
h2("con_corrente", "Con poca corrente")
p("Alimentatore da banco a 5,0 V, limite **0,2 A**, + su `USB` e − su `GND`.")
tab("con_corrente", "Seconda prova: tensioni", ["☐", "Punto", "Valore atteso"], F.CON_CORRENTE, [8, 72, 90])
fig("punti", ["principale_3d_sopra", "comandi_3d_sopra"], "I punti di prova sono i tondini gialli, con il nome accanto. A sinistra la principale, a destra i comandi.", 168)
h2("caricamento", "Carica il programma")
p("Serve un computer Linux con circa 6 GB liberi. Basta il cavo USB-C: niente adattatori.")
passi("Collega la USB-C della scheda principale al computer.",
      "Controlla che appaia la porta: `ls /dev/ttyACM0`.",
      "Apri il terminale nella cartella `h-buddy` e dai i comandi qui sotto, uno per volta. `prepara` serve **una volta sola**.",
      "Aspetta la fine. Se compare un errore non andare avanti.")
b("codice", ["cd firmware", "./alto prepara                # scarica gli strumenti, circa 6 GB", "./alto compila s31_smd        # prepara il programma", "./alto carica s31_smd banco   # lo scrive, con i comandi di prova"])
p("Se la porta non appare: tieni premuto `BOOT`, premi e lascia `RESET`, poi lascia `BOOT`. Se la porta ha un altro nome scrivilo davanti, per esempio `PORTA=/dev/ttyACM1 ./alto carica s31_smd banco`.")
nota("Scritto, ma mai provato su questa scheda", "Il programma per le schede vere per ora è **solo compilato**. Nessuna scheda lo ha ancora fatto girare.", "pericolo")
h2("prova_schede", "Un pezzo per volta")
p("Alza il limite dell'alimentatore a 1 A, oppure usa la USB. **Stacca la corrente prima di ogni collegamento.**")
passi("Collega la scheda comandi con il cavo piatto. Entra in un verso solo.",
      "**Ancora senza corrente**, tester in ohm: tra `A` della principale e `A` dei comandi circa 47 Ω. Lo stesso tra `B` e `B`.",
      "Dai corrente. Sul punto `3V3` della scheda comandi trovi tra 3,2 e 3,4 V.",
      "Apri un terminale sulla porta della scheda, a 115200. Scrivi un comando per riga, come in {tab:banco}.",
      "Stacca la corrente. Collega le casse a `CASSA SX` e `CASSA DX`, più con più. Riaccendi e prova i toni a volume basso.",
      "Lascia suonare un'ora a volume medio. U4, L1 e il modulo devono restare toccabili con un dito.",
      "Stacca tutto.")
tab("banco", "Comandi di prova", ["☐", "Scrivi", "Deve succedere"], [
    ["☐", "`scheda`", "Risponde con il nome della scheda, 16 MB di memoria flash e 16 di PSRAM"], ["☐", "`luce rosso`, poi `verde` e `blu`", "Tutte e dodici le luci cambiano colore"], ["☐", "`pulsante`", "Per 15 secondi scrive «premuto» e «rilasciato» quando usi il tasto"],
    ["☐", "`livelli 10`, parlando", "I valori di M1, M2, M3 e M4 salgono tutti e quattro"], ["☐", "`tono sinistra`, poi `tono destra`", "Suona la cassa giusta, con una nota pulita"], ["☐", "`eco`", "Quattro ritardi di pochi millesimi, simili tra loro. Nessun «non sentito»"]], [8, 62, 100])
nota("Fallo adesso, non dopo", "Una scheda difettosa si cambia facilmente ora. Dentro la scatola no.", "attento")
# ================================================================ 7
h1("stampa", "Stampa 3D")
p("Tutti i pezzi sono in **un solo file**: `scatola/stampa/h-buddy_piatti.3mf`, {n_piatti} piatti già pronti per Elegoo Centauri Carbon 2. Per una stampante Bambu ci sono cinque piatti in `scatola/stampa/bambu/`. Per le altre, i singoli pezzi in `scatola/stampa/stl/`.")
nota("Prima di stampare i piatti 3 e 5", "Dentro ci sono `base` e `fondo`, i due pezzi con i punti deboli. Decidi prima che cosa fare: {cap:difetti}.", "attento")
h2("materiale", "PETG o ASA")
tab("materiale", "I due materiali", ["", "PETG", "ASA"], F.MATERIALI, [40, 65, 65])
ul("**Per il primo H-Buddy usa il PETG.** È più facile e basta per l'uso normale.",
   "**L'ASA** serve se resta in una stanza calda, al sole, o se suona forte per ore. Vuole una stampante chiusa e si ritira di circa lo 0,5%: compensalo nel programma di stampa.",
   "`anello_luce` è in PETG naturale in ogni caso.", "I valori sono tipici. Vale prima l'etichetta del tuo filamento.")
h2("impostazioni", "Impostazioni")
tab("impostazioni", "Impostazioni già salvate nel file, per il PETG", ["Voce", "Valore"], F.IMPOSTAZIONI, [70, 100])
p("**Il pieno conta.** Camere e condotti vanno al 100%, altrimenti l'aria passa tra le pareti e i bassi spariscono.")
h2("piatti", "I piatti")
tab("piatti", "Piatti, tempi e grammi calcolati da ElegooSlicer", ["Piatto", "Nome", "Pezzi", "Filamento", "Tempo", "Grammi"], F.piatti(), [14, 32, 57, 26, 24, 17], centro=(0,), destra=(4, 5), ultima=True)
passi("Apri `h-buddy_piatti.3mf` con ElegooSlicer.",
      "Controlla i quattro filamenti: 1 grigio come la stoffa, 2 scuro, 3 bianco, 4 trasparente.",
      "**Non girare i pezzi.** Sono già dalla parte giusta.",
      "Non aggiungere supporti, tranne quelli della base se servono: {cap:nicchia}.",
      "Il piatto 1 l'hai già fatto con le prove: {cap:prove}. Stampa gli altri, uno per volta.")
fig("piatti", "anteprima_piatti", "I pezzi sui piatti. In arancione il bordo di adesione. I quadratini rossi sono zone dove non si stampa.", 170)
h2("supporti", "Dove servono i supporti")
ul("**Condotti:** solo fuori, dal piatto, alti 6 mm.", "**Gusci davanti delle camere:** solo fuori, dal piatto, sotto l'ala, alti 19 mm.", "**Tutti gli altri pezzi:** niente.", "**Bordo di adesione** da 4 mm solo su cupola e cappucci. Si toglie con il taglierino.")
h2("nicchia", "La base: denti e nicchia della USB-C")
p("Due parti della `base` si stampano nel vuoto: i **denti** che reggono il fondo, che sporgono 6,9 e 9,1 mm, e il **soffitto della nicchia**, un ponte di circa 37 mm. Per i denti il programma di stampa avvisa «floating cantilever».")
passi("Guarda i denti di `prova_base`, che sta già nel piatto 1. Devono essere pieni e diritti.", "Se sono molli o sfilacciati **attiva i supporti sulla base** prima di stampare il piatto 3: 61 g e 2 h 16 min.", "Tieni la ventola al 60% sui ponti.", "Se il soffitto della base cala, dipingi i supporti **solo dentro la nicchia**. Si tolgono da dietro.")
h2("pulizia", "Pulisci i pezzi")
passi("Togli il bordo di adesione da cupola e cappucci.", "Togli i supporti dai due condotti e dai due gusci davanti.",
      "Passa **a mano** una punta nei fori delle viti: **1,9 mm** nei fori delle viti da 2,2 × 10, **1,8 mm** in quelli da 2 × 6 e 2,2 × 8, **2,6 mm** in quelli da 3 × 10. Deve solo ripulirli.",
      "Non andare più a fondo: i fori delle casse sono **ciechi**, e una camera forata perde aria.",
      "Togli i fili di plastica dai 50 fori di ogni griglia.", "Carteggia con la 120 il giunto dei quattro gusci delle camere.", "Soffia via la polvere. Le schede devono stare lontane.")
spunta("Il tasto scorre libero dentro l'anello luce.", "I quattro cappucci entrano nelle sedi del disco.", "La faccia bianca del disco è pulita.", "Le due metà di ogni camera si chiudono senza forzare.")
# ================================================================ 8
h1("taglio", "Taglia la stoffa e la schiuma")
p("I disegni sono in scala 1:1 nelle pagine che seguono, e anche in `scatola/stoffa/cartamodello_A4.pdf`.")
nota("Mai provato su stoffa vera", "Le misure sono calcolate per una stoffa tirata di circa il {tiro}%. **Taglia prima una copia di prova** e montala sulla cupola con il solo `anello_alto`.", "attento")
passi("Stampa le due pagine dei disegni **al 100%**, senza «adatta alla pagina».",
      "Misura la riga di controllo su ogni foglio: deve essere lunga **100 mm**.",
      "Piega la stoffa in due e metti la piega sulla riga tratto-punto di {fig:cm_stoffa}.",
      "Gira il foglio finché la freccia segue il verso in cui la stoffa si allunga di più.",
      "Taglia il cerchio esterno, da **{d_stoffa} mm**, e il foro centrale, da **{d_foro} mm**.",
      "Fai i 16 taglietti da {taglietto} mm attorno al foro.",
      "Segna la riga rossa e la riga blu con i pennarelli lavabili, e le otto tacche sul bordo.",
      "Taglia i **4 cerchi da {d_mic} mm** per i microfoni. Il centro resta in vista: tienilo pulito.",
      "Taglia dalla schiuma adesiva tutti i pezzi di {tab:schiuma}.")
tab("schiuma", "Pezzi di schiuma a celle chiuse", ["☐", "Forma", "Quanti", "Spessa", "Dove va"], F.schiume(), [8, 66, 17, 19, 60], centro=(2, 3))
p("La schiuma davanti alle casse chiude l'aria: una fessura si sente nei bassi. Le cornici devono essere intere, senza salti.")
orizz()
fig("cm_stoffa", "cm_stoffa", "Stoffa della cupola, metà cartamodello in scala 1:1.", F.IMM.larga_mm("cm_stoffa"))
b("salto")
fig("cm_piccoli", "cm_piccoli", "Stoffa dei microfoni e schiuma, scala 1:1.", F.IMM.larga_mm("cm_piccoli"))
vert()
# ================================================================ 9
h1("montaggio", "Montaggio")
nota("Colori delle figure", "Grigio: già montato. **Arancione: il pezzo del passo.** Rosso: viti. Frecce blu: il movimento. In molte figure la scatola è **capovolta**, come quando ci lavori: guarda la scritta DAVANTI.")
ul("**Una vite nella plastica si stringe poco.** Fermati appena il pezzo tocca: se insisti il filetto si strappa.", "Quando rimetti una vite, girala prima **all'indietro** finché senti che cade nel suo filetto. Poi avvita.",
   "Quest'ordine è stato provato al computer: ogni pezzo passa e ogni vite si raggiunge. **Cambiandolo qualcosa non entra più.**")
h2("m_disco", "Il disco dei comandi")
fig("m_disco", "m_01", "Il disco, a faccia in giù. I numeri sono l'ordine di montaggio.", 136)
passi("Appoggia il disco a faccia in giù su un panno, con il davanti lontano da te. Il davanti lo riconosci in {fig:verso}.",
      "Infila `anello_luce`.", "Infila il `tasto`. Deve muoversi libero.",
      "Copri un `cappuccio` con un cerchio di stoffa, centrato e teso. Gira il bordo sotto e taglialo a circa {rifila} mm.",
      "Infila il cappuccio da dietro in una delle quattro sedi. Ripeti con gli altri tre.",
      "Metti una schiuma forata in fondo a ogni cappuccio, **foro su foro**.")
fig("verso", "verso_scheda", "Disco visto da sotto. Il cerchio rosso segna le **due** costoline vicine: lì entra il piolo. Negli altri tre angoli ce n'è una sola.", 150)
passi("Appoggia la scheda comandi, con il tasto verso il disco. **Il verso conta:** il connettore va dalla parte opposta alle due costoline, verso di te, come in {fig:verso}. La scritta «DAVANTI» sta dalla parte delle due costoline.",
      "Controlla ancora: i quattro fori sono uguali, quindi **la scheda si avvita anche girata male**.",
      "Metti le **4 viti da 2 × 6**. Stringile in croce, un giro per volta, senza forzare: premono i microfoni sulla schiuma.",
      "Premi il tasto venti volte: deve scattare e tornare sempre.", continua=True)
nota("I forellini dei microfoni sono delicati", "Niente colla, aghi, aria compressa o aspirapolvere: il microfono si rompe.", "attento")

h2("m_casse", "Le casse nelle camere", nuova=True)
p("Ogni camera è fatta di due gusci. Fai questi passi per la sinistra e poi per la destra.")
fig("m_casse", "m_02", "I pezzi di una camera, nell'ordine di montaggio.", 165)
passi("Infila il passafilo sul cavetto JST. Poi passa i due fili nudi nel foro del **guscio dietro**, da fuori verso dentro. Il connettore resta fuori: dal foro non passa.",
      "Salda i fili alla cassa: quello del piedino 1 sul `+`, quello del piedino 2 sul `−`. **Guarda i numeri, non i colori.** Fuori devono restare circa 15 cm di cavo.",
      "Attacca la schiuma quadrata da 2 mm attorno al foro del guscio davanti.",
      "Infila la cassa nel guscio.",
      "Avvita **4 viti da 3 × 10**, in croce, senza forzare. I fori sono ciechi.",
      "Metti 1,5–2 g di ovatta nel guscio dietro, **lontano dal cono** della cassa.",
      "Prova a chiudere i due gusci **senza colla**. Devono combaciare.",
      "Finestra aperta e guanti. Mescola l'epossidica e riempi la gola del guscio davanti con un cordolo **continuo**: {fig:giunto}. Con l'ASA va bene anche ASA sciolto in acetone.",
      "Chiudi i gusci e tienili premuti con il nastro finché la colla è dura. Il tempo è sulla confezione.",
      "Spingi il passafilo nel foro e riempi di silicone attorno al cavo. Lascia asciugare.",
      "Scrivi «SX» o «DX» sul cavo.")
fig("giunto", "giunto", "Il giunto tra i due gusci, tagliato e visto dall'alto: la linguetta entra nella gola piena di colla.", 80)
h2("m_tenuta", "Prova di tenuta delle camere")
nota("Una camera che perde rovina i bassi", "Adesso si ripara. Dopo no. Aspetta che colla e silicone siano asciutti.", "attento")
passi("Premi la membrana della cassa **piano e dritta**, con due dita sul bordo del cono.", "Lasciala: deve tornare **lentamente**.", "Se torna di scatto c'è una perdita. Passa acqua e sapone lungo il giunto e attorno al cavo, senza bagnare la cassa, e cerca le bolle mentre premi.",
      "Asciuga, chiudi la perdita con colla o silicone e ripeti.", "Quando è a posto, attacca la cornice di schiuma da 3 mm sul bordo della cassa.")
spunta("La camera sinistra tiene.", "La camera destra tiene.", "Hai usato 4 viti da 2 × 6 e 8 viti da 3 × 10: 12 in tutto.")

h2("m_anello_alto", "La stoffa in alto", nuova=True)
fig("m_stoffa", "m_03", "Anello alto, stoffa e viti.", 138)
passi("Metti `anello_alto` dentro la cupola, **da sotto**. Va messo adesso: dopo non passa più. Il piolo sta davanti, a **destra** di chi ascolta. Non avvitarlo ancora.",
      "Stendi la stoffa sulla cupola, con la **riga blu sulla cresta**.",
      "Porta il bordo del foro dentro la bocca e sotto, tra cupola e anello. Fermalo con pezzetti di nastro.",
      "Capovolgi la cupola. Metti le **8 viti da 2,2 × 10**, solo appoggiate. Serve il cacciavite lungo.",
      "Stringile in croce, un giro per volta. Fermati quando l'anello tocca.",
      "Togli il nastro.")
fig("blocchi_alto", "blocco_alto", "La bocca in sezione: la stoffa, in rosso, resta stretta tra cupola e anello alto.", 112)
h2("m_condotti", "I due condotti")
p("Portano il suono dalla cassa alla griglia. Vanno messi prima dell'anello basso, altrimenti non entrano.")
fig("m_condotti", "m_04", "Condotti, cupola capovolta.", 138)
passi("Attacca la schiuma da 3 mm sul **bordo curvo** di ogni condotto. Non devono restare fessure.", "Tieni la stoffa sollevata, aperta attorno alla cupola.", "Togli la carta e premi il primo condotto contro la cupola, **centrato sui fori** della griglia.", "Fai lo stesso con il secondo.", "Guarda dall'esterno: tutti i fori devono finire dentro il condotto.")
h2("m_anello_basso", "La stoffa in basso", nuova=True)
fig("m_basso", "m_05", "Anello basso, cupola capovolta.", 138)
passi("Tira la stoffa dalle otto tacche, a coppie opposte. La **riga rossa** deve arrivare sull'orlo.",
      "Appoggia `anello_basso`. Le due **tacche larghe vanno davanti**, attorno ai condotti.",
      "Premi: i due ganci elastici scattano sotto le griglie e tengono lì la stoffa.",
      "Metti le **8 viti da 2,2 × 10**, in croce, un giro per volta.",
      "Se la stoffa fa una piega allenta, tira e ristringi.",
      "Stringi finché l'anello tocca. Taglia la stoffa che avanza.")
fig("blocchi_basso", "blocco_cupola", "L'orlo in sezione: salendo, l'anello basso tira la stoffa e la stringe.", 112)
spunta("La stoffa è tesa e senza pieghe.", "Le due griglie sono coperte.", "Tirando, la stoffa non scivola.", "Hai usato altre 16 viti: 28 in tutto.")

h2("m_camere", "Le due camere", nuova=True)
fig("m_camere", "m_06_sotto", "Le camere salgono da sotto, tenute un po' verso il centro.", 104)
passi("Metti una rondella di schiuma da 1,5 mm sulle due orecchie davanti di ogni camera.",
      "Fai salire la camera sinistra tenendola **3 mm verso il centro**.",
      "Arrivata in cima, spingila **in avanti** contro il condotto. La schiuma si schiaccia, e solo allora i fori si allineano.",
      "Tienila premuta. Dalla bocca, in alto, metti **una vite da 2,2 × 8**: {fig:m_bocca}.",
      "Fai lo stesso con la camera destra.",
      "Da sotto, metti le **4 viti da 2,2 × 10**, due per camera.",
      "Al buio, metti una luce dietro la griglia: tra schiuma e cassa non deve passare luce.")
fig("m_bocca", "m_06_bocca", "Prima le due viti in alto, dalla bocca. Con il disco montato non si raggiungono più.", 92)
spunta("I cavi delle casse escono dietro, liberi.", "Hai usato altre 6 viti: **{n_viti} in tutto**. Non ne servono più.")

h2("m_prova", "Prova tutto prima di chiudere il disco", nuova=True)
nota("È l'ultima occasione", "Dal prossimo paragrafo disco, camere e stoffa **non si riaprono più senza rischiare di rompere le linguette**. Non saltare questa prova.", "pericolo")
passi("Capovolgi il disco finito su un panno, accanto alla cupola.",
      "Appoggia la scheda principale su un cartone asciutto. Niente metallo sotto o vicino.",
      "Innesta il cavo piatto sul disco e sulla scheda principale.",
      "Innesta le casse: «SX» su `CASSA SX`, «DX» su `CASSA DX`.",
      "Collega la USB-C e rifai tutte le prove di {tab:banco}, a volume basso.",
      "Alza un poco il volume e ascolta: niente ronzii, niente soffi dalle griglie.",
      "Carica ora il programma normale: `./alto carica s31_smd`.",
      "Stacca la USB. Sfila le casse e il cavo piatto **solo dalla scheda principale**.")
spunta("Sentono tutti e quattro i microfoni.", "Suonano tutte e due le casse, dalla parte giusta.", "Le dodici luci si accendono.", "Il tasto risponde ogni volta.")

h2("m_chiudi_disco", "Chiudi il disco")
fig("m_chiudi_disco", "m_07", "Il disco scende con il cavo piatto già innestato.", 138)
passi("Controlla di nuovo {cap:m_prova}. Hai spuntato tutto?",
      "Fai scendere il cavo piatto nel pozzo **dietro** le camere.",
      "Appoggia il disco. Il piolo dell'anello alto entra tra le due costoline: c'è **un verso solo**. Se resta alzato, giralo, non forzarlo.",
      "Premi sul bordo, a giro, finché scattano le sei linguette.", "Il disco deve essere a filo tutto attorno.")
h2("m_base", "La base", nuova=True)
fig("m_base", "m_08", "Base, scatola capovolta.", 138)
passi("Capovolgi la scatola su un panno.", "Appoggia la base: la **nicchia della USB va dietro**, dalla parte opposta alle casse.", "I cinque bracci entrano nelle finestre dell'anello. Premi sopra ognuno finché scatta.")
h2("m_scheda", "La scheda principale nel fondo", nuova=True)
fig("m_scheda", "m_09", "Scheda e fondo. La USB-C guarda dietro.", 138)
nota("Qui c'è un difetto noto", "Con il `fondo` corretto la scheda entra inclinata di circa 15 gradi, senza forzare. Con quello **non corretto** serve inclinarla di 45–50 gradi, e i due labbri devono cedere un poco: {cap:difetti}.", "attento")
passi("Controlla che i bordi della scheda siano limati **a filo**.",
      "**Non spingere mai la scheda diritta verso il basso:** i labbri dovrebbero cedere di 0,8 mm e si rompono.",
      "Tieni la scheda inclinata, con la USB-C in basso: circa 15 gradi con il fondo corretto, 45–50 con l'altro.",
      "Infila il bordo della USB-C **sotto i due labbri**.",
      "Abbassa piano il lato davanti. I quattro perni di plastica entrano nei quattro fori.",
      "Premi davanti finché scattano le due linguette.",
      "**Se non entra, non forzare.** Toglila e abbassa con la lima i due perni dietro, fino a 1,2 mm. È metà della correzione e non è stata provata: se non basta va ristampato il fondo corretto.",
      "Incolla i due dischetti di schiuma sugli appoggi alti.")
nota("Mai una vite di metallo", "Nel foro accanto all'antenna va solo il perno di plastica. Il metallo entro 15 mm indebolisce il Wi-Fi.", "attento")
h2("m_fondo", "Chiudi il fondo", nuova=True)
fig("m_fondo", "m_10", "Fondo, scatola capovolta.", 128)
passi("Tieni il fondo aperto accanto alla scatola.", "Innesta il cavo piatto su `CAVO COMANDI`. La spina non deve superare 14,5 mm.", "Innesta le casse: «SX» su `CASSA SX`, «DX» su `CASSA DX`.", "Tieni i cavi **lontani dall'antenna**, dalla parte opposta della scheda.",
      "Collega la USB-C un momento: la luce si accende. Stacca.",
      "Appoggia il fondo girato di circa **6 gradi** in senso antiorario. Nessun cavo deve restare schiacciato.",
      "Premilo a filo e giralo in **senso orario**, visto da sotto, finché la lingua **scatta**. All'inizio può sfregare un poco vicino alla nicchia della USB.",
      "Pulisci le quattro sedi e incolla i piedini.",
      "Infila la spina USB-C nella nicchia: deve entrare **fino in fondo** senza forzare.")
spunta("Il fondo è a filo e non gira più.", "Scuotendo piano non balla niente.", "La spina USB-C è entrata tutta.", "Sul tavolo non dondola.")
# ================================================================ 10
h1("programma", "Programma e primo accesso")
nota("Che cosa aspettarsi", "Pagina, comandi e luci sono quelli scritti nel programma. **Nessuna scheda vera li ha ancora provati:** vai passo per passo. Che cosa manca è in {cap:nonfa}.", "pericolo")
p("Il programma l'hai già caricato: {cap:caricamento} e {cap:m_prova}. È nostro, in C++, e ha una pagina web per le impostazioni.")
h2("accesso", "Primo accesso")
nota("Fallo subito", "Finché non finisci la guida la rete di H-Buddy è aperta: chi è vicino può entrarci.", "attento")
passi("Collega l'alimentatore. La luce respira in blu: è pronto da configurare.",
      "Sul telefono collegati alla rete Wi-Fi **`H-Buddy-XXXX`**. Non ha password.",
      "Se la pagina non si apre da sola, scrivi `http://192.168.4.1` nel browser.",
      "Passo 1 di 3: scegli il Wi-Fi di casa e scrivi la sua password. Deve essere una rete a **2,4 GHz**.",
      "Passo 2 di 3: dai un nome, per esempio Cucina.",
      "Passo 3 di 3: scegli la password della pagina, almeno 8 caratteri, **diversa** da quella del Wi-Fi. Premi «Collega».",
      "Rimetti il telefono sul Wi-Fi di casa. Apri l'indirizzo mostrato, del tipo `http://h-buddy-xxxx.local`.")
fig("pagina", ["w_guida", "w_casa"], "La pagina web: prima configurazione e pagina iniziale. I dati sono di esempio.", 96)
h2("abbina", "Collegare l'assistente")
p("Serve un'integrazione di Home Assistant che segua il protocollo. Quella di riferimento è privata e **non è ancora pubblicata**: senza, salta questo paragrafo e H-Buddy resta senza voce.")
passi("Nella pagina apri «Assistente di casa», scrivi l'indirizzo di Home Assistant, per esempio `https://casa.example.org`, e premi «Salva».",
      "Fatti dare il codice di sei cifre. Vale **5 minuti**.",
      "In Home Assistant apri le opzioni dell'integrazione «{ha_nome}», voce «{ha_abbina}», e scrivi il codice.",
      "Nella stessa finestra ci sono i **sei interruttori, tutti accesi**. Spegni quelli che non vuoi: {cap:cap_permessi}.",
      "Torna alla pagina: deve dire «Collegato e pronto».")
h2("prove_base", "Prove di base")
p("Si fanno dalla pagina web. «Che cosa sente» mostra una barra per ogni microfono: **Sinistra** è M1, **Destra** è M2, **Davanti** è M3, **Dietro** è M4.")
tab("prove_base", "Prove di base", ["☐", "Prova", "Risultato giusto"], [
    ["☐", "Apri «Stato e riavvio»", "«Tutto a posto» e il tempo acceso sale senza ripartire"],
    ["☐", "Guarda «Che cosa sente» e gratta piano la stoffa vicino a M1", "Si muove «Sinistra», più delle altre"],
    ["☐", "Lo stesso vicino a M2, M3 e M4", "Si muove ogni volta la barra giusta"],
    ["☐", "Volume basso, poi «Suono e microfoni» e «Prova il suono»", "Il suono è pulito"],
    ["☐", "Alza il volume un po' per volta", "Nessun ronzio, nessuna distorsione, nessun riavvio"],
    ["☐", "Premi il tasto", "La luce diventa blu fissa: ascolta"],
    ["☐", "Premi «Parla» nella pagina web", "Lo stesso, con il suono di inizio"],
    ["☐", "Di' «Okay Nabu»", "Lo stesso, senza tasto"],
    ["☐", "Mentre risponde di' ancora «Okay Nabu»", "Si ferma e ascolta la domanda nuova"],
    ["☐", "Tieni premuto il tasto finché la luce diventa rossa, dopo 3 secondi, e lascialo", "Un suono diverso, luce rossa tenue, barre a zero. «Parla» non ascolta e lo dice"],
    ["☐", "Stacca e riattacca la corrente", "I microfoni sono ancora spenti"],
    ["☐", "Tieni di nuovo il tasto 3 secondi", "Torna ad ascoltare"]], [8, 80, 82])
h2("uso", "Parola, tasto e luce")
ul("**Parola di attivazione:** «Okay Nabu». Nella pagina si può scegliere «Hey Jarvis».",
   "**Per interrompere una risposta:** ripeti la parola di attivazione, oppure premi il tasto. **Parlare e basta non lo ferma.**")
tab("pressione", "Il tasto", ["Tenuto per", "Quando lo lasci"], [
    ["Meno di 3 secondi", "Parla o ferma, come scelto nella pagina"], ["Da 3 a 6 secondi", "Spegne o riaccende i microfoni. La luce diventa rossa o verde quando è ora di lasciare"],
    ["Da 6 a 10 secondi", "Niente. La luce lampeggia rossa per avvisare"], ["**10 secondi**", "**Cancella tutte le impostazioni**, senza aspettare che lo lasci"]], [50, 120])
tab("luce", "Che cosa dice la luce", ["Luce", "Significato"], [
    ["Blu che respira", "Da configurare"], ["Arancio lento", "Senza rete, o assistente non collegato"], ["Spenta", "A riposo"], ["Blu fisso", "Ascolta"], ["Viola", "Pensa"], ["Verde", "Parla"],
    ["Rosso tenue fisso", "Microfoni spenti"], ["Rosso che lampeggia", "Hai chiesto di ascoltare, ma i microfoni sono spenti"], ["Rosso forte", "Errore"], ["Bianco veloce", "Si sta aggiornando"]], [60, 110])
h2("muto", "Spegnere i microfoni")
tab("muto", "Tre modi, lo stesso effetto", ["Da dove", "Che cosa fai"], [
    ["H-Buddy", "Tieni premuto il tasto **3 secondi**. Senti un suono diverso"],
    ["Pagina web", "Il pulsante «Spegni i microfoni» nella pagina iniziale"],
    ["Home Assistant", "L'interruttore «Microfoni»: acceso vuol dire che ascolta"]], [60, 110])
p("Restano spenti anche dopo un riavvio. L'assistente può spegnerli se glielo chiedi, ma **non può riaccenderli a voce**: a microfoni spenti nessuno può averglielo chiesto.")
nota("È un comando del programma, non uno stacco elettrico", "Il programma ferma i microfoni e butta l'audio. Però i microfoni restano collegati: ti fidi del programma. **Per essere certo che non ascolti, stacca il cavo USB-C.** È anche l'unico modo di spegnere H-Buddy.", "attento")
h2("parla", "Il tasto virtuale «Parla»")
p("Fa **la stessa cosa** di una pressione breve del tasto vero. A riposo comincia ad ascoltare e abbassa la musica. Mentre ascolta annulla. Mentre pensa o parla lo ferma.")
tab("parla", "Dove si trova", ["Da dove", "Che cosa premi"], [
    ["Pagina web di H-Buddy", "Il pulsante grande nella pagina iniziale"],
    ["Home Assistant", "Il pulsante «Parla» sul dispositivo «H-Buddy». Si può usare anche in un'automazione"],
    ["MQTT, se lo hai acceso", "Il pulsante che compare da solo in Home Assistant"]], [60, 110])
ul("**Il muto vince sempre.** A microfoni spenti il tasto virtuale non ascolta, e te lo dice.",
   "**Si vede e si sente.** Quando parte a distanza l'anello si accende e c'è un suono di inizio. Non si possono spegnere: chi è nella stanza lo deve sapere.",
   "**Non cancella niente.** Il ripristino con 10 secondi di pressione funziona solo sul tasto vero.",
   "L'assistente non può premere «Parla» da solo.")
h2("aggiornare", "Aggiornare senza aprire la scatola")
passi("Sul computer, nella cartella `firmware`, dai `./alto compila s31_smd`.",
      "Nella pagina web apri «Aggiornamento» e scegli il file `firmware/build/s31_smd-vera/h-buddy-s31_smd.bin`.",
      "Non togliere corrente finché la luce è bianca.",
      "Aspetta che riparta. Se entro 5 minuti qualcosa non va, torna da solo alla versione di prima.")
h2("nonfa", "Che cosa resta da provare")
p("Niente di questo elenco è mai stato provato su una scheda con l'ESP32-S31:")
spunta("Il caricamento dal cavo e il primo accesso.", "La lettura dei quattro microfoni insieme alle casse.", "L'allineamento tra quello che esce dalle casse e quello che sentono i microfoni: serve a togliere l'eco.",
       "ESP-SR, il programma di Espressif che pulisce la voce.", "Se il processore regge quattro microfoni insieme a Wi-Fi, musica e Bluetooth. Se no, in «Suono e microfoni», voce «Microfoni usati», se ne scelgono 3 o 2.", "Musica dal Wi-Fi e uscita Bluetooth.", "Il collegamento con Home Assistant, i comandi di casa, i sei interruttori e la ricerca su internet.")
p("I tempi con cui la musica si abbassa e risale sono misurati **al computer**, non sulla scheda. L'elenco di che cosa può e non può fare è nel {cap:capacita}.")
h2("rischi", "Da sapere sulla sicurezza")
ul("La pagina web usa http: la password passa in chiaro nella rete di casa. Non aprire la pagina verso internet.",
   "Chi ha la password della pagina può caricare un altro programma.",
   "Le password di Wi-Fi e MQTT sono salvate in chiaro nella scheda. Prima di dare via H-Buddy tieni il tasto 10 secondi per cancellare tutto.",
   "**MQTT, se lo accendi, viaggia in chiaro:** la sua password e i comandi passano nella rete senza cifratura. Chi può scrivere sul server MQTT può riaccendere i microfoni spenti e far partire l'ascolto.",
   "Se il Wi-Fi di casa manca per 5 minuti, H-Buddy apre una rete di riserva **senza password**. Lì la password della pagina passa in chiaro: **non entrare nella pagina se ci sono estranei vicino**.",
   "Il blocco dopo le password sbagliate ricorda solo **8 indirizzi**: chi è nella rete di casa e ne usa di più può aggirarlo.")
# ================================================================ 11
h1("finale", "Controlli finali, problemi e manutenzione")
h2("lista", "Lista finale")
p("**La scatola**")
spunta("La stoffa è tesa, senza pieghe e senza colla in vista.", "Il disco è a filo e il tasto scatta.", "Hai usato {n_viti} viti.", "Il fondo non gira più e i piedini sono incollati.", "La spina USB-C entra tutta e non preme sulla scatola.")
p("**Il suono e la voce**")
spunta("Suonano tutte e due le casse e fanno sentire la stessa cosa.", "Non ronza niente, nemmeno a volume alto.", "Si muovono le barre di tutti e quattro i microfoni.", "Con i microfoni spenti l'anello è rosso e le barre stanno a zero.",
       "Si ferma quando ripeti «Okay Nabu» e quando premi il tasto.", "Il Wi-Fi resta collegato nella stanza in cui starà.", "A volume pieno, per un minuto, non si riavvia.", "**Dopo due ore di musica la plastica non è molle e la nicchia della USB non scotta.**")
h2("problemi", "Problemi comuni")
tab("problemi", "Che cosa controllare", ["Che cosa succede", "Causa probabile", "Che cosa fare"], [
    ["Non si accende", "Spina non entrata fino in fondo, o alimentatore debole", "Usa una spina con la gomma più piccola: {cap:difetti}. Alimentatore da 5 V 3 A"],
    ["Il computer non vede la scheda", "Cavo solo per la carica, o programma bloccato", "Cambia cavo. A scatola aperta usa `BOOT` e `RESET`: {cap:caricamento}"],
    ["Si riavvia quando il suono è forte", "L'alimentatore non regge", "Prova un altro alimentatore da 3 A"],
    ["Luci, tasto e microfoni sono tutti morti", "Cavo piatto sfilato", "Apri il fondo e premi la spina su `CAVO COMANDI`"],
    ["Una cassa tace", "Cavetto sfilato", "Apri il fondo e premi la spina su `CASSA SX` o `CASSA DX`"],
    ["Tutti i microfoni tacciono, le luci no", "Microfoni spenti dal programma", "Se l'anello è rosso tieni il tasto 3 secondi"],
    ["Tacciono insieme M1 e M2, oppure M3 e M4", "Un filo dei dati interrotto: `A` per la prima coppia, `B` per la seconda", "Cambia il cavo piatto. Misura come in {cap:prova_schede}"],
    ["Un microfono sente poco", "Stoffa o schiuma davanti al foro", "Nel programma usa meno microfoni. Per ripararlo va aperto il disco: vedi {cap:riaprire}"],
    ["Il Wi-Fi è debole", "Cavi vicini all'antenna", "Apri il fondo e spostali di almeno 15 mm"],
    ["Pochi bassi, o soffi", "Una camera o un condotto perde aria", "Si ripara solo aprendo le camere. In {cap:m_tenuta} c'è la prova da non saltare"],
    ["Ronza a certe note", "Vite lenta, o cavo che vibra", "Apri il fondo e controlla le 4 viti sotto le camere. Guarda se un cavo tocca una camera"],
    ["Il fondo torna indietro da solo", "La lingua non è scattata, o si è rotta", "Giralo fino allo scatto. Se è rotta ristampa `fondo`"]], [50, 50, 70])
h2("calore", "Quanto può scaldare")
nota("Sono stime, con un errore possibile del 30%", "Nessuno ha ancora misurato la temperatura dentro un H-Buddy vero.", "attento")
tab("calore", "Temperatura dentro, in una stanza a 30 °C", ["Uso", "Dentro", "Che cosa vuol dire"], [
    ["Normale", "circa 52 °C", "Il PETG regge, ma con meno margine"], ["Luce e volume al massimo, senza pause", "circa 63 °C", "Il PETG comincia ad ammorbidirsi: serve l'ASA"]], [62, 30, 78])
ul("Tienilo lontano da sole, termosifoni e fornelli.", "Non coprirlo e lascia libere le feritoie sotto e dietro.", "Il progetto chiede di limitare la luce al 50%. Il programma delle schede vere la ferma già al **{luce_max}%** del massimo: non alzarla.",
   "Per musica forte e lunga stampa in ASA, oppure manda la musica a una cassa Bluetooth.", "Se la base si deforma, o il fondo balla, spegni e ristampa in ASA.")
h2("riaprire", "Riaprire la scatola")
p("**Riaprila il meno possibile.** I filetti nella plastica e gli scatti reggono poche volte.")
tab("riaprire", "Che cosa si può riaprire", ["Pezzo", "Si può?", "Come"], [
    ["`fondo`", ("Sì", "D9EFDF"), "Lingua a scatto. Si aprono così scheda principale e connettori"], ["Scheda principale", ("Sì, poche volte", "FFF0CC"), "Due linguette e due labbri"], ["`base`", ("Sì, poche volte", "FFF0CC"), "Cinque bracci, da dentro"],
    ["Disco, microfoni, tasto", ("Non in modo provato", "F8DAD7"), "Le sei linguette sono coperte dalle camere"], ["Camere e casse", ("No", "F8DAD7"), "Le due viti in alto sono coperte dal disco. I gusci sono incollati"], ["Stoffa", ("No", "F8DAD7"), "Servono via disco e camere"]], [46, 36, 88])
b("h", 3, "apri_fondo", "Aprire il fondo")
passi("Scollega la USB e capovolgi H-Buddy su un panno.", "Trova la **fessura della lingua**: {fig:lingua}, a destra.", "Con il cacciavite piatto **tira giù la lingua**, cioè verso di te.", "Tenendola giù, gira il fondo in **senso antiorario** di circa 6 gradi.", "Solleva il fondo **piano**: i cavi sono ancora attaccati.", "Sfila il cavo piatto e le due casse, tirando le spine e mai i fili.")
fig("lingua", "gancio_e_lingua", "A sinistra un gancio del fondo sotto il suo dente. A destra la lingua a scatto e la fessura per il cacciavite.", 165)
b("h", 3, "apri_scheda", "Togliere la scheda principale")
passi("Apri con un'unghia le due linguette davanti, una per volta.", "Alza il lato davanti della scheda.", "Sfilala dai due labbri. Non tirare sull'antenna.")
b("h", 3, "apri_base", "Togliere la base")
passi("Togli prima il fondo.", "Da dentro, spingi un braccio **verso l'esterno** finché si sgancia.", "Tieni sollevato quel lato e passa al braccio vicino.")
h2("stoffa_pulizia", "Pulire la stoffa")
p("La stoffa non si toglie per lavarla. Puliscila da montata.")
passi("Scollega la USB.", "Passa una spazzola morbida e asciutta.", "Per una macchia usa un panno **appena umido**, senza bagnare le griglie.", "Fai asciugare del tutto prima di riaccendere.", "**Mai aspirapolvere o aria compressa sul disco:** i microfoni si rompono.")
h2("limiti", "Limiti noti")
ul("**Uso.** Che cosa può e non può fare è nel {cap:capacita}.",
   "**Volume.** A un metro il massimo è circa 76 dB per cassa (calcolo). Va bene per ascoltare in cucina, non per una festa.",
   "**Bassi.** Sotto circa 200 Hz calano in fretta: è il limite di una cassa da 45 mm.",
   "**Quattro microfoni.** Chiedono molto calcolo. Se il chip non regge, il programma ne usa 3 o 2.",
   "**Consumo.** Al massimo circa 0,85 A per il prototipo (calcolo). La scheda vera si limita da sola tra 1,6 e 1,8 A. L'alimentatore deve essere da 5 V 3 A.",
   "**Voce e privacy.** La domanda va all'integrazione di Home Assistant: quella di riferimento la fa trascrivere a un servizio in cloud. Spegnere i microfoni è un comando del programma: per la certezza stacca il cavo.")
h2("dubbi", "Dubbi ancora aperti", nuova=True)
p("Li scioglie solo il primo H-Buddy costruito. Segna qui che cosa trovi.")
tab("dubbi", "Che cosa non sappiamo", ["☐", "Dubbio", "Quando si scopre"], [
    ["☐", "Temperatura vera dentro la scatola", "Dopo due ore di musica"], ["☐", "Tenuta delle camere incollate", "{cap:prova_acqua} e {cap:m_tenuta}"], ["☐", "Resistenza di scatti e ganci: con strati che aderiscono male alcuni margini scendono sotto 1", "{cap:prova_scatti}"],
    ["☐", "Quante volte reggono i filetti nella plastica", "Rimettendo la stessa vite nel pezzo di prova"], ["☐", "I denti della base e il soffitto della nicchia", "Guardando `prova_base`, poi la `base`"], ["☐", "Forza e durata della schiuma", "Dopo qualche mese"],
    ["☐", "Le misure della stoffa", "Con la copia di prova: {cap:taglio}"], ["☐", "La scheda nel fondo: labbri, linguette, bave", "{cap:m_scheda}"], ["☐", "I quattro microfoni e l'eco", "{cap:prototipo}"], ["☐", "Caduta e uso ripetuto", "Mai calcolati e mai provati"]], [8, 102, 60])
tab("scatti", "Scatti e ganci: margini stimati, tra parentesi quelli di una stampa scadente", ["Prova", "Carico e corsa, PETG", "PETG", "ASA"], F.SCATTI, [58, 52, 30, 30], centro=(2, 3))
p("Un margine di 1 vuol dire che si rompe proprio a quel carico. Il progetto chiede almeno 1,2 per gli scatti e 2 per lo strappo del fondo. A 55 °C il fondo scende a 1,6 in PETG. **La resistenza vera può essere da metà a più del doppio.**")
# ================================================================ 12
h1("stampo", "Se un giorno si fa con lo stampo")
p("La stessa scatola è pensata anche per lo stampaggio a iniezione, quello dei prodotti in serie. Stessi pezzi, stessi incastri, stesse viti e stesse schede. Per un solo H-Buddy non serve: gli stampi hanno senso per tante copie.")
nota("È un'idea, non un progetto pronto", "Nessuno stampo è stato fatto. Non c'è una simulazione di come la plastica riempie lo stampo o si ritira. **Prima di ordinare uno stampo serve il controllo di una persona qualificata.**", "pericolo")
h2("stampo_cambia", "Che cosa cambia")
tab("stampo", "Il materiale di ogni pezzo", ["Pezzo", "Materiale da stampo"], F.STAMPO, [85, 85])
ul("**Le camere non si incollano:** i due gusci si saldano a ultrasuoni, sulla stessa linguetta a V. Linguetta e gola le rivede chi salda.",
   "**Le pareti** sono da 2,4–2,5 mm, le nervature da 1,3–1,9, il minimo è 0,8.",
   "**I fianchi sono inclinati** di 0,5–1 grado, così il pezzo esce dallo stampo.",
   "**Gli spigoli interni vivi** di disco, base e fondo vanno raccordati a 0,3–0,5 mm: lì i margini sono incerti.")
h2("stampo_sotto", "I punti difficili")
p("Un sottosquadro è una sporgenza che trattiene il pezzo nello stampo.")
tab("sottosquadri", "Sottosquadri rimasti", ["Pezzo", "Area, mm²", "Che cosa resta"], F.SOTTOSQUADRI, [66, 28, 76], centro=(1,))
p("Il punto da discutere con lo stampista è il **disco**: i suoi sei tratti di cordolo chiedono dei sollevatori, oppure uno strappo di circa l'1,5%.")
h2("stampo_dubbi", "Prima di parlare con uno stampista")
spunta("Il primo H-Buddy stampato in 3D funziona, scalda poco e suona bene.", "I punti deboli di {cap:difetti} sono corretti nei disegni.", "Fondo, disco e base sono stati ricalcolati nel materiale vero.",
       "Qualcuno ha guardato le regole per vendere: H-Buddy non ha certificazione CE né prove radio.")
