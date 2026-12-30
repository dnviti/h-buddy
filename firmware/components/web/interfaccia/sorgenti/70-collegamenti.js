// Wi-Fi e abbinamento con l'assistente: pezzi usati anche dalla prima configurazione.
function reti(scelta, quandoScelta) {
  const e = h('div.pila', { role: 'group', 'aria-label': 'Reti Wi-Fi vicine' });
  let via = false;
  async function cerca() {
    if (via) return;
    via = true;
    svuota(e, h('p.tenue', { role: 'status' }, 'Cerco le reti vicine…'));
    let r;
    try {
      for (let i = 0; i < 12; i++) {
        r = await api('reti');
        if (!r.in_corso) break;
        await attendi(1500);
      }
    } catch (g) { r = { errore: g.message }; }
    via = false;
    const viste = new Map();
    for (const x of r.reti || []) if (x.ssid && !(viste.get(x.ssid)?.rssi >= x.rssi)) viste.set(x.ssid, x);
    const lista = [...viste.values()].sort((a, b) => b.rssi - a.rssi);
    svuota(e, r.errore ? nota('male', r.errore) : !lista.length && nota('avviso', 'Non vedo nessuna rete. H-Buddy usa solo il Wi-Fi a 2,4 GHz: controlla che il router lo tenga acceso.'),
      h('div.reti', lista.map((x) => {
        const [n, voce] = segnale(x.rssi);
        return h('button', { type: 'button', 'data-ssid': x.ssid, 'aria-pressed': String(x.ssid === scelta()), onclick: () => { quandoScelta(x); segna(); } },
          h('span.tacche', { 'aria-hidden': 'true' }, [1, 2, 3, 4].map((i) => h(i <= n ? 'i.si' : 'i'))),
          h('strong', x.ssid, h('span.solo-voce', `, segnale ${voce}, ${x.protetta ? 'con password' : 'senza password'}`)), h('span'), h('small', { 'aria-hidden': 'true' }, x.protetta ? 'Segnale ' + voce : 'Aperta, senza password'));
      })), h('button.legame', { type: 'button', onclick: cerca }, 'Cerca di nuovo'));
  }
  const segna = () => e.querySelectorAll('[data-ssid]').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.ssid === scelta())));
  e.segna = segna;
  cerca();
  return e;
}

function paginaWifi() {
  const s = S.stato.rete, parti = campi([
    ['rete.ssid', 'text', { etichetta: 'Nome della rete', lungo: 32 }],
    ['rete.password', 'password', { etichetta: 'Password del Wi-Fi' }]]);
  const dove = h('div.pila');
  const apri = tasto('Scegli un’altra rete', () => {
    apri.remove();
    dove.append(reti(() => valore('rete.ssid'), (x) => {
      $('#rete-ssid').value = x.ssid;
      cambia('rete.ssid', x.ssid);
      cambia('rete.password', x.protetta ? null : '');
      const p = $('#rete-password');
      p.value = '';
      p.placeholder = x.protetta ? '' : 'Non serve';
      if (x.protetta) p.focus();
    }));
  });
  const fisso = () => valore('rete.ip_fisso');
  return pagina('Wi-Fi', '', s.collegata
    ? h('dl.dati', [['Collegato a', s.ssid], ['Segnale', segnale(s.rssi)[1]], ['Indirizzo', s.ip], ['Nome sulla rete', s.nome_host + '.local'], ['Codice della scheda', s.mac]].map(([a, b]) => h('div', h('dt', a), h('dd', b))))
    : nota('avviso', guastoRete(s.errore)), h('hr.cucito'), h('h3', 'Cambia rete'), dove, apri, parti,
  h('details', { open: !!fisso() }, h('summary', 'Indirizzo sulla rete'), h('div.pila', campi([
    ['rete.nome_host', 'text', { etichetta: 'Nome sulla rete', lungo: 32, aiuto: 'Con questo nome apri la pagina: solo lettere minuscole, numeri e trattini.' }],
    ['rete.ip_fisso', 'leva', { etichetta: 'Indirizzo fisso', aiuto: 'Se non sai che cos’è, lascialo spento.' }],
    ['rete.ip', 'text', { etichetta: 'Indirizzo', tastiera: 'decimal', se: fisso }],
    ['rete.maschera', 'text', { etichetta: 'Maschera', tastiera: 'decimal', se: fisso }],
    ['rete.gateway', 'text', { etichetta: 'Router', tastiera: 'decimal', se: fisso }],
    ['rete.dns', 'text', { etichetta: 'DNS', tastiera: 'decimal', aiuto: 'Se lo lasci vuoto usa il router.', se: fisso }]]))));
}
const guastoRete = (e) => ({ password: 'La password del Wi-Fi non è giusta.', non_trovata: 'La rete non si vede. Forse è lontana, spenta o solo a 5 GHz.', indirizzo: 'Collegato al Wi-Fi, ma il router non gli ha dato un indirizzo.' }[e] || 'Non è collegato al Wi-Fi.');

