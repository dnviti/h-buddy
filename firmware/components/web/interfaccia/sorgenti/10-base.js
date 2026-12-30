// Costruzione della pagina, stato condiviso, avvisi e finestre di conferma.
const S = {
  dentro: false, stato: null, conf: null, misure: null, csrf: '', lontano: false, vivo: false, riparte: null,
  dialogo: null, riavvioServe: false,
};
const $ = (sel, da = document) => da.querySelector(sel);

// h('div.classe#id', {attributi}, figli…): il testo resta sempre testo, mai HTML.
function h(tipo, attr, ...figli) {
  const [, nome, resto] = tipo.match(/^([a-z0-9]+)(.*)$/);
  const e = document.createElement(nome);
  for (const p of resto.match(/[.#][^.#]+/g) || []) p[0] === '.' ? e.classList.add(p.slice(1)) : (e.id = p.slice(1));
  if (attr && (typeof attr !== 'object' || attr.nodeType || Array.isArray(attr))) { figli.unshift(attr); attr = null; }
  for (const [k, v] of Object.entries(attr || {})) {
    if (v == null || v === false) continue;
    if (k.startsWith('on')) e.addEventListener(k.slice(2), v);
    else if (k in e && !['list', 'form'].includes(k) && typeof v !== 'string') e[k] = v;
    else if (k === 'value') e.value = v;
    else e.setAttribute(k, v === true ? '' : v);
  }
  metti(e, ...figli);
  return e;
}
function metti(e, ...figli) {
  // Il nome del prodotto non va spezzato sul trattino a fine riga.
  e.append(...figli.flat(4).filter((f) => f != null && f !== false && f !== '').map((f) => (typeof f === 'string' ? f.replaceAll('H-Buddy', 'H-\u2060Buddy') : f)));
  return e;
}
const svuota = (e, ...figli) => { e.replaceChildren(); return metti(e, ...figli); };

// Chi ascolta un argomento smette da solo quando il suo elemento esce dalla pagina.
const orecchie = {};
function segui(argomento, elemento, fai) {
  (orecchie[argomento] ||= []).push({ elemento, fai, visto: false });
  fai();
  return elemento;
}
function avverti(argomento) {
  for (const o of [...(orecchie[argomento] || [])]) {
    if (o.elemento.isConnected) o.visto = true;
    else if (o.visto) { orecchie[argomento].splice(orecchie[argomento].indexOf(o), 1); continue; }
    o.fai();
  }
}

function avviso(testo) {
  const p = h('p', testo);
  $('#avvisi').replaceChildren(p);
  setTimeout(() => p.remove(), 5000);
}
const titolo = (nome) => { document.title = !nome || nome === 'H-Buddy' ? 'H-Buddy' : `${nome} (H-Buddy)`; };
const nota = (tipo, ...figli) => h('div.nota' + (tipo ? '.' + tipo : ''), ...figli.map((f) => (typeof f === 'string' ? h('p', f) : f)));
const tasto = (testo, fai, extra = '', attr = {}) => h('button.tasto' + extra, { type: 'button', onclick: fai, ...attr }, testo);

// Finestra con una scelta: risponde con il nome del pulsante premuto, o null.
function finestra(titolo, corpo, scelte) {
  return new Promise((fatto) => {
    const d = h('dialog', { 'aria-labelledby': 'ft', onclose: () => { d.remove(); fatto(d.returnValue || null); } },
      h('div.pila', h('h2#ft', titolo), corpo,
        h('div.fila', scelte.map(([nome, testo, extra = '']) => tasto(testo, () => d.close(nome), extra)))));
    document.body.append(d);
    d.showModal();
  });
}
const conferma = async (titolo, testo, si, extra = '.pieno') =>
  (await finestra(titolo, h('p', testo), [['si', si, extra], ['no', 'Annulla']])) === 'si';

const attendi = (ms) => new Promise((r) => setTimeout(r, ms));
const numero = (n, cifre = 0) => n.toLocaleString('it-IT', { maximumFractionDigits: cifre });
function durata(s) {
  const pezzo = (n, uno, molti) => `${n} ${n === 1 ? uno : molti}`;
  if (s < 60) return 'meno di un minuto';
  const m = Math.floor(s / 60), o = Math.floor(m / 60), g = Math.floor(o / 24);
  if (g) return pezzo(g, 'giorno', 'giorni') + (o % 24 ? ' e ' + pezzo(o % 24, 'ora', 'ore') : '');
  if (o) return pezzo(o, 'ora', 'ore') + (m % 60 ? ' e ' + pezzo(m % 60, 'minuto', 'minuti') : '');
  return pezzo(m, 'minuto', 'minuti');
}
const segnale = (rssi) => (rssi >= -60 ? [4, 'ottimo'] : rssi >= -68 ? [3, 'buono'] : rssi >= -76 ? [2, 'debole'] : [1, 'molto debole']);

// Aspetto: automatico, chiaro o scuro.
const buio = matchMedia('(prefers-color-scheme:dark)');
const memoria = (k, v) => { try { return v === undefined ? localStorage.getItem(k) : localStorage.setItem(k, v); } catch { return null; } };
function aspetto(scelta) {
  if (scelta) memoria('aspetto', scelta);
  const s = memoria('aspetto') || 'auto';
  const scuro = s === 'scuro' || (s === 'auto' && buio.matches);
  document.documentElement.dataset.tema = scuro ? 'scuro' : 'chiaro';
  $('meta[name=theme-color]').content = scuro ? '#12161a' : '#dfe2e4';
  return s;
}
buio.addEventListener('change', () => aspetto());
aspetto();
