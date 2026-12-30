# H-Buddy: un solo progetto, stampabile in 3D e da stampo

Versione salvata del progetto 3D: `1798622161-2c6d`. Stessi pezzi, stessi incastri, stesse viti e stesse due schede SMD: cambia solo il modo di farli.
**Niente di tutto questo è stato costruito.** Misure, urti e sformi vengono dal modello; forze e calore sono stime. Prima di ordinare uno stampo, o di usarlo a lungo, serve il controllo di una persona qualificata.

## Dubbi aperti

1. **Calore.** Stima, con errore possibile del 30%: circa 52 °C dentro con uso normale in una stanza a 30 °C, circa 63 °C con luce e volume al massimo senza pause. A 63 °C il PETG si ammorbidisce. Serve un limite nel programma (luce al 50%); per uso intenso stampare in ASA. A 55 °C il margine del fondo allo strappo scende a 1.6 (PETG) e 1.7 (ASA), sotto il 2 richiesto a freddo.
2. **Tenuta delle camere stampate.** I gusci si incollano: la tenuta dipende da colla e stampa. Provare `prova_giunto_*` in acqua prima delle camere vere, poi ogni camera.
3. **Stampa scadente.** Con strati che aderiscono male alcuni margini scendono sotto 1 (tabella più avanti). Provare `prova_base`, `prova_fondo` e `prova_anello_alto`.
4. **Filetti nella plastica stampata.** Non calcolati. Le autofilettanti in PETG o ASA reggono poche riaperture.
5. **Soffitto della nicchia USB-C.** Si stampa come un ponte di circa 37 mm senza supporti. Se cala, dipingere supporti solo nella nicchia: si tolgono da dietro.
6. Forza e durata della schiuma a celle chiuse; misure vere della cassa e della spina.
7. Stampo: i sei tratti di cordolo del disco chiedono sollevatori, o uno strappo di circa 1.5%. Linguetta e gola delle camere: le rivede chi salda.
8. Schede: impronte da confermare prima dell'ordine (`verifica_schede.md`).

## Pezzi

| Pezzo | n | Stampa: faccia sul piatto | Supporti | Pieno | Tempo* | Stampo, materiale |
|---|---|---|---|---|---|---|
| cupola | 1 | rovesciata, sulla bocca; bordo di adesione 4 mm | no | 20% | 8.3 h | PC-ABS |
| anello_alto | 1 | linguette in su | no | 100% | 2.5 h | PC-ABS |
| anello_basso | 1 | faccia piana sotto | no | 100% | 2.8 h | PC-ABS |
| disco | 1 | faccia a vista sul piatto | no | 20% | 2.7 h | PC-ABS bianco |
| anello_luce | 1 | faccia a vista sul piatto; PETG naturale | no | 100% | 0.2 h | PC opalino |
| tasto | 1 | faccia a vista sul piatto | no | 20% | 0.2 h | ABS |
| cappuccio | 4 | faccia a vista sul piatto; bordo 4 mm | no | 20% | 0.2 h | ABS |
| condotto | 2 uguali | flangia della cassa sul piatto | sì: solo fuori, dal piatto, alti 6 mm | 100% | 0.5 h | ABS |
| camera, guscio davanti | sx e dx | faccia della cassa sul piatto | sì: solo fuori, dal piatto, sotto l'ala, alti 19 mm | 100% | 2.1 h | ABS |
| camera, guscio dietro | sx e dx | parete dietro sul piatto | no | 100% | 3.4 h | ABS |
| base | 1 | come sta sul tavolo | no | 100% | 4.3 h | PC-ABS |
| fondo | 1 | come sta sul tavolo | no | 100% | 6.7 h | PC-ABS |

*Ogni pezzo, PrusaSlicer 2.7.2 a velocità di serie. Una Bambu di solito impiega meno.

**Impostazioni comuni:** ugello 0.4, strati 0.2, 4 pareti, 5 strati sopra e sotto, pareti a larghezza variabile (Arachne). Il pezzo più largo è 168 mm. Filamento: circa 450 g, più i supporti.

