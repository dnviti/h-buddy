// Il sasso, con la luce vera, e i comandi di tutti i giorni.
const FRASI = {
  avvio: 'Si sta avviando', configurazione: 'Da configurare', senza_rete: 'Senza Wi-Fi', riposo: 'Pronto', ascolto: 'Ti ascolta',
  pensa: 'Sta pensando', parla: 'Sta parlando', muto: 'Microfoni spenti', errore: 'Qualcosa non va', aggiornamento: 'Si sta aggiornando',
};
const occupato = () => ['ascolto', 'pensa', 'parla'].includes(S.stato?.stato);

function sasso() {
  const e = h('div.sasso', $('#sasso').content.cloneNode(true));
  const svg = $('svg', e);
  segui('conf', e, () => { document.documentElement.dataset.luce = S.conf?.luce?.attiva === false ? 'no' : 'si'; });
  return segui('stato', e, () => svg.setAttribute('aria-label', 'H-Buddy. Luce: ' + (FRASI[document.documentElement.dataset.stato] || 'spenta')));
}

function spiega() {
  const s = S.stato;
  if (S.lontano) return ['Non lo raggiungo. Riprovo da solo ogni pochi secondi.'];
  if (s.stato === 'errore') return [s.errore || 'Guarda in Stato e riavvio che cosa è successo.', 'stato', 'Apri Stato e riavvio'];
  if (s.stato === 'senza_rete') return ['Cerca il Wi-Fi da solo. Se hai cambiato rete o password, scrivile qui.', 'wifi', 'Apri Wi-Fi'];
  if (occupato()) return [{ ascolto: 'Parla pure: ti ascolta H-Buddy, non questo dispositivo.', pensa: 'La risposta arriva tra poco.', parla: 'Puoi fermarlo quando vuoi.' }[s.stato]];
  if (S.conf?.assistente?.indirizzo === '') return ['L’assistente non è configurato: manca l’indirizzo di Home Assistant.', 'assistente', 'Scrivilo'];
  if (!s.assistente.abbinato) return ['Non è ancora collegato all’assistente di casa.', 'assistente', 'Collegalo'];
  if (!s.assistente.collegato) return ['L’assistente non risponde. Riprova da solo.', 'assistente', 'Vedi perché'];
  if (s.audio.muto) return ['Non ascolta, nemmeno la parola di attivazione. Per parlare riaccendili; intanto puoi scrivergli.'];
  if (!s.audio.microfoni.some(Boolean)) return [s.audio.microfoni.length ? 'I microfoni non sono collegati, ma puoi scrivergli.' : 'Per ora non ascolta: puoi scrivergli.'];
  if (s.stato !== 'riposo') return ['Ancora un momento.'];
  const p = S.conf?.parola, m = p?.modelli?.find((x) => x.id === p.modello);
  return [p?.attiva && m ? `Chiamalo con «${m.nome}» e fai la domanda.` : 'Premi Parla, qui o su H-Buddy, e fai la domanda.'];
}

function pezzo() {
  const frase = h('div.frase', { role: 'status' });
  let ultima = '';
  segui('conf', frase, () => { ultima = ''; });
  segui('stato', frase, () => {
    const [testo, dove, voce] = spiega(), titolo = S.lontano ? 'Non raggiungibile' : FRASI[S.stato.audio.muto && S.stato.stato === 'riposo' ? 'muto' : S.stato.stato];
    if (ultima === (ultima = titolo + testo)) return;
    svuota(frase, h('h2', titolo), h('p', testo), dove && h('a', { href: '#/' + dove }, voce));
  });

  let invio;
  const quanto = h('output', { for: 'vol' });
  const vol = h('input.filo#vol', { type: 'range', min: '0', max: '100', step: '1',
    oninput: () => { segna(+vol.value); clearTimeout(invio); invio = setTimeout(manda, 180); } });
  const segna = (v) => { quanto.textContent = v ? v + '%' : 'zero'; vol.style.setProperty('--v', v + '%'); vol.setAttribute('aria-valuetext', v + ' per cento'); };
  async function manda() {
    const v = +vol.value;
    if (await comando({ azione: 'volume', valore: v })) S.stato.audio.volume = v;
    invio = null;
    if (S.conf?.audio) S.conf.audio.volume = S.stato.audio.volume;
  }
  const volume = h('div.volume', h('label', { for: 'vol' }, 'Volume'), quanto, vol);
  segui('stato', volume, () => {
    vol.disabled = S.lontano;
    if (!invio && document.activeElement !== vol || !quanto.textContent) { vol.value = S.stato.audio.volume; segna(S.stato.audio.volume); }
  });
  return h('aside.pezzo', { 'aria-label': 'H-Buddy' }, onde(sasso()), frase, parla(), riquadroMusica(volume), microfoni());
}

