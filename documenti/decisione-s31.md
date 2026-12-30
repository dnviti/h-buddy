# Scheda e microfoni di H-Buddy: la decisione

Decisione del 30/12/2026. **Niente è stato ancora provato.**

## Scelta

- **Chip:** ESP32-S31. Nel prototipo è la scheda ESP32-S31-Function-CoreBoard-1, nella versione finale il modulo sulle [schede SMD](../pcb/README.md).
- **Microfoni:** quattro Infineon digitali PDM, tutti uguali.
  - Prototipo: **IM72D128** (kit con i microfoni già saldati).
  - Scheda SMD: **IM73D122**.

## Perché

- **ESP32-S31:** può togliere la propria voce e la musica dai microfoni, e manda musica a una cassa Bluetooth. Converte da solo il segnale PDM dei quattro microfoni.
- **Quattro microfoni:** aiutano quando parla anche qualcun altro. Espressif, con una voce concorrente, misura il 44% di errori di trascrizione con due
  microfoni e il 6,6% con quattro (sul chip P4, non sull'S31). Se il chip non regge il carico, il programma può usarne tre o due.
- **IM72D128:** 72 dB di rapporto segnale/rumore, differenze tra pezzi entro 1 dB, 3,3 V, comprabile già saldato.
- **IM73D122:** stessa impronta e stessi piedini, un po' meno rumore e segnale 10 dB più forte. Come kit non si trovava.

## Scartati

| Che cosa | Perché |
|---|---|
| ESP32 (HW-394) | Non toglie l'eco. Resta solo una prova del programma, `hw394` |
| ESP32-S3 | Non ha il Bluetooth per la musica (A2DP) |
| Due o tre microfoni | Due fanno molti più errori con una voce concorrente; per tre non ci sono dati pubblicati |
| INMP441 | 61 dB e ±3 dB: sotto i requisiti di Espressif (almeno 62 dB, ±1 dB) |
| ICS-43434 | Fuori produzione |
| TDK T5848 e T5838 | Solo 1,8 V: servono altri componenti |
| Infineon IM69D130 | Solo a coppie su una scheda grande |
| Knowles SPK0641 | Circa 64 dB, sotto i 65 richiesti |
