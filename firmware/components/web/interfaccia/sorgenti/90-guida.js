// Prima configurazione: tre passi, il collegamento, poi l'abbinamento. I dati si mandano una volta sola, alla fine dei passi.
const G = { passo: 1, ssid: '', password: null, protetta: true, nome: '', chiave: '' };

function guida(errore) {
  const passi = [null, passoRete, passoNome, passoChiave];
  const f = h('form.pila', { novalidate: true });
  const vai = (n) => { G.passo = n; guida(); };
  const [titolo, corpo, avanti] = passi[G.passo](f);
  f.onsubmit = (e) => { e.preventDefault(); if (avanti()) G.passo < 3 ? vai(G.passo + 1) : collega(); };
  metti(f, corpo, h('div.fila', h('button.tasto.pieno', G.passo < 3 ? 'Avanti' : 'Collega'), G.passo > 1 && tasto('Indietro', () => vai(G.passo - 1))));
  sola(h('div.titolo', h('p.tenue', `Prima configurazione di H-Buddy, passo ${G.passo} di 3`), h('h1', { tabindex: '-1' }, titolo)), f);
  if (errore) sbaglio(f, errore[0], errore[1])?.focus(); else if (G.passo > 1) $('input', f).focus();
}

function passoRete(f) {
  const nome = campo('g-ssid', 'Nome della rete', h('input#g-ssid', { type: 'text', value: G.ssid, maxlength: '32', autocomplete: 'off', autocapitalize: 'off', spellcheck: 'false', oninput: (e) => { G.ssid = e.target.value; G.protetta = true; lista.segna(); } }));
  const chiave = campoPassword('g-wifi', 'Password del Wi-Fi', { autocomplete: 'off', maxlength: '64', value: G.password || '', oninput: (e) => { G.password = e.target.value; } });
  const lista = reti(() => G.ssid, (x) => {
    G.ssid = x.ssid;
    G.protetta = x.protetta;
    $('input', nome).value = x.ssid;
    chiave.hidden = !x.protetta;
    sbaglio(f, 'g-ssid', '');
    if (x.protetta) $('input', chiave).focus();
  });
  chiave.hidden = !G.protetta;
  return ['Scegli il Wi-Fi di casa', [lista, nome, chiave], () => {
    if (!G.ssid.trim()) return sbaglio(f, 'g-ssid', 'Scegli una rete qui sopra, o scrivine il nome.').focus();
    if (!G.protetta) G.password = '';
    else if (G.password && G.password.length < 8) return sbaglio(f, 'g-wifi', 'La password di un Wi-Fi ha almeno 8 caratteri.').focus();
    return true;
  }];
}
function passoNome(f) {
  const c = campo('g-nome', 'Nome', h('input#g-nome', { type: 'text', value: G.nome, maxlength: '32', autocomplete: 'off', placeholder: 'Cucina', 'aria-describedby': 'g-nome-a g-nome-e', oninput: (e) => { G.nome = e.target.value; } }), 'Di solito la stanza in cui sta. Se lo lasci vuoto si chiama H-Buddy.');
  return ['Come si chiama?', c, () => true];
}
function passoChiave(f) {
  const c = campoPassword('g-chiave', 'Password della pagina', { autocomplete: 'new-password', value: G.chiave, oninput: (e) => { G.chiave = e.target.value; } }, 'Almeno 8 caratteri. Diversa da quella del Wi-Fi.');
  return ['Proteggi questa pagina', [h('p', 'La password serve a chi vuole cambiare le impostazioni di H-Buddy.'), c], () => {
    if (G.chiave.length < 8) return sbaglio(f, 'g-chiave', 'Usa almeno 8 caratteri.').focus();
    if (G.chiave === G.password) return sbaglio(f, 'g-chiave', 'È uguale a quella del Wi-Fi: scegline un’altra.').focus();
    return true;
  }];
}

async function collega() {
  const casella = h('div.pila', { role: 'status' }, h('p', 'Può volerci mezzo minuto. Se il telefono cambia rete da solo, torna su quella di H-Buddy.'));
  sola(h('div.titolo', h('h1', `Mi collego a «${G.ssid}»`)), casella);
  document.documentElement.dataset.stato = 'avvio';
  const torna = (passo, campoId, testo) => { G.passo = passo; document.documentElement.dataset.stato = 'configurazione'; guida([campoId, testo]); };
  try {
    const r = await api('config', { metodo: 'PATCH', attesa: 20000, corpo: { generale: { nome: G.nome.trim() || 'H-Buddy' }, rete: { ssid: G.ssid.trim(), password: G.password || '' }, accesso: { password: G.chiave } } });
    if (r.csrf) S.csrf = r.csrf;
  } catch (g) {
    const err = g.dati?.errori || {};
    if (err['rete.ssid']) return torna(1, 'g-ssid', err['rete.ssid']);
    if (err['rete.password']) return torna(1, 'g-wifi', err['rete.password']);
    if (err['generale.nome']) return torna(2, 'g-nome', err['generale.nome']);
    return torna(3, 'g-chiave', err['accesso.password'] || g.message);
  }
  for (const inizio = Date.now(); casella.isConnected; await attendi(1500)) {
    let s = null;
    try { s = await api('stato', { attesa: 4000, secondo: true }); } catch { /* la rete della scheda può sparire un momento: si riprova */ }
    if (s?.rete.collegata) { nuovoStato(s); return collegato(s); }
    if (s?.rete.errore) return torna(1, s.rete.errore === 'password' ? 'g-wifi' : 'g-ssid', guastoRete(s.rete.errore));
    if (Date.now() - inizio > 45000) {
      return svuota(casella, nota('avviso', 'Non ricevo più notizie da H-Buddy.'), h('ol.punti', [
        `Se l’anello non è arancione, è andata bene: collega il telefono a «${G.ssid}» e apri ${indirizzo()}.`,
        'Altrimenti collega il telefono alla rete che comincia con «H-Buddy» e riprova.'].map((t) => h('li', h('span', t)))),
      tasto('Riprova', () => location.reload(), '.pieno'));
    }
  }
}
const indirizzo = () => `http://${S.stato?.rete.nome_host || 'h-buddy'}.local`;

function collegato(s) {
  const e = h('div.pila', h('p', 'Da ora questa pagina si apre dalla rete di casa, a uno di questi indirizzi. Tienili da parte.'),
    h('ul.pila', [indirizzo(), 'http://' + s.rete.ip].map((u) => h('li', h('a', { href: u }, h('strong', u))))),
    h('p.tenue', `Prima ricollega il telefono a «${s.rete.ssid}».`), h('hr.cucito'), h('h2', 'Ultimo passo: l’assistente'),
    h('p', 'Se hai Home Assistant sottomano puoi collegarlo adesso. Se no lo fai dopo, dalla pagina iniziale.'),
    abbina(() => { avviso('Collegato all’assistente.'); entra(); }, true), tasto('Lo faccio dopo', entra));
  sola(h('div.titolo', h('h1', `${s.nome} è in rete`)), e);
}