// Il tasto dell'altoparlante, qui. Per interrompere manda «ferma», che ha lo stesso effetto ma non riapre
// i microfoni se la risposta è finita un attimo prima del tocco.
const ESITI = {
  muto: 'I microfoni sono spenti. Riaccendili per parlare.',
  senza_microfoni: 'I microfoni di H-Buddy non sono collegati. Scrivi la domanda qui sotto.',
  senza_rete: 'L’assistente non risponde. H-Buddy riprova da solo.',
  occupato: 'In questo momento non può ascoltare. Riprova tra poco.',
};
function parla() {
  const b = h('button.parla', { type: 'button', 'aria-describedby': 'chi-ascolta', onclick: premi });
  const nota = h('p.tenue#chi-ascolta', 'Ascoltano i microfoni di H-Buddy, non quelli di questo dispositivo.');
  let fermo = false;
  const disegna = () => {
    const s = S.stato, voce = { ascolto: 'Annulla', pensa: 'Ferma', parla: 'Ferma' }[s.stato];
    const puo = !S.lontano && s.stato === 'riposo' && s.assistente.collegato && !s.audio.muto && s.audio.microfoni.some(Boolean);
    b.textContent = voce || 'Parla';
    b.disabled = fermo || S.lontano || !(voce || puo);
    nota.hidden = !puo;
  };
  async function premi() {
    const azione = occupato() ? 'ferma' : 'tasto';
    fermo = true;
    disegna();
    try {
      const { esito } = await api('comando', { metodo: 'POST', corpo: { azione } });
      if (ESITI[esito]) avviso(ESITI[esito]);
    } catch (g) { avviso(g.message); }
    await Promise.all([leggiStato(), attendi(500)]); // la scheda accetta una pressione ogni mezzo secondo
    fermo = false;
    disegna();
    if (document.activeElement === document.body) b.focus();
  }
  return segui('stato', h('div.tastone', b, nota, interruttoreMicrofoni()), disegna);
}
function interruttoreMicrofoni() {
  const b = tasto('', async () => {
    const attivo = !S.stato.audio.muto;
    b.disabled = true;
    try { // si dice «spenti» solo se lo conferma la scheda
      const { muto } = await api('comando', { metodo: 'POST', corpo: { azione: 'muto', attivo } });
      avviso(muto !== attivo ? 'Non ci sono riuscito. Riprova.' : muto ? 'Microfoni spenti.' : 'Microfoni accesi.');
    } catch (g) { avviso(g.message); }
    await leggiStato();
    disegna();
    if (document.activeElement === document.body) b.focus();
  });
  const disegna = () => {
    const { muto, microfoni } = S.stato.audio;
    b.textContent = muto ? 'Riaccendi i microfoni' : 'Spegni i microfoni';
    b.classList.toggle('pieno', muto);
    b.disabled = S.lontano;
    b.hidden = !microfoni.length;
  };
  return segui('stato', b, disegna);
}

// Nomi dalla posizione dichiarata dalla scheda (millimetri dal centro, x a destra di chi sta davanti, y verso il dietro).
const LATI = ['Davanti', 'Davanti a destra', 'Destra', 'Dietro a destra', 'Dietro', 'Dietro a sinistra', 'Sinistra', 'Davanti a sinistra'];
function posto(i) {
  const { microfoni, posizioni } = S.stato.audio, p = posizioni?.[i];
  if (p) return LATI[(Math.round(Math.atan2(p[0], -p[1]) / (Math.PI / 4)) + 8) % 8];
  return microfoni.length === 2 ? ['Sinistra', 'Destra'][i] : 'Microfono ' + (i + 1);
}
const inUso = (i) => S.stato.audio.usati?.[i] ?? true;
const quantiInUso = () => S.stato.audio.microfoni.filter((_, i) => inUso(i)).length;
const quantoForte = (db) => Math.max(0, Math.min(1, (db + 70) / 70));

