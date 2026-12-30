// Moduli delle impostazioni: mostrano solo i campi che la scheda ha davvero e tengono le modifiche finché non si salva.
const modifiche = new Map();
const diConf = (k) => { const [a, b] = k.split('.'); return S.conf?.[a]?.[b]; };
const valore = (k) => (modifiche.has(k) ? modifiche.get(k) : diConf(k));
function cambia(k, v) {
  const prima = diConf(k);
  const segreta = prima && typeof prima === 'object';
  if (segreta || prima === undefined ? v == null : prima === v) modifiche.delete(k); else modifiche.set(k, v);
  sbaglio(document, k, '');
  avverti('modifiche');
}

function campoDa(c) {
  const [k, tipo] = c;
  const { etichetta, aiuto, se, ...o } = c[2];
  const ora = valore(k);
  if (ora === undefined && !o.nuovo) return null;
  const id = k.replace('.', '-'), desc = `${id}-a ${id}-e`;
  let e;
  if (tipo === 'leva') {
    e = h('div.campo', h('div.leva', h('label', { for: id }, h('strong', etichetta)),
      h('input', { id, type: 'checkbox', role: 'switch', checked: !!ora, 'aria-describedby': desc, onchange: (ev) => cambia(k, ev.target.checked) }),
      aiuto && h('small', { id: id + '-a' }, aiuto)), h('p.sbaglio', { id: id + '-e', hidden: true }));
  } else if (tipo === 'scelta') {
    e = h('fieldset.campo', h('legend', etichetta), aiuto && h('small', aiuto), h('div.scelte', Object.entries(o.voci).map(([v, t]) =>
      h('label', h('input', { type: 'radio', name: id, value: v, checked: String(ora) === v, onchange: () => cambia(k, v) }), t))), h('p.sbaglio', { hidden: true }));
  } else if (tipo === 'elenco') {
    const voci = typeof o.voci === 'function' ? o.voci() : o.voci;
    if (!voci.some(([v]) => v === ora)) voci.push([ora, typeof ora === 'number' ? ora + ' minuti' : ora]);
    e = campo(id, etichetta, h('select', { id, 'aria-describedby': desc, onchange: (ev) => cambia(k, voci[ev.target.selectedIndex][0]) },
      voci.map(([v, t]) => h('option', { selected: v === ora }, t))), aiuto);
  } else if (tipo === 'cursore') {
    const q = h('output', { for: id });
    const i = h('input.filo', { id, type: 'range', min: o.min ?? 0, max: o.max ?? 100, step: o.passo ?? 1, 'aria-describedby': desc,
      oninput: () => { segna(); cambia(k, +i.value); } });
    const segna = () => {
      q.textContent = o.dice ? o.dice(+i.value) : i.value + '%';
      i.style.setProperty('--v', ((i.value - i.min) / (i.max - i.min)) * 100 + '%');
      i.setAttribute('aria-valuetext', q.textContent);
    };
    i.value = ora;
    segna();
    e = h('div.campo', h('div.capi', h('label', { for: id }, h('strong', etichetta)), q), i, aiuto && h('small', { id: id + '-a' }, aiuto), h('p.sbaglio', { id: id + '-e', hidden: true }));
  } else if (tipo === 'password') {
    e = campoPassword(id, etichetta, { autocomplete: o.completa || 'off', placeholder: diConf(k)?.impostata ? 'Già scelta' : '', value: modifiche.get(k) || '',
      oninput: (ev) => cambia(k, ev.target.value || null) }, aiuto);
  } else {
    e = campo(id, etichetta, h('input', { id, type: tipo === 'numero' ? 'text' : tipo, inputmode: tipo === 'numero' ? 'numeric' : o.tastiera,
      maxlength: o.lungo || 64, autocomplete: 'off', autocapitalize: o.nome ? 'sentences' : 'off', spellcheck: 'false', placeholder: o.esempio, value: String(ora ?? ''), 'aria-describedby': desc,
      oninput: (ev) => { const v = ev.target.value.trim(); cambia(k, tipo === 'numero' && /^\d+$/.test(v) ? +v : v); } }), aiuto);
  }
  e.dataset.campo = k;
  if (se) segui('modifiche', e, () => { e.hidden = !se(); });
  return e;
}
const campi = (elenco) => elenco.map(campoDa);

