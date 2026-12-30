# Le due schede entrano nella scatola?

**Sì: per la scatola, le schede si possono ordinare così come sono.** Prima di stampare fondo e base conviene correggere due punti **della scatola** (righe 2 e 5).
Controllo del 30/12/2026, solo al computer: niente è stato costruito o provato.

**Come.** Gli STEP veri di `pcb/meccanica/` messi nella posizione di `step/assieme.step`. Urti e distanze misurati sui solidi, triangolati a 0,01–0,02 mm. Movimenti rifatti a passi di 0,25–1 mm e 0,2–0,5 gradi. Contorni, fori e piste letti dai file KiCad. I numeri principali si rifanno con `strumenti/verifica_schede.py`. Microfoni, amplificatori, tasti piccoli, presa USB-C e connettori delle casse sono solidi semplici nostri, con lo stesso ingombro dei pezzi (`pcb/modelli.py`).

## Esito

| # | Punto | Misura | Esito |
|---|---|---|---|
| 1 | Schede ferme al loro posto | nessun urto. Principale: 2,5 mm dalla base, 6,0 dalle camere. Comandi: 0,15 dall'anello luce, 0,8 dalle viti alte delle camere, 1,1 dalle camere | OK |
| 2 | **Principale nel fondo: perni, labbri, linguette** | con i pezzi rigidi **non entra**: i due perni dietro la bloccano sotto i labbri | OK con nota, **correggere il fondo** |
| 3 | Fondo che sale e gira di 6,3 gradi | tocca solo la lingua a scatto, come voluto. Minimo 0,21 mm tra l'angolo della scheda (USB, lato antenna) e la base | OK |
| 4 | Disco che scende con la scheda comandi | toccano solo gli scatti del disco. Scheda e spina piatta: almeno 0,8 mm | OK |
| 5 | **Spina USB-C** | finestra 13,8 × 8,2 mm con angoli tondi di circa 4 mm. Una gomma 13,6 × 8,0 passa **solo se ha i lati corti a semicerchio**, con 0,06–0,09 mm di aria | OK con nota, **allargare la base** |
| 6 | Antenna, richiesti 15 mm dal metallo | viti 20,4 · cavo piatto 24,9 · spina USB 27,7 · casse 55,6. I perni sono di plastica | OK |
| 7 | Microfoni | foro, schiuma e cappuccio in asse entro 0,01 mm. Schiuma da 2 chiusa a 1,4. Il cappuccio appoggia fino a 4,49 mm dal centro, la via più vicina è a 4,62 | OK |
| 8 | Luci | le 12 finestre coincidono. Luce 0,9 mm sotto l'anello, che copre 2,4 dei 3,4 mm della finestra | OK |
| 9 | Tasto | aria a riposo 0,1 mm; corsa fino a fine battuta 0,95; il cappuccio può salire di 0,69 | OK |
| 10 | Connettori delle casse J4, J5 | 13,7 mm liberi davanti a J4 e di più a J5; 10 mm sopra | OK |
| 11 | Cavo piatto | vedi sotto: spina senza fermo sopra, alta al massimo 14,5 mm dalla scheda | OK con nota |
| 12 | Bave delle sponde fino a 0,3 mm | toccano labbri, linguette e, dietro, anche la base | OK con nota: **limare** |

## Le due correzioni, tutte dalla parte della scatola

**Fondo (riga 2).** Le istruzioni dicono: bordo dietro sotto i labbri, fori sui perni, poi premi davanti. Ma i labbri coprono 1 mm di scheda e i perni sono 3,5 mm più avanti, alti 2 mm. Provata ogni posizione in sezione:

| Fondo | Scheda da 1,6 mm |
|---|---|
| com'è, senza piegare niente | non entra a nessun angolo |
| com'è, labbri che cedono di 0,2–0,3 mm | entra solo inclinata di 45–50 gradi |
| com'è, spinta diritta verso il basso | i labbri devono cedere di 0,8 mm |
| **labbri 0,3 mm più indietro e i due perni dietro 1,2 mm più bassi (cima a 10,7)** | **entra a circa 15 gradi senza piegare niente**; con una scheda da 1,76 a circa 25 |

