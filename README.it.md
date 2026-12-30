# H-Buddy

**Un altoparlante intelligente open source da costruire in casa: tondo, rivestito di stoffa, con quattro microfoni.**

[English](README.md) · [Manuale di costruzione (PDF)](documenti/Manuale-H-Buddy.pdf) · [Licenze](LICENSE.md) · [Versioni](CHANGELOG.md)

![H-Buddy chiuso, disegno al computer](scatola/immagini/chiuso.png)

*Disegno al computer, non una foto.*

> [!WARNING]
> **Anteprima del progetto: nessun H-Buddy è ancora stato costruito.**
> Immagini, misure e controlli vengono dal computer. Non ordinare le schede e non stampare tutta la scatola contando di avere un altoparlante che funziona.

## Che cosa cerchi

| Che cosa | Dove |
|---|---|
| Come si costruisce, passo per passo | [manuale](documenti/Manuale-H-Buddy.pdf) |
| La scatola: pezzi, stampa, viti, dubbi aperti | [progetto della scatola](scatola/progetto.md) e [indice delle cartelle](scatola/README.md) |
| Piatti da stampare (ElegooSlicer) | [h-buddy_piatti.3mf](scatola/stampa/h-buddy_piatti.3mf) |
| Assieme 3D (SolidCraft) | [h-buddy_insieme.sc](scatola/solidcraft/h-buddy_insieme.sc) |
| Le due schede da far montare in fabbrica | [pcb/README.md](pcb/README.md) |
| Le schede entrano nella scatola? | [verifica_schede.md](scatola/verifica_schede.md) |
| Il prototipo da banco | [prototipo/README.md](prototipo/README.md) |
| Il programma | [firmware/README.md](firmware/README.md) |
| Il collegamento con Home Assistant | [protocollo.md](documenti/protocollo.md) |
| Parola di attivazione, prove, privacy | [software.md](documenti/software.md) |
| Perché questa scheda e questi microfoni | [decisione-s31.md](documenti/decisione-s31.md) |

**L'integrazione per Home Assistant non è ancora pubblica.** Il protocollo sì. Finché manca, la parte vocale non è usabile da altri.

## In che ordine

1. **Prototipo da banco**, senza scatola: [breadboard](prototipo/breadboard/README.md). Serve a provare quattro microfoni, cancellazione dell'eco e Bluetooth **prima** di spendere per le schede.
2. **Prove di stampa:** il piatto 1 di [h-buddy_piatti.3mf](scatola/stampa/h-buddy_piatti.3mf), circa 2 ore e mezza. Che cosa controllare: [progetto.md](scatola/progetto.md), «File».
3. **Schede:** si ordinano seguendo [pcb/README.md](pcb/README.md).
4. **Scatola.** Prima di stampare fondo e base leggi i [quattro punti deboli](scatola/README.md).

## Quanto costa

Prezzi letti il 30/12/2026, IVA compresa salvo dove detto. Sono stime, non preventivi.

| | Circa |
|---|---|
| **Il primo H-Buddy**, con due coppie di schede montate | **370 €** |
| Ognuno, facendone cinque | 216 € |

- Vanno **aggiunte alcune spedizioni** che non si leggevano (cavo piatto, cavetti delle casse, colla, carta vetrata, tasto).
- Per le schede mancano spedizione, IVA e dogana ([dettaglio](pcb/README.md#quanto-costa)).
- Il prototipo da banco è una spesa a parte: [elenco](prototipo/README.md#che-cosa-comprare). Casse e alimentatore poi si riusano.

## Regole ferme

- Per la scatola **fa fede [scatola/progetto.md](scatola/progetto.md)**. Se un altro documento dice una cosa diversa, ha ragione lui.
- I **Gerber approvati non si rigenerano** prima dell'ordine: il loro hash è scritto in [pcb/README.md](pcb/README.md#ordinare-da-jlcpcb).
- Calore, tenuta e resistenza sono stime. Non è un prodotto certificato.

## Lo costruiresti?

È quello che vorrei capire. Scrivilo nelle [Discussioni](https://github.com/dnviti/h-buddy/discussions), anche in italiano: spenderesti circa 370 € e almeno un fine settimana per il primo? Che cosa ti frena? Gli errori si segnalano nelle [issue](https://github.com/dnviti/h-buddy/issues).

## Com'è stato fatto

L'idea è di Daniele Viti, che ha scelto che cosa deve fare e che aspetto deve avere. **Gran parte di scatola, schede, programma e testi è stata fatta con l'AI (Claude), e anche quasi tutti i controlli e le revisioni.** Nessun tecnico abilitato lo ha verificato.

## Licenza

Open source con obbligo di condivisione: hardware **CERN-OHL-S-2.0**, programma **GPL-3.0-or-later**, documenti **CC BY-SA 4.0**. Si può costruire, modificare e anche vendere, ma bisogna citare l'autore e pubblicare le modifiche con le stesse condizioni. Il nome H-Buddy non è compreso. Dettagli in [LICENSE.md](LICENSE.md).
