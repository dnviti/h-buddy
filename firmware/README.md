# Firmware di H-Buddy

C++ su ESP-IDF 6.1.1, senza Arduino, PlatformIO né ESPHome (PlatformIO 9.0.0 non prevede l'ESP32-S31). Il contratto tra moduli,
pagina e Home Assistant è in [`../documenti/protocollo.md`](../documenti/protocollo.md); i campi delle API in
[`components/web/interfaccia/CAMPI.md`](components/web/interfaccia/CAMPI.md).

## Comandi

```bash
./alto prepara              # una volta sola: ESP-IDF in ~/.local/share/altoparlante-assistente (circa 6 GB)
./alto compila hw394        # banco del programma, voce ridotta
./alto compila s31          # CoreBoard del prototipo da banco, completo
./alto compila s31_smd      # schede SMD, la versione finale
./alto carica hw394         # compila e scrive dal cavo; le impostazioni restano
./alto prove                # prove della logica sul PC: prima servono «prepara» e un «compila hw394»
```

Prima di ogni build dell'S31 `test/coerenza.py` confronta piedini, posti dei microfoni e assi con `../prototipo/componenti.json`: se non coincidono, la build si ferma.

Il file da caricare dalla pagina è `build/<scheda>-<voce>/altoparlante.bin` (`h-buddy-s31.bin` e `h-buddy-s31_smd.bin` per le altre: la pagina rifiuta il file di una scheda diversa). Più persone insieme: `ALTO_BUILD=/tmp/mia ./alto …`.

| Bersaglio | Scheda | Che cosa c'è |
|---|---|---|
| `hw394` | ESP32, 4 MB, niente PSRAM | Rete, pagina, aggiornamenti, MQTT, assistente, domande scritte. La voce è **ridotta**: nessun microfono e nessun suono, l'audio ricevuto si consuma al ritmo giusto. `./alto compila hw394 voce` mette la voce vera |
| `s31_smd` | Scheda SMD (`pcb/`) | Come `s31`, con 12 luci ad anello, microfoni IM73D122 e registro sulla USB del chip (`/dev/ttyACM0`). **Solo compilato** |
| `s31` | ESP32-S31-Function-CoreBoard-1, 16 MB, 16 MB di PSRAM: il [prototipo da banco](../prototipo/README.md) | Tutto, con uscita Bluetooth. **Solo compilato: nessuna scheda S31 è ancora stata provata** |

Una scheda nuova è una cartella in `schede/`: `scheda.h` (piedini), `partizioni.csv`, `sdkconfig`. `s31_smd` riusa quelli di `s31` e scrive solo le differenze.

## Prima accensione

1. Collegarsi col telefono al Wi-Fi `H-Buddy-XXXX` (aperto). Se la pagina non si apre da sola: `http://192.168.4.1`.
2. Scegliere nome, Wi-Fi di casa e password della pagina.
3. Da lì in poi: `http://h-buddy-xxxx.local` o l'indirizzo mostrato.

Fino al punto 2 chi è vicino può entrare nella configurazione, e la password del Wi-Fi viaggia su una rete aperta: conviene farlo subito.
Senza rete di casa per 5 minuti il punto di accesso si riaccende, ma la pagina chiede la password.

**Assistente.** La parte vocale serve un'integrazione di Home Assistant che parli il [protocollo](../documenti/protocollo.md). Quella di riferimento
è privata e **non è ancora pubblicata**: oggi nessun altro può usare la voce. Il suo indirizzo si scrive nella pagina, in «Assistente di casa»;
finché è vuoto H-Buddy risulta non configurato e non prova a collegarsi.

**Da un firmware 0.4.0 o precedente:** un indirizzo salvato resta. Se non l'avevi mai cambiato, la scheda non lo aveva salvato: dopo l'aggiornamento
va scritto una volta nella pagina. L'abbinamento resta.

**Da un firmware 0.1–0.3** (quando si chiamava «Altoparlante») si aggiorna dalla pagina e le impostazioni restano. Un nome scelto da te non cambia;
quello predefinito diventa H-Buddy, quindi anche l'indirizzo: da `altoparlante-xxxx.local` a `h-buddy-xxxx.local`. L'indirizzo numerico di solito resta uguale.

## Tasto e luce

La pressione breve si può dare anche dalla pagina, da Home Assistant e da MQTT (`<base>/tasto/comando`, `PRESS`): stessa funzione, al massimo una
ogni mezzo secondo, e chi preme riceve l'esito. A distanza la luce e il suono di inizio ascolto ci sono sempre. Il ripristino resta solo sul tasto vero.

| Tenuto per | Lasciandolo |
|---|---|
| meno di 3 s | «parla» o «ferma», come scelto nella pagina |
| da 3 a 6 s | microfoni spenti o riaccesi; la luce diventa rossa (li spegne) o verde (li riaccende) quando è ora di lasciare |
| da 6 a 10 s | niente: la luce lampeggia rossa per avvisare |
| 10 s | cancella tutto, senza aspettare il rilascio |

**Muto.** Ferma il clock dei microfoni e resta dopo un riavvio; si comanda anche da pagina, Home Assistant e MQTT. Domande scritte e musica
funzionano lo stesso. È un comando del programma, **non uno stacco elettrico**: per la certezza si stacca il cavo. Il ripristino di fabbrica e un ritorno a un
firmware precedente alla 0.4 lo tolgono.

| Luce | Significato |
|---|---|
| blu che respira | configurazione |
| arancio lento | senza rete o assistente non collegato |
| spenta | a riposo |
| blu fisso / viola / verde | ascolta / pensa / parla |
| rosso tenue fisso | microfoni spenti: si vede anche con la luce disattivata |
| rosso che lampeggia | si è chiesto l'ascolto a microfoni spenti |
| rosso forte | errore |
| bianco veloce | aggiornamento |

## Robustezza

- **Aggiornamento in due copie.** Il firmware nuovo parte in prova: si conferma dopo almeno 30 secondi, se voce, pagina, rete e memoria sono a posto. Se si
  blocca, o entro 5 minuti non è sano, torna quello di prima e la pagina lo dice. Il file è controllato (scheda, progetto, SHA-256) ma **non firmato**:
  chi ha la password della pagina può caricare qualunque firmware.
- **Recupero.** Dopo 4 blocchi di fila partono solo rete, pagina e aggiornamento.
- **Registro** in memoria RTC (6 kB): resta dopo un blocco, si perde togliendo corrente. La diagnosi scaricabile non contiene password né copie di memoria.
- **Password** della pagina conservata come impronta PBKDF2; 5 errori bloccano quell'indirizzo per 1 minuto, poi 2, 4… fino a 32. Il blocco ricorda solo
  **8 indirizzi**: chi è nella rete di casa e ne usa di più può aggirarlo. Le password di Wi-Fi e MQTT sono salvate in chiaro nella flash, perché cifrarla vuol dire
  scrivere gli eFuse: chi ha in mano la scheda può leggerle.
- La pagina è **http**: la password passa in chiaro nella rete di casa. Il collegamento a Home Assistant è invece TLS con certificato verificato.
- **MQTT** (spento di serie) è **TCP semplice**: la sua password e i comandi passano in chiaro nella rete. Chi può scrivere sul server MQTT può riaccendere
  i microfoni spenti e far partire l'ascolto.
- **Rete di riserva.** Dopo 5 minuti senza Wi-Fi di casa si riaccende il punto di accesso, **aperto**: lì la password della pagina passa in chiaro per
  chiunque sia vicino. Non entrare nella pagina con estranei nei paraggi.
- La temperatura del chip sull'ESP32 non è tarata: vale solo per vedere se cambia.

## Moduli

`comune` (contratto), `sistema` (impostazioni, rete, luce, tasto, MQTT, aggiornamento, salute), `web`, `assistente` (WebSocket e musica), `voce`,
`voce_ridotta`, `bluetooth`. Rete e web stanno sul core 0, audio sul core 1.

Un'impostazione nuova è una riga nella tabella di `components/sistema/config.cpp`: JSON, memoria e controlli la leggono da lì.

`banco` (`./alto carica hw394 banco`) aggiunge comandi dal seriale per le prove: richieste web grezze, tasto finto, guasti. Non è il firmware di casa.
Con quello, `python3 test/scheda/prove_scheda.py` prova richieste malformate, tasto, aggiornamento rotto, blocchi, recupero e ripristino.
**Al 29/12/2026 questa sequenza non è ancora stata eseguita:** la scheda era staccata.

## Comandi del banco

Per montare un prototipo: `./alto carica s31 banco` (o `hw394 banco`), terminale a 115200, un comando per riga. Ogni risposta inizia con `PROVA `.
Per ora sono solo compilati: nessuno è stato ancora provato su una scheda.

| Comando | Risposta |
|---|---|
| `scheda` | `PROVA scheda: H-Buddy S31, firmware …, chip esp32s31, flash 16 MB, PSRAM 16 MB, modelli si` |
| `pulsante` | per 15 secondi, a ogni cambio, `PROVA pulsante: premuto` o `rilasciato`; poi `PROVA pulsante: fine, N pressioni` |
| `luce rosso`, `verde`, `blu`, `spenta` | `PROVA luce: rosso`; dura 5 secondi |
| `livelli 10` | ogni secondo `PROVA livelli: M1 … M2 … M3 … M4 … dBFS` |
| `muto`, `muto si`, `muto no` | `PROVA muto: accesi`, `muto` o `staccati`; con `si` o `no` prima lo cambia |
| `tono sinistra`, `destra`, `entrambe` | `PROVA tono: sinistra, 1000 Hz, 3 s`, volume basso |
| `eco` | `PROVA eco: M1 … ms … dB M2 …`: ritardo e attenuazione rispetto al segnale digitale. Un microfono che non sente dà `non sentito`. Buono se i ritardi sono positivi, di pochi ms e simili fra loro |
| `clock ridotto`, `clock normale` | `PROVA clock: ridotto`: microfoni a 2,048 MHz invece di 3,072, rimedio per i fili lunghi. Resta salvato |