- Il calcolo delle forze in `progetto.md` riguarda le linguette, non i labbri. A mano: 0,8 mm vogliono dire circa 1,7% di allungamento alla radice, tra gli strati di stampa. Rischio di rottura. Con 0,2–0,3 mm è 0,4–0,7%.
- Dopo la correzione i perni entrano ancora per metà dello spessore e dietro la scheda ha 0,35 mm di gioco in alto.
- Spessore reale 1,6 ± 10%. Oggi sopra restano 0,03–0,05 mm: una scheda da 1,76 forza i labbri di 0,1 mm, una da 1,44 balla di 0,2.

**Base (riga 5).** La gomma deve entrare nella parete: la bocca della presa è 3,65 mm dietro la faccia esterna. Se si ferma fuori, la spina non arriva in fondo. Portare la finestra a circa **14,6 × 9,0 mm con angoli da 1,5**: toglie 0,06 cm³ e resta a 2,3 mm dalla scheda. Se la base resta com'è, scegliere una spina con gomma fino a 12,4 × 7,0 e angoli da 2,5 (0,24 mm di aria).

## Schede semplificate dell'assieme contro quelle vere

L'assieme è **già alla v1.1**: stessi componenti, nessun connettore laterale. Contorni, fori da 2,7 e 2,2, antenna, fori dei microfoni e finestre coincidono entro 0,1 mm. La presa sporge 0,95 mm invece di 1,05. Differenze oltre 0,1 mm:

| Che cosa | Differenza | Conta? |
|---|---|---|
| J2 e J1 dei comandi, connettore piatto | piedini 1,27 mm più larghi per lato; corpo alto 9,64 invece di 10,5 | no |
| J4, J5 | piedini 0,95 mm più lunghi, verso il centro | no |
| Presa USB-C | piedini nella scheda (0,85 sotto la faccia) e 0,6 mm verso l'interno; le due coppie di asole da 1,2 e 1,7 sono scambiate | no |
| J6 | 9,3 mm invece di 8,6 | no |
| C3, D1, U2, U3, U4 e U1, U2 dei comandi | piedini 0,45–0,55 mm più lunghi | no |
| LED1, ferriti, U1 dei comandi | 0,2–0,3 mm più alti | no |
| 12 luci | piedini fino a 1,3 mm fuori dal riquadro; corpo dentro la finestra | no |
| Tasto | piedini che sporgono 1,8 mm sotto; pulsante a 4,385 invece di 4,3 | no: vedi sotto |

## Dettagli

- **Tasto.** Omron dà 4,3 ± 0,2 mm e scatto a 0,3 (da 0,2 a 0,5). Caso alto, 4,5: il cappuccio sale di 0,1 e non resta premuto. Caso basso, 4,1: scatta al più tardi a 0,8 su 0,95. Restano 0,15 mm per gli errori di stampa.
- **Cavo piatto.** Tra le due schede ci sono 68,4 mm e un pozzo tra le camere di circa 22 × 29 mm: la piega ci sta. Conta l'altezza della spina quando il fondo gira: 13 mm lasciano 2,65 mm; 14,5 ne lasciano 1,15; 15 solo 0,65; **a 16 mm urta le camere**. Comprare il cavo senza fermo in plastica sopra e misurarlo innestato.
- **Fili delle casse e cavo piatto** mai verso l'antenna: nel modello i fili non ci sono.
- **Bave.** Limare a filo soprattutto il bordo USB: a 11,9–15,8 e 54,4–57,8 mm dall'angolo dell'antenna ci sono i labbri. Le linguette sono a 31,7–37,5 mm dal bordo USB sul lato antenna e a 45,8–50 sull'altro: lì la bava allarga solo lo scatto. Il bordo davanti non tocca niente.

## Non verificato

- Labbri e linguette veri: forza e rottura sono stime. Provare la scheda su un fondo stampato.
- L'analisi della riga 2 è in sezione: storcendo la scheda si può guadagnare qualche centesimo.
- Altezza vera della spina piatta e ingombro delle spine JST: dipendono da quelle comprate.
- Il modulo è disegnato con il modello dell'ESP32-S3-WROOM-1, dato per uguale; la scheda tecnica dell'S31 è provvisoria.

**Conclusione: dal punto di vista della scatola le schede si possono ordinare così come sono. Nessun punto chiede di toccare il rame.**
