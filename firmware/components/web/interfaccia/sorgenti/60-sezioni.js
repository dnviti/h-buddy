// Elenco delle sezioni e pagine fatte di soli campi.
const pagina = (titolo, testo, ...resto) => [
  h('header.titolo', h('a.indietro', { href: '#/' }, 'Torna all’inizio'), h('h2', { tabindex: '-1' }, titolo), testo && h('p.tenue', testo)),
  h('div.pila', ...resto)];
const siNo = (v, si = 'Accesa', no = 'Spenta') => (v ? si : no);

const TASTO = { parla: 'Ascolta la domanda', ferma: 'Ferma la risposta', niente: 'Non fa niente' };
const vociTasto = (...v) => Object.fromEntries(v.map((x) => [x, TASTO[x]]));

const SEZIONI = {
  suono: {
    gruppo: 'Come si comporta', nome: 'Suono e microfoni', serve: 'audio', riga: (c) => (S.stato.audio.muto ? 'Microfoni spenti' : affanno() ? 'Troppi microfoni in uso' : `Volume massimo ${c.audio.volume_massimo}%`), guarda: () => S.stato.audio.muto || !!affanno(),
    fai: () => pagina('Suono e microfoni', '', affanno() && nota('avviso', affanno()), campi([
      ['audio.volume_massimo', 'cursore', { etichetta: 'Volume massimo', min: 10, passo: 5, aiuto: 'Il volume non sale mai oltre questo punto.' }],
      ['audio.musica_durante_dialogo', 'cursore', { etichetta: 'Volume della musica mentre parlo', passo: 5, dice: (v) => (v ? v + '%' : 'in silenzio'), aiuto: 'La musica si abbassa quando chiami H-Buddy e torna su quando avete finito.' }],
      ['audio.guadagno_db', 'cursore', { etichetta: 'Sensibilità dei microfoni', max: 36, passo: 3, dice: (v) => (v < 12 ? 'Bassa' : v < 24 ? 'Media' : 'Alta') + `, ${v} dB`, aiuto: 'Alzala se devi parlare forte. Abbassala se la stanza è rumorosa.' }],
      ['audio.microfoni_usati', 'elenco', { etichetta: 'Microfoni usati', voci: () => { const n = S.stato.audio.microfoni.length; return Array.from({ length: n - 1 }, (_, i) => [n - i, i ? String(n - i) : `Tutti e ${['', '', 'due', 'tre', 'quattro'][n]}`]); },
        aiuto: 'Con tutti capisce meglio se parlate in più persone. Usane meno solo se la musica o le risposte vanno a scatti. Quando lo cambi, per un secondo non ascolta.' }],
      ['audio.suoni', 'leva', { etichetta: 'Suoni di inizio e fine', aiuto: 'Un breve suono dice quando ascolta e quando ha finito.' }],
      ['audio.clock_microfoni_ridotto', 'leva', { etichetta: 'Rimedio per fili lunghi', aiuto: 'Lasciala spenta. Prova ad accenderla solo se i fili dei microfoni sono lunghi e i livelli saltano senza motivo.' }],
    ]), h('p.tenue', 'Spegnere i microfoni è un comando del programma, non stacca i fili. Se vuoi la certezza, stacca il cavo della corrente.'), conBluetooth() && S.stato.bluetooth.nome && campi([USCITA]), tasto('Prova il suono', async () => { if (await comando({ azione: 'prova_suono' })) avviso('Suono inviato. Se non lo senti, controlla volume e casse.'); })),
  },
  parola: {
    gruppo: 'Come si comporta', nome: 'Parola di attivazione', serve: 'parola',
    riga: (c) => (c.parola.attiva ? `«${c.parola.modelli?.find((m) => m.id === c.parola.modello)?.nome ?? c.parola.modello}»` : 'Spenta: si usa il tasto'),
    fai: () => pagina('Parola di attivazione', 'La parola si riconosce qui dentro: finché non la dici, la voce non esce da H-Buddy.', campi([
      ['parola.attiva', 'leva', { etichetta: 'Ascolta la parola', aiuto: 'Da spenta, per parlare si preme il tasto.' }],
      ['parola.modello', 'elenco', { etichetta: 'Quale parola', voci: () => (S.conf.parola.modelli || []).map((m) => [m.id, m.nome]), se: () => valore('parola.attiva') }],
      ['parola.sensibilita', 'cursore', { etichetta: 'Quanto è pronto a sentirla', se: () => valore('parola.attiva'), aiuto: 'Più è alto, più ti sente da lontano. Se si accende da solo, abbassalo.' }],
      ['audio.interrompibile', 'leva', { etichetta: 'Posso interromperti chiamandoti', se: () => valore('parola.attiva'), aiuto: 'Mentre risponde, ripeti la parola: si ferma e ascolta la nuova domanda. Parlare e basta non lo ferma. Da spenta, per fermarlo si preme il tasto.' }],
    ]), provaParola()),
  },
  luce: {
    gruppo: 'Come si comporta', nome: 'Luce', serve: 'luce', riga: (c) => (c.luce.attiva ? `Accesa, ${c.luce.luminosita}%` + (c.luce.notte ? ', più bassa di notte' : '') : 'Spenta'),
    fai: () => pagina('Luce', 'L’anello dice che cosa sta facendo H-Buddy.', campi([
      ['luce.attiva', 'leva', { etichetta: 'Usa la luce' }],
      ['luce.luminosita', 'cursore', { etichetta: 'Luminosità', min: 5, passo: 5, se: () => valore('luce.attiva') }],
      ['luce.notte', 'leva', { etichetta: 'Più bassa di notte', se: () => valore('luce.attiva') }],
      ['luce.notte_da', 'time', { etichetta: 'Dalle', se: () => valore('luce.attiva') && valore('luce.notte') }],
      ['luce.notte_a', 'time', { etichetta: 'Alle', se: () => valore('luce.attiva') && valore('luce.notte') }],
      ['luce.notte_luminosita', 'cursore', { etichetta: 'Luminosità di notte', passo: 5, dice: (v) => (v ? v + '%' : 'spenta'), se: () => valore('luce.attiva') && valore('luce.notte') }],
    ]), lampeggia()),
  },
  tasto: {
    gruppo: 'Come si comporta', nome: 'Tasto', serve: 'tasto', riga: (c) => TASTO[c.tasto.corto],
    fai: () => pagina('Tasto', 'Il tasto sopra H-Buddy fa tre cose, secondo quanto lo tieni premuto.', h('dl.gesti', [
      ['Un tocco', { parla: 'Ascolta la domanda. Se sta già ascoltando o rispondendo, si ferma.', ferma: 'Ferma la risposta.', niente: 'Non fa niente: l’hai scelto tu qui sotto.' }[S.conf.tasto.corto]],
      ['3 secondi', 'Quando lasci, spegne i microfoni o li riaccende. Da spenti l’anello resta rosso.'],
      ['10 secondi', S.conf.tasto.ripristino ? 'Cancella tutto e torna come nuovo. Dopo 6 secondi l’anello lampeggia rosso: se lasci il tasto lì, non succede niente.' : 'Non fa niente: l’hai scelto tu qui sotto.'],
    ].map(([a, b]) => h('div', h('dt', a), h('dd', b)))), h('hr.cucito'), campi([
      ['tasto.corto', 'scelta', { etichetta: 'Con un tocco', voci: vociTasto('parla', 'ferma', 'niente') }],
      ['tasto.ripristino', 'leva', { etichetta: 'Con 10 secondi cancella tutto', aiuto: 'È l’unico modo di rientrare se dimentichi la password.' }],
    ])),
  },
  wifi: { gruppo: 'Collegamenti', nome: 'Wi-Fi', serve: 'rete', fai: () => paginaWifi(),
    riga: (c, s) => (s.rete.collegata ? `${s.rete.ssid}, segnale ${segnale(s.rete.rssi)[1]}` : 'Non collegato'), guarda: (s) => !s.rete.collegata },
  assistente: { gruppo: 'Collegamenti', nome: 'Assistente di casa', serve: 'assistente', fai: () => paginaAssistente(),
    riga: (c, s) => (c.assistente.indirizzo === '' ? 'Non configurato' : !s.assistente.abbinato ? 'Da collegare' : s.assistente.collegato ? 'Collegato' : 'Non risponde'), guarda: (s) => !s.assistente.collegato },
  bluetooth: { gruppo: 'Collegamenti', nome: 'Bluetooth', vede: conBluetooth, fai: () => paginaBluetooth(),
    riga: (c, s) => (!s.bluetooth.nome ? 'Nessun altoparlante esterno' : s.bluetooth.nome + (s.bluetooth.collegato ? ', collegato' : ', non collegato')), guarda: (s) => !!s.bluetooth.nome && !s.bluetooth.collegato },
  mqtt: {
    gruppo: 'Collegamenti', nome: 'MQTT', serve: 'mqtt', riga: (c, s) => (!s.mqtt.attivo ? 'Spento' : s.mqtt.collegato ? 'Collegato' : 'Non riesce a collegarsi'), guarda: (s) => s.mqtt.attivo && !s.mqtt.collegato,
    fai: () => pagina('MQTT', 'Facoltativo. Mostra in Home Assistant volume, stato e segnale di H-Buddy. Domande e risposte non passano mai da qui.',
      S.stato.mqtt.attivo && !S.stato.mqtt.collegato && nota('avviso', S.stato.mqtt.errore || 'Non riesce a collegarsi. Controlla indirizzo, nome utente e password.'), campi([
        ['mqtt.attivo', 'leva', { etichetta: 'Usa MQTT' }],
        ...[['mqtt.indirizzo', 'text', { etichetta: 'Indirizzo del server', esempio: '192.168.1.10', tastiera: 'url' }],
          ['mqtt.porta', 'numero', { etichetta: 'Porta', lungo: 5 }],
          ['mqtt.utente', 'text', { etichetta: 'Nome utente', aiuto: 'Lascialo vuoto se il server non lo chiede.' }],
          ['mqtt.password', 'password', { etichetta: 'Password' }],
          ['mqtt.prefisso', 'text', { etichetta: 'Prefisso di ricerca', aiuto: 'Cambialo solo se l’hai cambiato anche in Home Assistant. Di solito è homeassistant.' }]]
          .map(([k, t, o]) => [k, t, { ...o, se: () => valore('mqtt.attivo') }]),
      ])),
  },
  nome: {
    gruppo: 'H-Buddy', nome: 'Nome e password', serve: 'generale', riga: (c) => c.generale.nome,
    fai: () => pagina('Nome e password', '', campi([
      ['generale.nome', 'text', { etichetta: 'Nome', lungo: 32, nome: true, aiuto: 'Di solito la stanza: Cucina, Salotto.' }]]), lampeggia(), h('hr.cucito'),
    h('h3', 'Password di questa pagina'), campi([
      ['accesso.password_attuale', 'password', { etichetta: 'Password di adesso', nuovo: true, completa: 'current-password' }],
      ['accesso.password', 'password', { etichetta: 'Password nuova', completa: 'new-password', aiuto: 'Almeno 8 caratteri.' }],
      ['accesso.durata_min', 'elenco', { etichetta: 'Chiudi la pagina dopo', voci: [[15, '15 minuti'], [60, '1 ora'], [480, '8 ore'], [1440, '1 giorno'], [10080, '7 giorni']], aiuto: 'Poi chiede di nuovo la password.' }],
    ])),
  },
  aggiorna: { gruppo: 'H-Buddy', nome: 'Aggiornamento', riga: (c, s) => 'Versione ' + s.versione, guarda: (s) => s.aggiornamento.annullato, fai: () => paginaAggiorna() },
  stato: { gruppo: 'H-Buddy', nome: 'Stato e riavvio', riga: (c, s) => 'Acceso da ' + durata(s.acceso_da_s), guarda: (s) => s.stato === 'errore', fai: () => paginaStato() },
};
// La scheda dice se riesce a seguire i microfoni in tempo: 0 bene, 1 al limite, 2 no.
const affanno = () => S.stato.audio.tempo_reale === 2 && (diConf('audio.microfoni_usati') > 2 ? 'H-Buddy fatica a seguire tutti i microfoni e può perdere parole. Usane uno in meno.' : 'H-Buddy fatica a seguire i microfoni e può perdere parole.');
const lampeggia = () => tasto('Fai lampeggiare la luce', async () => { if (await comando({ azione: 'identifica' })) avviso('Guarda H-Buddy: la luce lampeggia.'); });

