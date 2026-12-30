# Interfaccia di H-Buddy

Pagina unica servita dalla scheda. Nessuna dipendenza e nessuna risorsa esterna: funziona anche nel portale senza internet.

| Cartella | Contenuto |
|---|---|
| `sorgenti/` | `index.html`, stili e programma; si uniscono in ordine di nome |
| `generati/` | `pagina.html.gz` e `pagina.h`: escono dallo script, non si modificano a mano |
| `strumenti/` | costruzione, scheda finta, prove nel browser |

`CAMPI.md` elenca i campi delle API che la pagina legge e scrive.

## Modificare e provare

```sh
python3 strumenti/server_finto.py 8088 casa   # http://127.0.0.1:8088, password prova1234
python3 strumenti/costruisci.py               # rigenera i file; si ferma oltre 60.000 byte
node strumenti/prova_browser.mjs /tmp/foto    # Chrome vero: percorsi, stati, 4 larghezze, 2 temi, testo al 200%
```

Il server finto rilegge i sorgenti a ogni caricamento. L'elenco delle scene è in cima al suo file.
Le prove durano circa cinque minuti; con `percorsi` o `stati` come secondo argomento se ne fa solo una parte.

## Includerla nel firmware

1. In `components/web/CMakeLists.txt`: `EMBED_FILES "interfaccia/generati/pagina.html.gz"`.
2. Simboli: `_binary_pagina_html_gz_start` e `_binary_pagina_html_gz_end`.
3. Servirla su `/`, e nel portale per i percorsi sconosciuti, con le costanti di `generati/pagina.h`: `PAGINA_TIPO`, `PAGINA_COMPRESSIONE`, `PAGINA_CSP`, `PAGINA_ETAG`.
4. File e intestazione vanno presi **insieme**: la CSP contiene le impronte di quello stile e di quel programma.

`python3 strumenti/costruisci.py --verifica` fallisce se i generati non corrispondono ai sorgenti: si può mettere nella compilazione.

## Regole da mantenere

- Niente attributi `style` o `onclick` nell'HTML: la CSP li blocca. Dal programma si usa `elemento.style`.
- I testi che arrivano dalla scheda si inseriscono solo come testo, mai come HTML.
- Nei `.js` i commenti stanno su righe proprie, e nessun testo va a capo dentro gli apici inversi: lo script toglie rientri e commenti.

Carattere: Zen Maru Gothic, ridotto ai segni che servono, licenza SIL Open Font (`sorgenti/OFL.txt`).
