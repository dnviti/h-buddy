# H-Buddy: parola di attivazione, prove e privacy

Stato al 30/12/2026: **niente è stato provato su una scheda S31.** Il programma è descritto in [firmware/README.md](../firmware/README.md),
il collegamento con Home Assistant e i permessi in [protocollo.md](protocollo.md).
Qui c'è solo il resto. I numeri tra quadre rimandano alle fonti in fondo.

**La voce ha bisogno di un'integrazione di Home Assistant** che segua il protocollo. Quella di riferimento è privata e **non è ancora pubblicata**:
oggi nessun altro può usare la parte vocale.

## 1. Parola di attivazione

- Il programma include «Okay Nabu» (predefinita) e «Hey Jarvis». Si confrontano con le prove del punto 2.
- **Parole italiane pronte,** non incluse: «Hey Luna», «Lucia», «sebastiano». Quest'ultima dichiara 1,89 attivazioni false l'ora con soglia 0,5 [1]: troppe.
- **Parola su misura:** si addestra con migliaia di voci sintetiche, sul sito [2] o con strumenti aperti; gli autori avvertono che un modello buono è
  difficile [3]. Meglio 3–4 sillabe che in casa si dicono di rado, non il nome di chi ci abita.

## 2. Prove e obiettivi

Gli obiettivi sono nostri, non dati di fabbrica.

| Prova | Obiettivo |
|---|---|
| 50 frasi a 1, 3 e 5 metri, in silenzio e con la TV | 9 su 10 a 3 metri in silenzio |
| 24 ore con la TV accesa | al massimo una falsa attivazione |
| 50 domande di fila | nessun riavvio |
| 10 domande, misurando trascrizione, risposta e primo suono | tempi da annotare |
| Conferme: «sì, confermo» giusto; dopo 2 minuti; senza domanda; silenzio; TV accesa | passa solo il primo caso |

Le prime due vanno rifatte nella scatola chiusa, con la stoffa: volume e sensibilità cambiano.

## 3. Misure ancora aperte

- Processore e memoria con quattro microfoni, Wi-Fi, musica e Bluetooth insieme.
- Quanta eco resta, e se il ritardo della cassa Bluetooth è accettabile.
- L'elenco delle cose da controllare sulla scheda è in [voce/LEGGIMI.md](../firmware/components/voce/LEGGIMI.md), «Mai provato su una scheda S31».

## 4. Privacy e identità

Che cosa H-Buddy può fare e leggere è deciso nel punto 7 di [protocollo.md](protocollo.md). In più:

- La parola di attivazione resta sulla scheda. Solo dopo, la domanda va a Home Assistant, e da lì al servizio di voce scelto dall'integrazione.
  Quella di riferimento **manda l'audio a un fornitore in cloud**; chi ne scrive una può sceglierne uno che gira in casa.
- Con un fornitore in cloud vanno controllate le sue condizioni: se può usare l'audio per addestrare i modelli, e quanto costa.
- **Non riconosce chi parla:** vale per chiunque sia nella stanza, ospiti e televisione compresi.

## Fonti

1. Modello «sebastiano»: <https://microwakeword.com/library/7816>
2. Addestramento sul sito: <https://microwakeword.com/docs>
3. microWakeWord: <https://github.com/OHF-Voice/micro-wake-word>