// Quanto la scheda è sicura di aver sentito la parola, con il massimo tenuto per due secondi.
function provaParola() {
  const b = h('b'), m = h('i', { role: 'meter', 'aria-label': 'Quanto l’ha riconosciuta', 'aria-valuemin': '0', 'aria-valuemax': '100' }, b), t = h('p.tenue');
  let massimo = 0, quando = 0;
  const e = h('section.orecchie', { 'aria-labelledby': 'pp' }, h('h3#pp', 'Prova'), m, t);
  e.classList.add('prova');
  segui('modifiche', e, () => { e.hidden = !valore('parola.attiva') || !S.stato.audio.microfoni.some(Boolean); });
  return segui('misure', e, () => {
    const f = S.misure?.fiducia ?? 0;
    if (f >= massimo || Date.now() - quando > 2000) { massimo = f; quando = Date.now(); }
    const v = Math.round(massimo * 100);
    b.style.width = v + '%';
    m.setAttribute('aria-valuenow', v);
    const frase = S.stato.audio.muto ? 'I microfoni sono spenti.' : massimo > 0.8 ? 'Riconosciuta bene.' : massimo > 0.4 ? 'Quasi. Dilla più chiara o più vicino.' : 'Pronuncia la parola a voce normale.';
    if (t.textContent !== frase) t.textContent = frase;
  });
}

