// Dialogo con la scheda: richieste, sessione, stato periodico e collegamento dal vivo.
class Guaio extends Error {
  constructor(messaggio, dati = {}) { super(messaggio); Object.assign(this, dati); }
}
const LONTANO = 'Non riesco a raggiungere H-Buddy. Controlla di essere sulla stessa rete Wi-Fi.';

async function api(percorso, { metodo = 'GET', corpo, attesa = 12000, secondo = false } = {}) {
  let r;
  try {
    r = await fetch('/api/' + percorso, {
      method: metodo, credentials: 'same-origin', cache: 'no-store', signal: AbortSignal.timeout(attesa),
      headers: { ...(corpo && { 'Content-Type': 'application/json' }), ...(metodo !== 'GET' && { 'X-CSRF': S.csrf }) },
      body: corpo && JSON.stringify(corpo),
    });
  } catch { throw new Guaio(LONTANO, { rete: true }); }
  const tipo = r.headers.get('Content-Type') || '';
  const dati = tipo.includes('json') && !r.headers.get('Content-Disposition') ? await r.json().catch(() => ({})) : r;
  if (r.ok) return dati;
  const guaio = new Guaio(dati.messaggio || 'H-Buddy non ha accettato la richiesta. Riprova.', { http: r.status, dati });
  if (percorso === 'accesso' || secondo) throw guaio;
  if (r.status === 401 && S.dentro && !S.riparte) {
    await rientra();
    return api(percorso, { metodo, corpo, attesa, secondo: true });
  }
  if (r.status === 403) {
    S.csrf = (await api('stato', { secondo: true })).csrf;
    return api(percorso, { metodo, corpo, attesa, secondo: true });
  }
  throw guaio;
}

function nuovoStato(s) {
  S.stato = s;
  if (s.csrf) S.csrf = s.csrf;
  document.documentElement.dataset.stato = s.stato;
  titolo(s.nome);
  avverti('stato');
}
async function leggiStato() {
  try {
    const s = await api('stato', { attesa: 6000 });
    mancati = 0;
    if (S.lontano) { S.lontano = false; avviso('Di nuovo collegato.'); apriVivo(); }
    nuovoStato(s);
  } catch (e) {
    if (!e.rete) return;
    if (++mancati > 1 && !S.lontano) { S.lontano = true; S.misure = null; avverti('misure'); avverti('stato'); }
  }
}
let mancati = 0, turno;
async function giraStato() {
  clearTimeout(turno);
  if (!S.dentro || S.riparte) return;
  if (!document.hidden) await leggiStato();
  clearTimeout(turno);
  turno = setTimeout(giraStato, S.lontano ? 2500 : 5000);
}

// Dal vivo: aperto solo mentre la pagina è in vista, così la scheda non lavora per nessuno.
let filo = null, riprova = 1000, attesaFilo;
function apriVivo() {
  if (filo || document.hidden || !S.dentro || S.riparte || S.lontano) return;
  const w = filo = new WebSocket(location.origin.replace(/^http/, 'ws') + '/api/vivo');
  w.onopen = () => { S.vivo = true; riprova = 1000; avverti('misure'); };
  w.onmessage = (e) => arrivato(JSON.parse(e.data));
  w.onclose = () => {
    if (filo !== w) return;
    chiudiVivo();
    clearTimeout(attesaFilo);
    attesaFilo = setTimeout(apriVivo, riprova);
    riprova = Math.min(riprova * 2, 20000);
  };
}
function chiudiVivo() {
  const w = filo;
  filo = null;
  S.vivo = false;
  S.misure = null;
  w?.close();
  avverti('misure');
}
function arrivato(m) {
  if (m.tipo === 'misure') {
    S.misure = m;
    if (S.stato && (m.stato !== S.stato.stato || m.muto !== S.stato.audio.muto)) {
      S.stato.stato = m.stato;
      S.stato.audio.muto = m.muto; // anche se il tasto l'ha premuto qualcun altro
      document.documentElement.dataset.stato = m.stato;
      if (m.stato === 'riposo' && S.dialogo?.fase === 'attesa' && S.dialogo.visto) S.dialogo.fase = 'vuota';
      avverti('stato');
      avverti('dialogo');
      if (musica()) leggiStato(); // l'abbassamento segue lo stato del dialogo
    }
    if (S.dialogo?.fase === 'attesa' && m.stato === 'pensa') S.dialogo.visto = true;
    return avverti('misure');
  }
  if (m.tipo === 'testo_domanda') S.dialogo = { domanda: m.testo, fase: 'attesa', da: Date.now() };
  if (m.tipo === 'testo_risposta') S.dialogo = { ...S.dialogo, risposta: m.testo, fase: 'pronta' };
  if (m.tipo === 'errore') S.dialogo = { ...S.dialogo, errore: m.messaggio, fase: 'errore' };
  avverti('dialogo');
}
document.addEventListener('visibilitychange', () => {
  if (document.hidden) { clearTimeout(attesaFilo); chiudiVivo(); } else { giraStato(); apriVivo(); }
});

// Riavvio: aspetta che la scheda sparisca e torni, senza ricaricare la pagina a mano.
async function aspettaRitorno(perche, dopo) {
  const inizio = Date.now();
  S.riparte = { perche, da: inizio };
  modifiche.clear();
  S.riavvioServe = false;
  chiudiVivo();
  S.stato.stato = document.documentElement.dataset.stato = 'avvio';
  mostra();
  await attendi(2500);
  for (let sparita = false; ; await attendi(2000)) {
    let s;
    try { s = await api('stato', { attesa: 4000, secondo: true }); } catch (e) {
      if (e.rete) sparita = true;
      else if (e.http === 401) s = { fuori: true };
    }
    const passati = (Date.now() - inizio) / 1000;
    if (s && (sparita || s.fuori || s.acceso_da_s < passati + 5)) {
      if (s.configurazione) return location.reload();
      if (s.fuori) await rientra('H-Buddy è ripartito. Per sicurezza serve di nuovo la password.');
      else nuovoStato(s);
      break;
    }
    if (passati > 60) { S.riparte.lungo = true; avverti('riparte'); }
  }
  S.riparte = null;
  S.lontano = false;
  mancati = 0;
  await Promise.all([leggiStato(), leggiConf()]);
  giraStato();
  apriVivo();
  avviso('H-Buddy è tornato.');
  dopo ? dopo() : mostra(); // «dopo» può dire qualcosa di più preciso
}

const leggiConf = async () => { S.conf = await api('config'); avverti('conf'); };
async function comando(corpo) {
  try { await api('comando', { metodo: 'POST', corpo }); return true; } catch (e) { avviso(e.message); return false; }
}