| | PETG | ASA |
|---|---|---|
| ugello / piatto | 235-245 / 75-80 °C | 245-260 / 95-105 °C |
| ventola | 30-50%, 60% sui ponti | 0-20% |
| stampante | qualsiasi | **chiusa**, stanza arieggiata |
| si ammorbidisce verso | 70-75 °C | 95-100 °C |
| colla del giunto | epossidica, dopo carta vetrata 120 | epossidica, o ASA sciolto in acetone (infiammabile) |
| quando | prima copia, uso normale | uso intenso, stanza calda, sole |

L'ASA si ritira circa dello 0.5%: compensarlo nello slicer. Valori tipici: vale prima l'etichetta del filamento.

## Giunti

| Giunto | Come | Stampa e stampo |
|---|---|---|
| stoffa: anello alto e basso sulla cupola | 16 autofilettanti 2.2 × 10, 2 ganci elastici sotto le griglie | uguale |
| disco - anello alto | 6 linguette a foglia, cordolo sul disco | uguale (**cambiato**) |
| scheda comandi - disco | 4 autofilettanti 2 × 6 | uguale |
| gusci delle camere | linguetta a V in una gola | stampa: **colla**; stampo: **ultrasuoni** |
| camere - anelli | 4 autofilettanti 2.2 × 10, 2 da 2.2 × 8 in alto | uguale |
| casse - camere | 8 autofilettanti 3 × 10, fori ciechi | uguale |
| base - anello basso | 5 bracci a scatto | uguale |
| fondo - base | baionetta a 6 ganci, 6.3 gradi, lingua a scatto | uguale |
| scheda principale - fondo | 4 perni, 2 labbri, 2 linguette | uguale |

In tutto 34 viti autofilettanti; nessun inserto, nessun dado.

## Cosa è cambiato nei pezzi per poterli anche stampare

Nessuna variante separata: ogni modifica vale per tutti e due i modi.

| Pezzo | Modifica | Perché |
|---|---|---|
| anello alto | le sei dita verticali da 7 mm sono diventate linguette lunghe 13 mm lungo il bordo, piede raccordato 0.8 mm | in verticale gli strati si staccavano (margine 0.9). Il raccordo da 0.5 chiesto prima è compreso |
| anello alto | dentino piano sotto solo per 0.4 mm, poi a 45 gradi; bussola sotto la chiave | niente sbalzi nel vuoto |
| disco | cordolo 0.15 mm più sporgente | presa 0.5 mm invece di 0.35: regge le tolleranze di stampa |
| fondo | ganci col piede più lungo, anello di rinforzo più alto e uno esterno, sedi dei piedini svasate e rinforzate, linguette della scheda da 2.2, appoggi delle camere più larghi | margine allo strappo da 0.84 a 2.6 in PETG |
| base | costola dietro i bracci 3 mm più bassa | bracci più lunghi, meno sforzo |
| gusci delle camere | gradino sotto a 45 gradi | niente supporti nel guscio dietro |
| gusci delle camere | gola 0.6 mm e linguetta a V da 0.36 | centra i gusci e trattiene la colla; adatta anche alla saldatura |
| anello luce | spalla smussata | niente sbalzo |

Aspetto esterno, stoffa, griglie, microfoni e schede non cambiano.

## Scatti e ganci: stime

Calcolo a elementi finiti del programma, un pezzo per volta. Per gli scatti il carico è quello che dà la corsa necessaria. Richiesto: 1.2 per gli scatti, 2 per lo strappo. **La resistenza vera di una stampa può essere da metà a più del doppio.** Tra parentesi la stima con strati che aderiscono male.

| Prova | carico e corsa (PETG) | PETG stampato | ASA stampato | PC-ABS da stampo |
|---|---|---|---|---|
| strappo sul fondo, 6 ganci | 80 N in tutto | 2.6 (0.90) | 2.3 (0.71) | 3.8 |
| linguetta del disco | 1.35 N, 0.5 mm | 4.3 | 3.7 | 2.8* |
| braccio della base | 1.8 N, 1.3 mm | 2.0 (0.66) | 1.7 (0.54) | 3.6* |
| lingua del fondo | 2.5 N, 1.3 mm | 2.9 | 2.5 (0.87) | 3.0* |
| linguetta della scheda | 1.2 N, 0.7 mm | 2.5 (0.83) | 2.2 (0.69) | 4.7 |
| gancio della stoffa | 1.36 N, 1.1 mm | 3.9 | 3.4 | 3.1 |