function elenco() {
  const e = h('nav', { 'aria-label': 'Impostazioni' });
  let prima = '';
  const disegna = () => {
    const c = S.conf, s = S.stato;
    if (!c) return;
    const righe = Object.entries(SEZIONI).filter(([, x]) => (!x.serve || c[x.serve]) && (!x.vede || x.vede())).map(([k, x]) => [k, x, x.riga(c, s), !!x.guarda?.(s)]);
    if (prima === (prima = JSON.stringify(righe.map(([k, , r, g]) => [k, r, g])))) return;
    const fuoco = e.contains(document.activeElement) && document.activeElement.getAttribute('href');
    svuota(e, ['Come si comporta', 'Collegamenti', 'H-Buddy'].map((g) => h('section.gruppo', h('hr.cucito'), h('h3', g),
      h('ul', righe.filter(([, x]) => x.gruppo === g).map(([k, x, r, guarda]) => h('li', h('a.riga' + (guarda ? '.guarda' : ''), { href: '#/' + k }, h('strong', x.nome), h('small', r))))))));
    if (fuoco) $(`a[href="${fuoco}"]`, e)?.focus();
  };
  segui('conf', e, disegna);
  return segui('stato', e, disegna);
}
function piede() {
  const scelta = h('select#aspetto', { onchange: () => aspetto(scelta.value) }, [['auto', 'Come il dispositivo'], ['chiaro', 'Chiaro'], ['scuro', 'Scuro']].map(([v, t]) => h('option', { value: v, selected: v === aspetto() }, t)));
  return h('footer', h('hr.cucito'), h('div.piede', h('div.campo', h('label', { for: 'aspetto' }, 'Colori della pagina'), scelta),
    tasto('Esci', async () => {
      try { await api('uscita', { metodo: 'POST' }); location.reload(); } catch (g) { avviso(g.message); }
    })));
}