// Le onde arrivano dalla parte in cui c'è la voce, tutt'attorno; ogni microfono si colora quanto sente.
function onde(e) {
  const g = $('.s-onde', e), gira = $('.s-gira', e), dove = $('.s-microfoni', e);
  let angolo = 0, sente = [], prima = '';
  segui('stato', e, () => {
    const a = S.stato?.audio, vivi = a?.microfoni || [];
    if (prima === (prima = JSON.stringify([vivi, a?.posizioni, a?.usati, a?.muto]))) return;
    sente = [];
    svuota(dove, vivi.map((vivo, i) => {
      const [x, y] = a.posizioni?.[i] || (vivi.length === 2 ? [i ? 35 : -35, 0] : [0, 0]);
      const ovale = (classe) => {
        const o = document.createElementNS('http://www.w3.org/2000/svg', 'ellipse');
        for (const [k, v] of Object.entries({ class: classe, cx: 750 + x * 5.73, cy: 293 - y * 2.29, rx: 62, ry: 25 })) o.setAttribute(k, v);
        return o;
      };
      const m = document.createElementNS('http://www.w3.org/2000/svg', 'g');
      m.setAttribute('class', 's-mic' + (a.muto || !inUso(i) ? ' fermo' : !vivo && vivi.some(Boolean) ? ' guasto' : ''));
      if (vivi.length > 2 && !a.posizioni) return null; // meglio nessun disegno che uno sbagliato
      m.append(ovale('s-tasto'), sente[i] = ovale('s-sente'));
      return m;
    }));
  });
  return segui('misure', e, () => {
    const m = S.misure, forte = m ? Math.max(...m.livelli) : -90;
    sente.forEach((x, i) => { x.style.opacity = m && !m.muto && inUso(i) && m.livelli[i] != null ? quantoForte(m.livelli[i]) : 0; });
    const viva = !!m && m.direzione != null && forte > -55 && !m.muto;
    g.classList.toggle('viva', viva);
    if (!viva) return;
    angolo += (((-m.direzione - angolo) % 360) + 540) % 360 - 180; // la via più corta, anche passando da dietro
    gira.style.transform = `rotate(${angolo}deg)`;
    g.dataset.forza = forte > -25 ? 3 : forte > -40 ? 2 : 1;
  });
}
// Con due microfoni in uso davanti e dietro si confondono: si dice solo il lato.
function parteVoce(g, quanti) {
  const a = Math.abs(g), lato = g < 0 ? 'sinistra' : 'destra';
  if (a < 22.5) return 'da davanti';
  if (quanti < 3 || (a >= 67.5 && a < 112.5)) return 'da ' + lato;
  return a < 67.5 ? 'da davanti a ' + lato : a < 157.5 ? 'da dietro a ' + lato : 'da dietro';
}

