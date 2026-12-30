# Altoparlante: contratto tra firmware, interfaccia web e Home Assistant (v1)

Firmware proprio in C++ su ESP-IDF, senza ESPHome. Scheda: ESP32-S31 (`s31_smd`; `s31` per il prototipo da banco). `hw394` (ESP32, 4 MB, niente PSRAM)
è solo il banco di prova del programma. Piedini: `componenti.json` e `README.md`. Chi cambia questo file avvisa gli altri.

**Chi vuole usare la voce** deve avere un'integrazione di Home Assistant che segua questo contratto. Quella di riferimento è privata e
**non è ancora pubblicata**: oggi nessun altro può usare la parte vocale. Manda l'audio a un fornitore in cloud; chi ne scrive una può sceglierne uno in casa.

## 1. Moduli del firmware (`firmware/components/`)

| Modulo | Compito |
|---|---|
| `sistema` | configurazione NVS, Wi-Fi, portale, orologio, OTA, diagnostica, tasto, luce, MQTT |
| `web` | server HTTP, API, WebSocket dal vivo, file dell'interfaccia compressi nel firmware |
| `assistente` | collegamento sicuro a Home Assistant (punto 4) |
| `voce` | I2S, filtri, parola di attivazione, riproduzione, macchina a stati del dialogo |

I moduli si parlano solo con `firmware/components/comune/include/comune.h`: eventi `esp_event` e queste funzioni.

```cpp
enum class Stato : uint8_t { Avvio, Configurazione, SenzaRete, Riposo, Ascolto, Pensa, Parla, Muto, Errore, Aggiornamento };
// voce -> assistente
bool assistente_pronto();
bool assistente_inizia(const char* origine);            // "parola" | "tasto" | "web" | "seguito"
bool assistente_audio(const int16_t* pcm, size_t n);    // 16 kHz mono; mai bloccante
void assistente_fine_audio();
void assistente_annulla();
bool assistente_testo(const char* domanda);             // dalla pagina web
// assistente -> voce
void voce_risposta_inizio(uint32_t frequenza);          // 16000
size_t voce_risposta_audio(const int16_t* pcm, size_t n); // campioni accettati: da qui il controllo di flusso
void voce_risposta_fine(bool riascolta);
void voce_pensa(); void voce_errore(const char* codice); void voce_ferma();
// comandi e misure
void voce_volume(uint8_t percento); void voce_prova_suono(const char* nome);
struct MisureVoce { uint8_t quanti_microfoni; bool microfoni[4]; bool usati[4]; float livello_db[4]; float direzione_gradi; bool direzione_valida;
                    bool muto; float fiducia_parola; uint32_t scartati; uint8_t carico[2]; uint8_t tempo_reale; };
MisureVoce voce_misure();
Stato stato_attuale(); void stato_imposta(Stato);
```

## 2. API web locale (JSON, stile Shelly)

Accesso con utente e password (sessione a cookie `HttpOnly; SameSite=Strict`), blocco dopo tentativi falliti, token anti-CSRF
sulle scritture. Le parole segrete non tornano mai indietro: solo `"impostata": true`. In modalità configurazione il primo passo
sceglie Wi-Fi e password della pagina.

| Metodo e percorso | Cosa |
|---|---|
| `POST /api/accesso` `{password}` · `POST /api/uscita` | sessione; risponde `{csrf}` |
| `GET /api/stato` | `{nome, modello, versione, stato, acceso_da_s, ora, rete:{ssid,ip,rssi,mac}, assistente:{collegato,abbinato,ritardo_ms}, mqtt:{attivo,collegato}, audio:{volume,muto,microfoni:[b,…]}, memoria:{libera,minima,blocco}, temperatura_c, cpu:[%,%], riavvio:{motivo,numero}, aggiornamento:{…}}` |
| `GET/PATCH /api/config` | sezioni `generale, rete, assistente, mqtt, audio, parola, luce, tasto, accesso`; la PATCH accetta solo i campi cambiati e risponde con `{riavvio_necessario, errori:{campo:testo}}` |
| `GET /api/reti` | reti Wi-Fi viste |
| `POST /api/assistente/abbina` · `DELETE /api/assistente/abbina` | avvia o toglie l'abbinamento; `{codice, scade_s}` |
| `POST /api/chiedi` `{testo}` | domanda scritta: prova tutto il giro anche senza microfoni |
| `POST /api/comando` `{azione}` | `volume`, `ferma`, `prova_suono`, `identifica`, `riavvia`, `ripristina` |
| `POST /api/aggiorna` (binario) | firmware nuovo, con avanzamento; torna indietro da solo se non parte bene |
| `GET /api/registro` · `GET /api/diagnosi` | ultime righe; file da scaricare senza segreti |
| `WS /api/vivo` | ogni 100 ms, solo se qualcuno guarda: livelli, direzione, stato, fiducia; eventi `testo_domanda`, `testo_risposta` |

