// Music: the panel exists only while something is playing. Bluetooth: only if the board says it has it.
const music = () => { const m = S.status?.music; return m && ['loading', 'playing', 'paused'].includes(m.state) ? m : null; };

// It always holds the volume; when there is music it puts title and controls above it.
function musicPanel(volume) {
  const head = h('div.track'), e = h('section.player', head, volume);
  let last = null;
  return follow('status', e, () => {
    const m = S.away ? null : music();
    const now = m && JSON.stringify([m.state, m.title, m.artist, m.output, m.ducked]);
    if (last === now) return;
    last = now;
    e.classList.toggle('playing', !!m);
    m ? e.setAttribute('aria-label', 'Music') : e.removeAttribute('aria-label');
    head.hidden = !m;
    if (!m) return refill(head);
    const focused = head.contains(document.activeElement) && document.activeElement.dataset.action;
    const run = async (ev) => {
      ev.currentTarget.disabled = true;
      await command({ action: ev.currentTarget.dataset.action });
      last = '';
      await readStatus();
    };
    const bluetooth = m.output === 'bluetooth' && `On ${S.status.bluetooth?.name || 'Bluetooth'}`;
    refill(head, h('h3', m.title || 'Music'), m.artist && h('p', m.artist),
      h('p.muted', { role: 'status' }, m.ducked ? h('span.ducked', 'Turned down while you talk') : [{ loading: 'About to start', playing: '', paused: 'Paused' }[m.state], bluetooth].filter(Boolean).join('. ')),
      h('div.cluster', m.state === 'paused' ? button('Resume', run, '.filled', { 'data-action': 'music_resume' }) : button('Pause', run, '.filled', { 'data-action': 'music_pause', disabled: m.state === 'loading' }),
        button('Stop music', run, '', { 'data-action': 'music_stop' })));
    if (focused) ($(`[data-action=${focused}]`, head) || $('.filled', head)).focus();
  });
}

function bluetoothPage() {
  const e = h('div.stack');
  const b = () => S.status.bluetooth;
  const unpair = async () => {
    if (!(await confirmed(`Forget “${b().name}”?`, 'Music goes back to H-Buddy’s own speakers. To use that external speaker again you will have to pair it again.', 'Forget', '.filled.bad'))) return;
    try { await api('bluetooth', { method: 'DELETE' }); await Promise.all([readStatus(), readConf()]); show(); toast('Forgotten.'); } catch (g) { toast(g.message); }
  };
  async function pairWith(x) {
    refill(e, h('p', { role: 'status' }, `Connecting to “${x.name}”…`));
    try {
      await api('bluetooth', { method: 'POST', body: { id: x.id } });
      for (let i = 0; i < 15 && e.isConnected; i++) {
        await wait(1500);
        await readStatus();
        if (b().connected) { await readConf(); show(); return toast(`Connected to “${b().name}”.`); }
        if (b().error) break;
      }
      if (e.isConnected) ready(b().error || 'I couldn’t connect. Check that it is on, nearby and in pairing mode.');
    } catch (g) { ready(g.message); }
  }
  async function search() {
    refill(e, h('p', { role: 'status' }, 'Searching nearby…'));
    let r;
    try {
      for (let i = 0; i < 15 && e.isConnected; i++) {
        r = await api('bluetooth');
        if (!r.in_progress) break;
        await wait(1500);
      }
    } catch (g) { return ready(g.message); }
    if (!r.devices?.length) return ready('I found nothing. Check that it is on, nearby and in pairing mode.');
    refill(e, h('p', 'Choose the right one.'), h('div.networks', r.devices.map((x) => {
      const [n, label] = signal(x.rssi);
      return h('button', { type: 'button', onclick: () => pairWith(x) }, h('span.bars', { 'aria-hidden': 'true' }, [1, 2, 3, 4].map((i) => h(i <= n ? 'i.on' : 'i'))),
        h('strong', x.name || 'No name'), h('span'), h('small', 'Signal: ' + label));
    })), button('Search again', search));
  }
  const ready = (failure) => refill(e, failure && note('warn', failure), h('p', 'Switch on the external speaker and put it in pairing mode. Usually you hold its Bluetooth button down.'), button('Search', search, '.filled'));
  ready();
  const s = b();
  return page('Bluetooth', 'Send music to an external speaker. The assistant’s answers stay on H-Buddy.', s.name
    ? [s.connected ? note('good', `Connected to “${s.name}”.`) : note('warn', `“${s.name}” is not connected. Switch it on and bring it closer: I keep trying.`),
      s.connected && s.latency_ms > 0 && h('p.muted', `The sound arrives ${num(s.latency_ms / 1000, 1)} seconds late.`), fields([OUTPUT]), button('Forget', unpair, '.bad')]
    : e);
}
const OUTPUT = ['audio.music_output', 'choice', { label: 'Where music plays', options: { speakers: 'On H-Buddy', bluetooth: 'On the Bluetooth speaker' } }];
const hasBluetooth = () => !!S.status?.bluetooth?.available;