function microfoni() {
  const e = h('section.orecchie', { 'aria-labelledby': 'mt' });
  let forma = '';
  let barre = [], dove;
  const disegna = () => {
    const mic = S.stato.audio.microfoni, muto = S.stato.audio.muto;
    if (forma === (forma = JSON.stringify([S.stato.audio.usati, mic, muto, S.vivo, S.lontano]))) return;
    barre = [];
    if (S.lontano) return svuota(e);
    e.classList.toggle('tre', mic.length > 2);
    dove = null;
    if (muto) return svuota(e, h('h3#mt', 'Microfoni'), h('p.tenue', 'Spenti. H-Buddy non sente niente.'));
    if (!mic.some(Boolean)) {
      return svuota(e, h('h3#mt', 'Microfoni'), mic.length ? nota('avviso', 'Non sento nessun microfono. Se non li hai ancora montati è normale; altrimenti controlla i cavetti dentro la scatola.') : nota('', 'Il programma installato su questa scheda non usa i microfoni.'));
    }
    const riga = (i) => {
      const nome = posto(i);
      if (!inUso(i)) return h('div.livello', h('span', nome), h('span.tenue', 'a riposo'));
      const b = h('b');
      const m = h('i', { role: 'meter', 'aria-label': 'Microfono, ' + nome.toLowerCase(), 'aria-valuemin': '0', 'aria-valuemax': '100', 'aria-valuenow': '0' }, b);
      barre.push([b, m, i]);
      return h('div.livello', h('span', nome), mic[i] ? m : h('span.tenue', 'non risponde'));
    };
    dove = h('p.tenue');
    svuota(e, h('h3#mt', 'Che cosa sente'), mic.map((_, i) => riga(i)), dove);
  };
  segui('stato', e, disegna);
  let giro = 0;
  segui('misure', e, () => {
    disegna();
    const m = S.misure;
    for (const [b, meter, i] of barre) {
      const v = m && !m.muto ? Math.round(quantoForte(m.livelli[i]) * 100) : 0;
      b.style.width = v + '%';
      if (giro % 10 === 0) meter.setAttribute('aria-valuenow', v);
    }
    if (dove && giro++ % 5 === 0) {
      dove.textContent = !m ? 'Mi collego ai microfoni…'
        : Math.max(...m.livelli) <= -55 ? 'Nessuna voce vicina.' : m.direzione == null ? 'Sente qualcosa, ma non capisce da dove.' : `La voce arriva ${parteVoce(m.direzione, quantiInUso())}.`;
    }
  });
  return e;
}

function chiedi() {
  const t = h('textarea#domanda', { rows: '1', maxlength: '500', enterkeyhint: 'send', placeholder: 'Piove domani?',
    onkeydown: (e) => { if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) { e.preventDefault(); f.requestSubmit(); } } });
  const b = h('button.tasto.pieno', 'Chiedi');
  const perche = h('p.tenue#perche');
  const f = h('form.chiedi', {
    onsubmit: async (e) => {
      e.preventDefault();
      const testo = t.value.trim();
      if (!testo || b.disabled) return t.focus();
      S.dialogo = { domanda: testo, fase: 'attesa', da: Date.now() };
      avverti('dialogo');
      try { await api('chiedi', { metodo: 'POST', corpo: { testo } }); t.value = ''; } catch (g) {
        S.dialogo = { domanda: testo, errore: g.message, fase: 'errore' };
        avverti('dialogo');
      }
    },
  }, h('h2', h('label', { for: 'domanda' }, 'Chiedi qualcosa')), h('div.dentro', t, b), perche);
  t.setAttribute('aria-describedby', 'perche');
  segui('stato', f, () => {
    const pronto = S.stato.assistente.collegato && !S.lontano;
    b.disabled = !pronto || occupato();
    perche.textContent = pronto ? '' : S.lontano ? 'Aspetto che H-Buddy torni raggiungibile.' : S.stato.assistente.abbinato ? 'Aspetto che l’assistente risponda.' : 'Prima collega H-Buddy all’assistente.';
    perche.hidden = pronto;
  });
  const botta = h('div.botta', { 'aria-live': 'polite' });
  const lento = setInterval(() => { if (!botta.isConnected) clearInterval(lento); else if (S.dialogo?.fase === 'attesa') disegna(); }, 5000);
  let prima = '';
  function disegna() {
    const d = S.dialogo;
    botta.hidden = !d;
    if (!d) return;
    const tardi = Date.now() - d.da > 25000;
    if (prima === (prima = JSON.stringify([d.domanda, d.risposta, d.errore, d.fase, tardi, S.vivo]))) return;
    svuota(botta, d.domanda && h('p.detto', d.domanda),
      d.fase === 'attesa' && h('p.tenue', !S.vivo ? 'Domanda inviata. Aspetto il collegamento per mostrarti la risposta.' : tardi ? 'Ci sta mettendo più del solito. Aspetto ancora.' : 'Sta pensando…'),
      d.fase === 'pronta' && h('p.risposta', d.risposta), d.fase === 'vuota' && h('p.tenue', 'Fermato prima della risposta.'),
      d.fase === 'errore' && nota('male', d.errore));
  }
  segui('dialogo', botta, disegna);
  segui('misure', botta, disegna);
  f.append(botta);
  return f;
}