## 3. MQTT (facoltativo, come il termometro)

Discovery di Home Assistant: stato, volume, luce, microfoni (`switch`, punto 10), segnale, memoria, temperatura del chip, versione, riavvio, aggiornamento.
Nessun testo di domande o risposte passa da MQTT.

## 4. Collegamento all'assistente

WebSocket TLS verso l'indirizzo di Home Assistant, con certificato **sempre verificato**. L'indirizzo si scrive nella pagina della scheda
(`assistente.indirizzo`, per esempio `https://casa.example.org`): **non ha un valore predefinito**, e finché è vuoto la scheda risulta non
configurata e non prova a collegarsi.
Percorso `/api/conoscenza_casa/altoparlante`. Nessun token di Home Assistant sulla scheda.

**Abbinamento.** La scheda apre il collegamento e manda `{"tipo":"abbina","id","nome","versione","codice":"123456"}`. L'amministratore scrive
il codice in Home Assistant, nelle opzioni dell'integrazione; l'utente tecnico si crea da solo (punto 7). La scheda riceve
`{"tipo":"abbinato","chiave":"<32 byte base64url>"}`. Codice valido 5 minuti, 5 tentativi. Home Assistant conserva solo l'impronta della chiave.

**Accesso.** `{"tipo":"entra","id","chiave","versione","protocollo":1}` → `{"tipo":"pronto","ora":…}`. Un solo collegamento per scheda.

**Dialogo.** Testo = JSON, binario = PCM 16 bit little endian, 16 kHz, mono, pezzi da 20–40 ms.

| Da | Messaggio |
|---|---|
| scheda | `{"tipo":"inizia","giro":n,"origine":"parola"}`, poi audio, poi eventualmente `{"tipo":"fine_audio","giro":n}` |
| scheda | `{"tipo":"testo","giro":n,"testo":"…"}` al posto dell'audio |
| scheda | `{"tipo":"annulla","giro":n}` · `{"tipo":"credito","giro":n,"byte":…}` (spazio libero: HA non manda mai di più) |
| HA | `{"tipo":"basta","giro":n}`: ha sentito la fine della frase · `{"tipo":"capito","giro":n,"testo":"…"}` · `{"tipo":"pensa","giro":n}` |
| HA | `{"tipo":"parla","giro":n,"testo":"…","frequenza":16000}`, poi audio, poi `{"tipo":"finito","giro":n,"riascolta":false}` |
| HA | `{"tipo":"errore","giro":n,"codice":"…","messaggio":"…"}` |

`giro` cresce sempre; quello che arriva con un giro vecchio si butta. Ping ogni 20 s, riconnessione con attesa crescente e casuale.
Se la connessione cade durante un dialogo, il giro si annulla e nessun comando in attesa resta valido.

**Limiti dell'altoparlante, nel codice di Home Assistant e del servizio, mai nel modello:** valgono quelli del punto 7.

## 5. Regole di robustezza

- Audio su un core, rete e web sull'altro; nessuna attesa di rete nei compiti audio.
- Memoria: almeno 30 kB liberi e blocco da 16 kB durante la risposta. Niente allocazioni nel percorso audio.
- OTA a due partizioni con ritorno automatico; la configurazione sopravvive.
- **Mai scrivere eFuse** (secure boot, cifratura della memoria): non si torna indietro.
- La scheda deve funzionare anche senza microfoni e amplificatori collegati, e dirlo.

## 6. Musica (29/12/2026)

**Come arriva.** L'altoparlante è un lettore (`media_player`) di Home Assistant: riproduci, pausa, ferma, avanti, volume, annunci, fonti di
`media_source` e indirizzi. Home Assistant converte e manda PCM 16 bit stereo a 48 kHz su una **seconda** connessione, separata dal dialogo:
`GET /api/conoscenza_casa/altoparlante/musica/{id}` con un gettone usa e getta di 60 s ricevuto sul WebSocket. Il ritmo lo dà TCP: HA non corre avanti oltre il suo serbatoio.