// Controlli che si possono fare senza chiedere alla scheda; il resto lo dice lei, campo per campo.
const IP = /^(25[0-5]|2[0-4]\d|1?\d?\d)(\.(25[0-5]|2[0-4]\d|1?\d?\d)){3}$/;
function controlla() {
  const e = {};
  const serve = (k, testo) => { if (valore(k) !== undefined && !String(valore(k) ?? '').trim()) e[k] = testo; };
  serve('generale.nome', 'Dagli un nome, per esempio Cucina.');
  serve('rete.ssid', 'Scegli o scrivi il nome della rete.');
  if (modifiche.get('rete.ssid') && !modifiche.has('rete.password')) e['rete.password'] = 'Scrivi la password di questa rete. Se è aperta, sceglila dall’elenco.';
  if (valore('mqtt.attivo')) {
    serve('mqtt.indirizzo', 'Scrivi l’indirizzo del server.');
    const p = valore('mqtt.porta');
    if (p !== undefined && !(Number.isInteger(p) && p > 0 && p < 65536)) e['mqtt.porta'] = 'La porta è un numero da 1 a 65535. Di solito è 1883.';
  }
  if (valore('rete.ip_fisso')) for (const c of ['ip', 'maschera', 'gateway', 'dns']) if (!IP.test(valore('rete.' + c) || '') && (c !== 'dns' || valore('rete.dns'))) e['rete.' + c] = 'Servono quattro numeri con i punti, per esempio 192.168.1.60.';
  const n = modifiche.get('accesso.password');
  if (n != null) {
    if (n.length < 8) e['accesso.password'] = 'Usa almeno 8 caratteri.';
    if (!modifiche.get('accesso.password_attuale')) e['accesso.password_attuale'] = 'Scrivi la password che usi adesso.';
  }
  return e;
}
function segnaErrori(errori) {
  let primo;
  const orfani = [];
  for (const [k, t] of Object.entries(errori)) {
    const i = sbaglio($('main'), k, t);
    if (!i) orfani.push(t);
    else if (!i.closest('[hidden]')) { i.closest('details')?.setAttribute('open', ''); primo ||= i; }
  }
  primo?.focus();
  avviso(orfani[0] || 'Controlla i campi segnati in rosso.');
}

let salvando = false;
async function salva() {
  if (salvando) return false;
  $('#avvisi').replaceChildren();
  const errori = controlla();
  if (Object.keys(errori).length) { segnaErrori(errori); return false; }
  if (modifiche.has('mqtt.utente') && !modifiche.get('mqtt.utente')) modifiche.set('mqtt.password', '');
  const rete = [...modifiche.keys()].some((k) => k.startsWith('rete.'));
  if (rete && !(await conferma('Cambiare il collegamento?', 'Per qualche secondo la pagina può perdere H-Buddy. Se cambi rete, collega anche questo dispositivo a quella nuova.', 'Cambia'))) return false;
  const corpo = {};
  for (const [k, v] of modifiche) { const [a, b] = k.split('.'); (corpo[a] ||= {})[b] = v; }
  salvando = true;
  avverti('modifiche');
  try {
    const r = await api('config', { metodo: 'PATCH', corpo });
    modifiche.clear();
    if (r.csrf) S.csrf = r.csrf;
    if (r.riavvio_necessario) S.riavvioServe = true;
    avviso(rete ? 'Salvato. H-Buddy cambia collegamento.' : 'Salvato.');
    await leggiConf().catch(() => {});
    await leggiStato();
    salvando = false;
    mostra({ fermo: true });
    return true;
  } catch (e) {
    if (e.dati?.errori) segnaErrori(e.dati.errori); else avviso(e.message);
    return false;
  } finally { salvando = false; avverti('modifiche'); }
}
function annulla() { modifiche.clear(); avverti('modifiche'); mostra({ fermo: true }); }

function barraSalva() {
  const testo = h('span', { role: 'status' });
  const si = tasto('Salva', salva, '.pieno');
  const e = h('div.salva', { role: 'region', 'aria-label': 'Modifiche' }, testo, h('div.fila', tasto('Annulla', annulla), si));
  return segui('modifiche', e, () => {
    const n = modifiche.size;
    e.hidden = !n;
    document.body.classList.toggle('ha-salva', !!n);
    testo.textContent = !n ? '' : salvando ? 'Salvo…' : n === 1 ? 'Una modifica da salvare' : n + ' modifiche da salvare';
    si.disabled = salvando;
  });
}
// Prima di lasciare una pagina con modifiche: salva, scarta o resta. Vero se si può andare.
async function lascia() {
  if (!modifiche.size) return true;
  const r = await finestra('Salvare le modifiche?', h('p', 'Hai cambiato qualcosa in questa pagina.'), [['salva', 'Salva', '.pieno'], ['scarta', 'Non salvare'], ['resta', 'Resta qui']]);
  if (r === 'salva') return salva();
  if (r === 'scarta') { modifiche.clear(); avverti('modifiche'); return true; }
  return false;
}
addEventListener('beforeunload', (e) => { if (modifiche.size) e.preventDefault(); });
