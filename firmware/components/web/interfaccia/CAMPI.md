# Campi usati dalla pagina

Dettaglio del punto 2 di `documenti/protocollo.md`. Il server finto (`strumenti/server_finto.py`) risponde esattamente così.
**Un campo di configurazione assente nella risposta non viene mostrato:** il firmware espone solo ciò che sa fare davvero.

## Regole comuni

- JSON in UTF-8. Le scritture portano l'intestazione `X-CSRF: <token>`, tranne `POST /api/accesso`.
- Errore: codice HTTP giusto e `{"errore":"codice","messaggio":"testo per le persone"}`.
- Sessione assente o scaduta: `401`. Token anti-CSRF sbagliato: `403`. Troppi tentativi: `429` con `attesa_s`.
- In configurazione (nessuna password scelta) `stato`, `config`, `reti` e `assistente/abbina` rispondono senza accesso.

## Accesso

- `POST /api/accesso {password}` → `{csrf}`; sbagliata → `401 {errore:"password",tentativi_rimasti:3}`; bloccato → `429 {attesa_s:60}`.
- `GET /api/stato` senza sessione → `401 {nome}`: serve solo a scrivere il nome nella pagina di accesso.

## `GET /api/stato`

```json
{"nome":"Cucina","modello":"H-Buddy S31","versione":"1.0.0","stato":"riposo","errore":null,
 "configurazione":false,"csrf":"…","acceso_da_s":7384,"ora":1798578000,
 "rete":{"collegata":true,"ssid":"Casa","ip":"192.168.1.60","rssi":-58,"mac":"AA:BB:CC:DD:EE:FF","nome_host":"h-buddy-eeff","errore":null},
 "assistente":{"collegato":true,"abbinato":true,"ritardo_ms":38,"errore":null},
 "mqtt":{"attivo":false,"collegato":false,"errore":null},
 "audio":{"volume":45,"muto":false,"microfoni":[true,true,true,true],"tempo_reale":0,"usati":[true,true,true,true],"posizioni":[[-35,0],[35,0],[0,-35],[0,35]]},
 "memoria":{"libera":92160,"minima":61440,"blocco":45056},"temperatura_c":51.5,"cpu":[34,12],
 "riavvio":{"motivo":"accensione","numero":3},
 "aggiornamento":{"in_prova":false,"annullato":false,"modelli":true},
 "musica":{"stato":"suona","titolo":"…","artista":"…","uscita":"casse","abbassata":false},
 "bluetooth":{"disponibile":false,"collegato":false,"nome":null,"errore":null,"ritardo_ms":null}}
```

- `stato`: `avvio configurazione senza_rete riposo ascolto pensa parla muto errore aggiornamento`.
- `csrf`: solo con una sessione valida o in configurazione; serve dopo aver ricaricato la pagina.
- `ora`: secondi Unix, `0` se l'orologio non è ancora a posto. `cpu`: una voce per core, `null` se non misurata.
- `rete.errore` torna `null` appena si salva una rete nuova. Valori: `null`, `"password"`, `"non_trovata"`, `"indirizzo"`. `assistente.errore` e `mqtt.errore`: testo breve o `null`.
- `riavvio.motivo`: `accensione richiesta aggiornamento blocco tensione errore ripristino altro`.
- `aggiornamento.annullato`: l'ultimo firmware non è partito bene ed è tornato quello di prima.
- `aggiornamento.modelli`: la scheda accetta anche i modelli vocali (solo S31). Assente o falso: la pagina non ne parla.

- `musica.stato`: `ferma carica suona pausa finita errore`; il riquadro si vede solo con `carica`, `suona` e `pausa`. Senza `musica` non si vede mai.
- `bluetooth.nome`: l'altoparlante abbinato, `null` se non c'è, anche quando è spento. Con `disponibile:false` la pagina non ne parla.

## `GET/PATCH /api/config`