| Da | Messaggio sul WebSocket |
|---|---|
| HA | `{"tipo":"musica","azione":"suona","id":"…","gettone":"…","titolo":"…","artista":"…","frequenza":48000,"canali":2}` |
| HA | `{"tipo":"musica","azione":"pausa"\|"riprendi"\|"ferma"}` · `{"tipo":"volume","percento":n}` |
| scheda | `{"tipo":"musica_stato","id":"…","stato":"carica"\|"suona"\|"pausa"\|"finita"\|"errore","posizione_ms":n}` · `{"tipo":"volume","percento":n}` |

**Miscelatore.** Le casse lavorano sempre a 48 kHz. La voce a 16 kHz sale di 3 volte con filtro. Musica e voce hanno guadagni separati.

**Abbassamento durante il dialogo.** Alla parola di attivazione (o tasto) la musica scende in 150 ms al livello `audio.musica_durante_dialogo`
(predefinito 10%), resta bassa per ascolto, attesa, risposta e riascolto, e risale in 800 ms **solo quando la conversazione è chiusa**.
Vale per ogni uscita: errore, annullamento, silenzio, rete caduta. La musica non si perde e non si ferma. Se è in pausa, resta in pausa.
Il volume scelto dalla persona non viene mai modificato dall'abbassamento, nemmeno in Home Assistant.

**Uscite.** `casse` oppure `bluetooth` (A2DP sorgente, SBC 44,1 kHz, verso un altoparlante esterno; solo la musica, la voce resta sulle casse).
Con il Bluetooth si abbassa il guadagno della musica prima dell'invio; il ritardo della catena si misura e si dichiara.
**Il Bluetooth si tiene solo se le misure sulla scheda reggono** insieme a Wi-Fi, TLS e parola di attivazione (limiti del punto 5).

**API web:** `GET /api/stato` aggiunge `musica:{stato,titolo,artista,uscita,abbassata}` e `bluetooth:{disponibile,collegato,nome}`; comandi `musica_pausa`,
`musica_riprendi`, `musica_ferma`; `GET/POST/DELETE /api/bluetooth` per cercare, abbinare e dimenticare, presenti solo se `disponibile`.

## 7. Permessi e identità (30/12/2026; sostituisce i limiti del punto 4 e del punto 4 di `software.md`)

**Regola unica: l'altoparlante può fare tutto ciò che gli viene abilitato in Home Assistant, e niente di non abilitato.** Nessun elenco «mai» nel codice, con **un'unica
eccezione**: le entità che l'integrazione riconosce come protezioni interne di un impianto (per esempio i blocchi di sicurezza del riscaldamento) non si
comandano, nemmeno se esposte. Il termostato di casa si comanda normalmente.

- **Oggetti:** quelli esposti in Assistenti vocali → Esponi, di ogni tipo: luci, porta, cancello, garage, serrature, allarme, telecamere, scene, script, tapparelle.
- **Conferma:** le stesse regole della chat dell'integrazione (con le etichette `assistente: senza conferma | con conferma | mai`). Le azioni di impatto chiedono
  «sì, confermo» nella stessa connessione, entro 2 minuti. Serrature e porta di casa chiedono sempre, come nella chat. Scene, script e gruppi valgono quanto l'azione più rischiosa che contengono.
- **Interruttori per ogni altoparlante**, nelle opzioni dell'integrazione: `comandi`, `telecamere`, `archivio: lettura`, `archivio: modifica`, `dati riservati ad alta voce`, `ricerca su internet`.
  Si vedono e si cambiano lì, anche a scheda collegata, con effetto immediato. Se in quel momento c'è un giro in corso, HA lo ferma e manda
  `{"tipo":"errore","giro":n,"codice":"permessi_cambiati","messaggio":"…"}`: il collegamento resta aperto, basta chiedere di nuovo.
- **Dopo una lettura da internet**, nello stesso messaggio, niente telecamere e dati riservati, e in archivio si aggiunge soltanto; letti quelli, niente internet. In quella chat ogni comando chiede conferma, tranne luci e musica.
- **Identità:** niente riconoscimento di chi parla, per ora. La scheda si presenta come «H-Buddy» (punto 9) con il suo indirizzo MAC (`id` = MAC minuscolo con i due punti).
  In Home Assistant è un dispositivo con quel MAC; chat, registro delle azioni e revoca sono legati a lui. Nel registro si legge «H-Buddy aa:bb:cc:dd:ee:ff».
  Il MAC identifica, **non autentica**: la prova resta la chiave dell'abbinamento. Prevedere un campo facoltativo `voce` per l'impronta vocale futura, ignorato oggi.
- **Resta:** ingresso solo dalla rete di casa, audio solo al fornitore di voce scelto nell'integrazione, chiave revocabile.

## 8. Tasto virtuale (30/12/2026)

