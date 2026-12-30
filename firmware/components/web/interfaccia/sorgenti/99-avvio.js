// Telaio, navigazione e partenza.
const quale = () => { const p = location.hash.replace(/^#\/?/, ''); return Object.hasOwn(SEZIONI, p) && (!SEZIONI[p].vede || SEZIONI[p].vede()) ? p : 'casa'; };
let attuale = null;

function sola(...corpo) {
  attuale = null;
  document.querySelector('.salva')?.remove();
  document.body.classList.remove('ha-salva');
  const a = $('#app');
  a.className = 'sola';
  delete a.dataset.pagina;
  svuota(a, onde(sasso()), h('main#contenuto', { tabindex: '-1' }, corpo));
  scrollTo(0, 0);
}
function telaio() {
  const a = $('#app');
  a.className = '';
  const banda = h('div.banda', { role: 'alert' });
  segui('stato', banda, () => {
    const cosa = S.riparte ? '' : S.lontano ? 'lontano' : S.riavvioServe ? 'riavvio' : '';
    a.classList.toggle('lontano', S.lontano);
    if (banda.dataset.cosa === cosa) return;
    banda.dataset.cosa = cosa;
    banda.hidden = !cosa;
    svuota(banda, cosa === 'lontano' ? 'Non raggiungo H-Buddy. Riprovo da solo.' : cosa && ['Per finire serve un riavvio.', tasto('Riavvia', riavvia)]);
  });
  const nome = h('span');
  segui('stato', nome, () => { nome.textContent = S.stato.nome; });
  svuota(a, banda, h('header.testa', h('h1', h('a', { href: '#/', 'aria-label': 'Pagina iniziale' }, h('span.spia', { 'aria-hidden': 'true' }), nome))), pezzo(), h('main#contenuto', { tabindex: '-1' }));
  segui('stato', nome, () => nome.closest('a')?.setAttribute('aria-label', S.stato.nome + ', pagina iniziale'));
  document.querySelector('.salva')?.remove();
  document.body.append(barraSalva());
}

function paginaRiparte() {
  const r = S.riparte, t = h('p.tenue', { role: 'status' });
  segui('riparte', t, () => { t.textContent = r.lungo ? 'Ci mette più del solito. Controlla che la corrente sia attaccata; se ha cambiato indirizzo, apri quello nuovo.' : 'Di solito basta mezzo minuto. Appena torna, la pagina riparte da sola.'; });
  return [h('header.titolo', h('h2', { tabindex: '-1' }, r.perche === 'aggiornamento' ? 'Installo l’aggiornamento' : 'Si sta riavviando'), t)];
}

function mostra({ fermo = false } = {}) {
  if (!$('.pezzo')) telaio();
  const p = quale(), m = $('main'), prima = attuale;
  attuale = p;
  $('#app').dataset.pagina = S.riparte ? 'casa' : p;
  $('#app').classList.toggle('riparte', !!S.riparte);
  avverti('stato');
  svuota(m, S.riparte ? paginaRiparte() : p === 'casa' ? [chiedi(), elenco(), piede()] : SEZIONI[p].fai());
  avverti('modifiche');
  if (fermo) return;
  if (prima !== null) {
    scrollTo(0, 0);
    const dove = p === 'casa' && !S.riparte ? $(`a.riga[href="#/${prima}"]`, m) : $('h2', m);
    dove?.focus({ preventScroll: p !== 'casa' });
  }
}
addEventListener('hashchange', async () => {
  if (!S.dentro || S.riparte || quale() === attuale) return;
  if (document.querySelector('dialog[open]')) return;
  const nuova = location.hash;
  if (modifiche.size) {
    history.replaceState(null, '', '#/' + (attuale === 'casa' ? '' : attuale));
    if (!(await lascia())) return;
    history.replaceState(null, '', nuova);
  }
  mostra();
});

async function entra() {
  try {
    nuovoStato(await api('stato', { secondo: true }));
    await leggiConf();
  } catch (g) { return guastoAvvio(g); }
  S.dentro = true;
  mostra();
  giraStato();
  apriVivo();
}
const guastoAvvio = (g) => sola(h('div.titolo', h('h1', 'H-Buddy')), nota('male', g.message), h('p', tasto('Riprova', () => location.reload(), '.pieno')));

(async () => {
  try {
    const s = await api('stato');
    nuovoStato(s);
    if (s.configurazione) guida(); else await entra();
  } catch (g) {
    if (g.http === 401) paginaAccesso(g.dati.nome); else guastoAvvio(g);
  }
})();