\* incerta in uno spigolo interno vivo: nello stampo raccordare a 0.3-0.5 mm.

- Lingua e linguetta della scheda in ASA, e i valori da stampo di tutto tranne lo strappo, sono di un passaggio prima dell'ultimo ritocco agli appoggi delle camere, che non tocca quelle zone.
- Fondo tenuto solo al centro invece che dai piedini: tra 1.2 e 1.9 secondo dove metto il vincolo, col punto debole sempre sul suo bordo. Lo considero **incerto, non superato**.
- Non provati: caduta, uso ripetuto, filetti, incollaggio.

## Suono

| | Adesso | Prima | Richiesto |
|---|---|---|---|
| volume netto per camera | 140.9 cm³ | 141.3 | 150, minimo 120 |
| flangia davanti - griglia | 16.3 mm | uguale | circa 17 |
| condotto, ingresso | 41 × 41.2 mm | uguale | almeno 41 × 41 |
| fori griglia, tutti nel condotto | 50 conici, 4.6 / 4.55 | uguale | |
| spazio davanti alla sospensione / di lato al cono | 5.2 / 4.35 mm | uguale | 5 |
| guarnizioni del condotto | 3 mm chiuse a 1.7 | uguale | |

Volume -0.3%: le stime della relazione sul suono restano valide. Condizione: **camere e condotti stagni.** Per questo in stampa gusci e condotti vanno pieni al 100%, con i fori della griglia ripuliti dai fili.

## Stampo

Pareti 2.4-2.5, nervature 1.3-1.9, minimo 0.8. Sformo 0.5-1 grado; lo spigolo smussato del guscio davanti ne ha 0.5.

| Pezzo | sottosquadro adesso, mm² | prima | cosa resta |
|---|---|---|---|
| anello alto | 34 | 60 | bordi, meno di 0.05 mm |
| fondo | 60 | 58 | bordi, imprecisione del calcolo |
| base | 85 | 87 | sotto i denti, a strappo |
| disco | 381 | 359 | sei tratti di cordolo: sollevatori o strappo |
| anello basso | 1973 | 1973 | dentini della stoffa, a strappo (voluti) |
| camera davanti / dietro | 0.3 / 0 | 0 / 0 | - |
| cupola, condotto, anello luce, tasto, cappuccio | 5, 3, 9, 10, 0 | uguale | imprecisione del calcolo |

L'anello alto è più semplice di prima: niente finestre sotto le dita, il dentino si forma dal basso. Nessuna simulazione di riempimento o ritiro.

## Controlli fatti

- Sovrapposizioni: nessuna, salvo filetti, stoffa e precarichi voluti (87 corpi).
- Montaggio simulato nell'ordine: toccano solo gli scatti. Il disco entra in un solo verso.
- Pareti: tutte circa 0.8 mm o più, anche i setti della griglia.
- STL tutti chiusi e affettati. Un solo tipo di avviso, «ponti lunghi», su base (nicchia USB-C) e anello alto (sotto la corona, nascosto).
- Try it: due scene, senza errori; suono e luce sono solo illustrati.
- Il programma non può giudicare i passi a pressione o a scatto.

## File

- `stl/`: pronti sul piatto, sinistri e destri separati. `_x4` e `_x2`: un pezzo per file, da ripetere. Un STL non contiene le impostazioni: usare la tabella.
- `stl/h-buddy_bambu_petg-plate-1..5.3mf`: gli stessi pezzi su cinque piatti da 256 mm, con pareti, pieno e supporti.
- `stl/prove/`: pezzi di prova, ritagliati da quelli veri.
  - scatti: `prova_anello_alto` con `prova_disco`; `prova_base` in `prova_anello_basso`; `prova_fondo` in `prova_base`;
  - stoffa: `prova_cupola` con `prova_anello_basso`, due viti 2.2 × 10;
  - microfono: `prova_microfono` con `cappuccio_x1`;
  - tenuta: `prova_giunto_linguetta` e `prova_giunto_gola` incollati; `prova_tenuta_a` e `prova_tenuta_b` con la schiuma da 3 mm e quattro viti 3 × 10. Si soffia dal foro da 4.
- `step/`: un file per pezzo e l'assieme.
- `script/`: generatore e controlli.