Il tasto fisico e quello virtuale chiamano **la stessa funzione**, `tasto_premi(origine)`, con `origine` = `tasto` | `web` | `ha` | `mqtt`. Pressione breve:
a riposo inizia l'ascolto (abbassando la musica), mentre ascolta annulla, mentre pensa o parla ferma. Nessuna logica duplicata nei canali.

| Canale | Come |
|---|---|
| Pagina web | `POST /api/comando` `{"azione":"tasto"}`; pulsante grande nella schermata principale, con sessione e CSRF come gli altri |
| Home Assistant, integrazione | entità `button` «Parla» sul dispositivo dell'altoparlante; sul WebSocket HA manda `{"tipo":"tasto"}`, la scheda risponde `{"tipo":"tasto_esito","esito":"ascolta"\|"annullato"\|"fermato"\|"muto"\|"senza_microfoni"\|"senza_rete"\|"occupato"}` |
| MQTT | `button` con discovery, comando `PRESS` su `<base>/tasto/comando`; esito su `<base>/tasto/esito`. Messaggi *retained* sul comando ignorati |

- **Il muto vince sempre** (punto 10): da muto nessun tasto, vero o virtuale, ascolta, e lo dice.
- L'avvio a distanza si vede e si sente sempre: anello acceso e suono di inizio ascolto, non disattivabili per `web`, `ha` e `mqtt`.
- Il ripristino di fabbrica (pressione lunga) resta **solo** sul tasto fisico.
- Limite: una pressione virtuale ogni 500 ms. L'azione «Parla» non è comandabile dall'assistente stesso (si chiamerebbe da solo).

## 9. Nome del prodotto (30/12/2026)

Il progetto e l'apparecchio si chiamano **H-Buddy** (scritto così, con trattino). Sostituisce «Altoparlante» e «Altoparlante dell'assistente» come nome proprio
in tutto ciò che le persone leggono. «altoparlante» resta come parola comune («le casse dell'altoparlante») e negli identificativi interni.

| Dove | Nome |
|---|---|
| Nome predefinito della scheda, pagina web, manuale, dispositivo in Home Assistant | `H-Buddy` |
| Utente tecnico e registro delle azioni | `H-Buddy aa:bb:cc:dd:ee:ff` |
| Rete Wi-Fi di configurazione | `H-Buddy-XXXX` |
| Nome di rete (mDNS) | `h-buddy-xxxx.local` |
| Base MQTT predefinita | `h-buddy/<mac senza due punti>` |

Percorsi API, tipi di messaggio, chiavi di configurazione salvate e nomi dei moduli **non cambiano**. Un nome scelto dalla persona non si tocca;
si aggiorna solo chi ha ancora il vecchio nome predefinito.

## 10. Via l'interruttore laterale, muto da programma (30/12/2026; vince sui punti precedenti)

L'interruttore laterale (MTS-203) è tolto da **ogni** versione: millefori, breadboard, SMD, scatola, firmware, documenti. Spariscono leva, connettore, cavo,
foro nella base, resistenze del muto (R3, R4, R5; sulla SMD R17, R18, R19) e la lettura del muto dai fili. Le linee dati dei microfoni vanno dirette all'ESP32
con le resistenze in serie già previste. Per spegnere si stacca il cavo.

**Muto da programma:** ferma il clock dei microfoni e scarta l'audio; la parola di attivazione non ascolta. Resta dopo un riavvio. Anello rosso fisso e tenue finché è attivo.

| Come | Comando |
|---|---|
| Tasto sull'apparecchio | tenuto 3 s: muto sì/no, con suono diverso (tenuto 10 s: ripristino di fabbrica, avviso luminoso prima; mai muto per errore al rilascio) |
| Pagina web | `POST /api/comando` `{"azione":"muto","attivo":true\|false}`; `audio.muto` in `GET /api/stato` |
| Home Assistant, integrazione | `switch` «Microfoni» (acceso = ascolta); WebSocket HA → scheda `{"tipo":"muto","attivo":…}`, scheda → HA `{"tipo":"muto_stato","attivo":…}` a ogni cambio e all'accesso |
| MQTT | `switch` con discovery, stato *retained*, comando non *retained* |

- Da muto il tasto breve e «Parla» non ascoltano: esito `muto`, l'anello lampeggia rosso.
- L'assistente può mettere il muto se glielo si chiede, **non** può toglierlo: a microfoni spenti nessuno può averlo chiesto a voce. Dalla chat si può, con conferma.
- Va detto con onestà nei documenti: è un comando del programma, non uno stacco elettrico.
