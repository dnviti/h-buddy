// Frame, navigation and start.
const currentRoute = () => { const p = location.hash.replace(/^#\/?/, ''); return Object.hasOwn(SECTIONS, p) && (!SECTIONS[p].visible || SECTIONS[p].visible()) ? p : 'home'; };
let shownRoute = null;

function solo(...body) {
  shownRoute = null;
  document.querySelector('.savebar')?.remove();
  document.body.classList.remove('has-save');
  const a = $('#app');
  a.className = 'solo';
  delete a.dataset.page;
  refill(a, waves(pebble()), h('main#content', { tabindex: '-1' }, body));
  scrollTo(0, 0);
}
function frame() {
  const a = $('#app');
  a.className = '';
  const banner = h('div.banner', { role: 'alert' });
  follow('status', banner, () => {
    const what = S.restarting ? '' : S.away ? 'away' : S.needsRestart ? 'restart' : '';
    a.classList.toggle('away', S.away);
    if (banner.dataset.kind === what) return;
    banner.dataset.kind = what;
    banner.hidden = !what;
    refill(banner, what === 'away' ? 'I can’t reach H-Buddy. Trying again.' : what && ['A restart is needed to finish.', button('Restart', restart)]);
  });
  const name = h('span');
  follow('status', name, () => { name.textContent = S.status.name; });
  refill(a, banner, h('header.topbar', h('h1', h('a', { href: '#/', 'aria-label': 'Home page' }, h('span.lamp', { 'aria-hidden': 'true' }), name))), device(), h('main#content', { tabindex: '-1' }));
  follow('status', name, () => name.closest('a')?.setAttribute('aria-label', S.status.name + ', home page'));
  document.querySelector('.savebar')?.remove();
  document.body.append(saveBar());
}

function restartingPage() {
  const r = S.restarting, t = h('p.muted', { role: 'status' });
  follow('restart', t, () => { t.textContent = r.slow ? 'It is taking longer than usual. Check that the power is connected; if its address has changed, open the new one.' : 'Half a minute is usually enough. As soon as it is back, the page resumes by itself.'; });
  return [h('header.title', h('h2', { tabindex: '-1' }, r.reason === 'update' ? 'Installing the update' : 'Restarting'), t)];
}

function show({ still = false } = {}) {
  if (!$('.device')) frame();
  const p = currentRoute(), m = $('main'), before = shownRoute;
  shownRoute = p;
  $('#app').dataset.page = S.restarting ? 'home' : p;
  $('#app').classList.toggle('restarting', !!S.restarting);
  notify('status');
  refill(m, S.restarting ? restartingPage() : p === 'home' ? [askBox(), sectionList(), footer()] : SECTIONS[p].build());
  notify('changes');
  if (still) return;
  if (before !== null) {
    scrollTo(0, 0);
    const target = p === 'home' && !S.restarting ? $(`a.row[href="#/${before}"]`, m) : $('h2', m);
    target?.focus({ preventScroll: p !== 'home' });
  }
}
addEventListener('hashchange', async () => {
  if (!S.inside || S.restarting || currentRoute() === shownRoute) return;
  if (document.querySelector('dialog[open]')) return;
  const next = location.hash;
  if (changes.size) {
    history.replaceState(null, '', '#/' + (shownRoute === 'home' ? '' : shownRoute));
    if (!(await leave())) return;
    history.replaceState(null, '', next);
  }
  show();
});

async function enter() {
  try {
    newStatus(await api('status', { retried: true }));
    await readConf();
  } catch (g) { return startFailure(g); }
  S.inside = true;
  show();
  pollStatus();
  openLive();
}
const startFailure = (g) => solo(h('div.title', h('h1', 'H-Buddy')), note('bad', g.message), h('p', button('Try again', () => location.reload(), '.filled')));

(async () => {
  try {
    const s = await api('status');
    newStatus(s);
    if (s.setup) setup(); else await enter();
  } catch (g) {
    if (g.http === 401) loginPage(g.data.name); else startFailure(g);
  }
})();