// Codice di abbinamento con il conto alla rovescia; quando Home Assistant lo accetta, la pagina se ne accorge da sola.
function abbina(fatto, chiediIndirizzo) {
  const e = h('div.pila');
  const parti = () => svuota(e, tasto('Mostra il codice', chiedi, '.pieno'));
  // Alla prima configurazione l'indirizzo non c'è ancora: si scrive qui e si salva, poi arriva il codice.
  function conIndirizzo() {
    const i = h('input#g-ha', { type: 'url', maxlength: '96', autocomplete: 'off', autocapitalize: 'off', spellcheck: 'false', placeholder: 'https://casa.example.org', 'aria-describedby': 'g-ha-a g-ha-e' });
    const f = h('form.pila', { novalidate: true, onsubmit: async (ev) => {
      ev.preventDefault();
      const indirizzo = i.value.trim();
      if (!indirizzo) return sbaglio(f, 'g-ha', 'Scrivi l’indirizzo di Home Assistant.').focus();
      try { await api('config', { metodo: 'PATCH', corpo: { assistente: { indirizzo } } }); } catch (g) { return sbaglio(f, 'g-ha', g.dati?.errori?.['assistente.indirizzo'] || g.message).focus(); }
      chiedi();
    } }, campo('g-ha', 'Indirizzo di Home Assistant', i, 'Deve cominciare con https://'), h('button.tasto.pieno', 'Mostra il codice'));
    svuota(e, f);
  }
  async function chiedi() {
    let r;
    try { r = await api('assistente/abbina', { metodo: 'POST' }); } catch (g) { svuota(e, nota('male', g.message), tasto('Riprova', chiedi)); return; }
    const fine = Date.now() + r.scade_s * 1000, resta = h('p.tenue');
    svuota(e, h('div.codice', h('p', 'Codice da scrivere in Home Assistant'),
      h('output', { 'aria-label': r.codice.split('').join(' ') }, r.codice.slice(0, 3) + ' ' + r.codice.slice(3)), resta),
    h('ol.punti', ['In Home Assistant apri Impostazioni, poi Dispositivi e servizi.', 'Scegli «Conoscenza di casa», premi Configura e poi «Abbina un H-Buddy».', 'Scrivi il codice e controlla che cosa gli permetti: all’inizio è tutto acceso.'].map((t) => h('li', h('span', t)))),
    h('p', { role: 'status' }, 'Aspetto Home Assistant…'));
    while (e.isConnected) {
      const m = Math.max(0, Math.ceil((fine - Date.now()) / 1000));
      resta.textContent = `Vale ancora ${Math.floor(m / 60)}:${String(m % 60).padStart(2, '0')}`;
      if (!m) return svuota(e, nota('avviso', 'Il codice è scaduto.'), tasto('Mostra un codice nuovo', chiedi, '.pieno'));
      if (m % 2 === 0) await leggiStato();
      if (S.stato.assistente.abbinato) return fatto();
      await attendi(1000);
    }
  }
  chiediIndirizzo ? conIndirizzo() : parti();
  return e;
}

function paginaAssistente() {
  const s = S.stato.assistente;
  const stacca = async () => {
    if (!(await conferma('Scollegare l’assistente?', 'H-Buddy non risponderà più finché non lo colleghi di nuovo con un codice.', 'Scollega', '.pieno.male'))) return;
    try { await api('assistente/abbina', { metodo: 'DELETE' }); await leggiStato(); mostra(); avviso('Scollegato.'); } catch (g) { avviso(g.message); }
  };
  const chi = h('div.nota', h('p', h('strong', 'H-Buddy'), h('br'), h('span.mac', S.stato.rete.mac.toLowerCase())),
    h('p', 'Con questo nome e questo numero lo trovi in Home Assistant, tra i dispositivi e nel registro di ciò che ha fatto.'));
  const manca = diConf('assistente.indirizzo') === '';
  const indirizzo = campi([['assistente.indirizzo', 'url', { etichetta: 'Indirizzo di Home Assistant', lungo: 96, tastiera: 'url', esempio: 'https://casa.example.org', aiuto: 'Deve cominciare con https://' }]]);
  return pagina('Assistente di casa', 'È lui che capisce le domande e prepara le risposte. Sta in Home Assistant.',
    manca ? [nota('avviso', 'Non configurato. Scrivi l’indirizzo di Home Assistant e premi Salva.'), indirizzo, s.abbinato && tasto('Scollega', stacca, '.male')]
      : s.abbinato
        ? [s.collegato ? nota('bene', 'Collegato e pronto.' + (s.ritardo_ms > 400 ? ' La rete però è lenta: le risposte possono tardare.' : '')) : nota('avviso', s.errore || 'Non risponde. Controlla che Home Assistant sia acceso: qui riprovo da solo.'), tasto('Scollega', stacca, '.male')]
        : [s.errore && nota('avviso', s.errore), h('p', 'Si collega con un codice di sei cifre che vale cinque minuti.'), abbina(() => { mostra(); avviso('Collegato all’assistente.'); })],
    h('hr.cucito'), h('h3', 'Come si presenta'), chi, h('h3', 'Che cosa può fare'),
    h('p', 'Si decide solo in Home Assistant, non da questa pagina. Vale subito, anche mentre è collegato.'),
    h('ul.punti.senza', h('li', h('span', h('strong', 'Le cose della casa'), h('br'), 'Impostazioni, Assistenti vocali, Esponi. Può vedere e comandare solo quelle spuntate.')),
      h('li', h('span', h('strong', 'Comandi, telecamere, archivio e dati riservati'), h('br'), 'Impostazioni, Dispositivi e servizi, Conoscenza di casa, Configura, «Permessi di un H-Buddy».'))),
    h('p.tenue', 'Non riconosce chi parla: chiunque sia nella stanza può usarlo. Per le azioni importanti chiede conferma.'),
    !manca && [h('hr.cucito'), indirizzo]);
}