| Sezione | Campi |
|---|---|
| `generale` | `nome` |
| `rete` | `ssid`, `password`*, `nome_host`, `ip_fisso` (sì/no), `ip`, `maschera`, `gateway`, `dns` |
| `assistente` | `indirizzo` (`""`: non configurato, com'è alla prima accensione: H-Buddy non prova a collegarsi e `POST /api/assistente/abbina` risponde `409`) |
| `mqtt` | `attivo`, `indirizzo`, `porta`, `utente`, `password`*, `prefisso` |
| `audio` | `volume`, `volume_massimo`, `musica_durante_dialogo` (0–100), `uscita_musica` (`casse`, `bluetooth`), `guadagno_db` (0–36), `suoni` (sì/no: suono di inizio e fine ascolto), `interrompibile` (sì/no, solo se la scheda toglie l'eco: mentre risponde si può chiamare di nuovo), `microfoni_usati` (numero, da 2 a quelli montati; solo se si può scegliere), `clock_microfoni_ridotto` (sì/no: rimedio per fili lunghi, solo se la scheda lo prevede) |
| `parola` | `attiva`, `sensibilita` (0–100), `modello`, `modelli` (sola lettura: `[{"id":"…","nome":"…"}]`) |
| `luce` | `attiva`, `luminosita`, `notte`, `notte_da` e `notte_a` (`"22:30"`), `notte_luminosita` |
| `tasto` | `corto` (`parla`, `ferma`, `niente`), `ripristino` (sì/no: 10 secondi) |
| `accesso` | `password`*, `durata_min` |

\* In lettura `{"impostata":true}`, in scrittura il testo nuovo (`""` la toglie, solo per Wi-Fi e MQTT). Cambiare `accesso.password`
richiede anche `accesso.password_attuale`, tranne in configurazione.

`PATCH` → `{"riavvio_necessario":false,"errori":{}}`. Con errori: `400`, niente viene salvato, chiavi `sezione.campo`
(`{"errori":{"mqtt.indirizzo":"Scrivi l'indirizzo del server."}}`).

**Prima configurazione:** una sola `PATCH` con `generale.nome`, `rete.ssid`, `rete.password`, `accesso.password`. La scheda salva, tenta
il Wi-Fi tenendo acceso il suo punto di accesso, e la pagina legge `rete.collegata`, `rete.errore` e `rete.ip` da `/api/stato`. La risposta della
`PATCH` apre già la sessione (cookie) e porta `csrf`, così si può proseguire con l'abbinamento.

## Il resto

- `GET /api/reti` → `{"in_corso":false,"reti":[{"ssid":"Casa","rssi":-52,"protetta":true}]}`. Con `in_corso:true` la pagina richiede dopo 1,5 s.
- `POST /api/assistente/abbina` → `{"codice":"123456","scade_s":300}`. Finito: `stato.assistente.abbinato` diventa `true`.
- `POST /api/chiedi {testo}` (max 500 caratteri) → `202 {}`; la risposta arriva dal WebSocket.
- `POST /api/comando`: `{"azione":"volume","valore":40}`, `{"azione":"ferma"}`, `{"azione":"prova_suono"}`, `{"azione":"identifica"}`,
  `{"azione":"riavvia"}`, `{"azione":"ripristina","password":"…"}` (password della pagina, di nuovo).
  `{"azione":"tasto"}` → `{"esito":"ascolta|annullato|fermato|muto|senza_microfoni|senza_rete|occupato"}`: come il tasto fisico (punto 8 del protocollo). La pagina lo usa per «Parla»;
  per «Annulla» e «Ferma» manda `ferma`, che non riapre i microfoni se la risposta è appena finita.
  `{"azione":"muto","attivo":true}`: spegne o riaccende i microfoni (punto 10 del protocollo). Risponde `{"muto":true}` con lo stato vero;
  `503` con `messaggio` se non è riuscito: la pagina scrive «spenti» solo se la scheda lo conferma.
  `{"azione":"musica_pausa"}`, `{"azione":"musica_riprendi"}`, `{"azione":"musica_ferma"}`.
- `GET /api/bluetooth` → `{"in_corso":true,"dispositivi":[{"id":"…","nome":"…","rssi":-55}]}`: come `/api/reti`, avvia la ricerca e la pagina richiede ogni 1,5 s.
  `POST /api/bluetooth {id}` → `202`; l'esito si legge in `stato.bluetooth` (`collegato` o `errore`, azzerato a ogni tentativo). `DELETE` dimentica e riporta l'uscita su `casse`.
- `POST /api/aggiorna`: corpo binario → `{}` e poi riavvio; file sbagliato → `400` con `messaggio`.
- `POST /api/aggiorna/modelli`: come sopra, con `srmodels.bin`. Ce n'è una copia sola: se l'invio cade a metà, la pagina avvisa che la voce può non funzionare.
- `GET /api/registro` → `{"righe":[{"s":12.3,"livello":"I","modulo":"rete","testo":"…"}]}`, dalla più vecchia.
- `GET /api/diagnosi` → file con `Content-Disposition: attachment`.

## `WS /api/vivo` (testo JSON)

```json
{"tipo":"misure","stato":"ascolto","microfoni":[true,true,true,true],"livelli":[-41.5,-44.0,-39.2,-40.1],"direzione":-18.0,"muto":false,"fiducia":0.12}
{"tipo":"testo_domanda","testo":"…"}
{"tipo":"testo_risposta","testo":"…"}
{"tipo":"errore","codice":"…","messaggio":"…"}
```

`livelli` in dB sotto il massimo (−90…0). `direzione` in gradi da −180 a 180: 0 davanti, positiva a destra, ±180 dietro; `null` se non è affidabile.

**Microfoni.** `microfoni`, `livelli`, `usati` e `posizioni` hanno una voce per ogni microfono **montato** (da 2 a 4), nello stesso ordine; vuoti se il programma della scheda non li usa.

- `muto` vale in ogni stato. Da muto la pagina non guarda `microfoni`: col clock fermo possono risultare falsi.
- `microfoni`: risponde o no. `usati`: serve all'ascolto adesso; se manca, valgono tutti.
- `posizioni`: millimetri dal centro, visti da sopra, come `geometria::MICROFONI_MM`: x a destra di chi sta davanti, y verso il dietro.
  Da qui la pagina ricava nomi («Davanti», «Sinistra») e disegno. Senza posizioni: due microfoni sono «Sinistra» e «Destra», di più «Microfono 1, 2…» e non si disegnano.
- `tempo_reale`: 0 bene, 1 al limite, 2 la scheda non regge il carico. Con 2 la pagina consiglia di usare meno microfoni.
- Con meno di tre microfoni in uso la pagina dice solo da che lato arriva la voce: davanti e dietro si confondono.

**Identità.** La pagina Assistente mostra «H-Buddy» con `rete.mac` in minuscolo, che è l'`id` del punto 7 del protocollo.

## Come includerla

La build produce **un solo file**: `generati/pagina.html.gz`. Servirlo su `/` e, nel portale, per ogni percorso sconosciuto, con le
intestazioni di `generati/pagina.h` (tipo, compressione, CSP con le impronte di stile e programma, ETag). Vedi `LEGGIMI.md`.
