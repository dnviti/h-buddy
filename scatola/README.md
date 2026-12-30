# La scatola: indice

La scatola è descritta in [progetto.md](progetto.md): **è la fonte di verità.** Niente è stato costruito.

## Quattro punti deboli, da decidere prima di stampare fondo e base

Li hanno trovati i controlli fatti qui, con le [schede vere](verifica_schede.md) e con lo slicer. Il 3D qui dentro **non è stato modificato**.

- **Labbri del fondo:** con i pezzi rigidi la scheda principale non entra. Vanno portati 0,3 mm più indietro, e i due perni dietro abbassati di 1,2 mm.
- **Finestra della USB-C:** è troppo stretta per molte spine. Va portata a circa 14,6 × 9,0 mm, con angoli da 1,5. In alternativa serve una spina con gomma
  fino a 12,4 × 7,0 mm e angoli da 2,5.
- **Denti della base:** quelli che reggono il fondo sporgono di 6,9 mm nel vuoto a 2,7 mm dal piatto (9,1 quello della lingua), e il progetto non prevede supporti.
  `prova_base`, nel piatto 1, dice se vengono bene. Se no, attivare i supporti sulla base: 61 g e 2 h 16 invece di 53 g e 1 h 43.
- **Il disco non si toglie più** dopo lo scatto, se le camere sono montate: le sei linguette non si raggiungono. Provare tutta l'elettronica prima.

## Dubbi aperti del progetto

Calore dentro la scatola, tenuta delle camere incollate, margini che calano con una stampa scadente, filetti nella plastica, il soffitto della nicchia
USB-C, schiuma, cassa e spina vere da misurare. I numeri sono in [progetto.md](progetto.md#dubbi-aperti).

## Che cosa c'è

**Originali.** Vengono dal progetto 3D fatto con l'assistente Claude: **non si modificano a mano.**

| Dove | Che cosa |
|---|---|
| [progetto.md](progetto.md) | Il progetto: pezzi, stampa, giunti, stime |
| [step/](step/) | Un file per pezzo e l'[assieme](step/assieme.step) |
| [stampa/stl/](stampa/stl/) · [stampa/prove/](stampa/prove/) | I pezzi e le prove, da affettare |
| [stampa/bambu/](stampa/bambu/) | Cinque piatti per stampanti Bambu |
| [origine/script/](origine/script/) | Il generatore originale. **Qui non gira:** servono gli strumenti dell'ambiente in cui è nato |

**Ricavati.** Si possono rifare; non si correggono a mano.

| Dove | Che cosa | Si rifà con |
|---|---|---|
| [solidcraft/h-buddy_insieme.sc](solidcraft/h-buddy_insieme.sc) | Assieme con le due schede vere | `insieme.py` |
| [stampa/h-buddy_piatti.3mf](stampa/h-buddy_piatti.3mf) e [anteprima](stampa/anteprima_piatti.png) | Tutti i piatti per ElegooSlicer | `piatti.py` |
| [stampa/tempi_piatti.json](stampa/tempi_piatti.json) | Tempi, grammi e avvisi di ogni piatto | `affetta.py` |
| [distinta.json](distinta.json) | Pezzi, viti, schiume e stoffa, con pesi e tempi | `distinta.py` |
| [stoffa/](stoffa/) | Cartamodelli 1:1 di stoffa e guarnizioni, [PDF da stampare](stoffa/cartamodello_A4.pdf) | `cartamodello.py` |
| [immagini/](immagini/) | Disegni della scatola e del montaggio | `immagini.py` |
| [verifica_schede.md](verifica_schede.md) | Controllo delle schede nella scatola | numeri principali con `verifica_schede.py` |

## Come si rifà

Gli script sono in [strumenti/](strumenti/); in testa a ognuno c'è come si usa e che cosa gli serve (`solidcraft-cli`, Blender, ElegooSlicer).

```bash
cd strumenti
python3 insieme.py                # assieme SolidCraft, poi lo ricontrolla (--controlla per il solo controllo)
python3 piatti.py                 # piatti e anteprima
python3 affetta.py                # tempi e grammi
python3 cartamodello.py           # stoffa e guarnizioni
python3 distinta.py               # elenco dei pezzi, dopo affetta.py e cartamodello.py
python3 immagini.py               # tutte le immagini
python3 verifica_montaggio.py     # prova il montaggio passo per passo
```

`verifica_schede.py` vuole un ambiente Python suo: i comandi sono in testa al file.
