// Wi-Fi and pairing with the assistant: parts also used by the first setup.
function networkList(selected, onSelect) {
  const e = h('div.stack', { role: 'group', 'aria-label': 'Nearby Wi-Fi networks' });
  let running = false;
  async function search() {
    if (running) return;
    running = true;
    refill(e, h('p.muted', { role: 'status' }, 'Searching for nearby networks…'));
    let r;
    try {
      for (let i = 0; i < 12; i++) {
        r = await api('networks');
        if (!r.in_progress) break;
        await wait(1500);
      }
    } catch (g) { r = { error: g.message }; }
    running = false;
    const seen = new Map();
    for (const x of r.networks || []) if (x.ssid && !(seen.get(x.ssid)?.rssi >= x.rssi)) seen.set(x.ssid, x);
    const list = [...seen.values()].sort((a, b) => b.rssi - a.rssi);
    refill(e, r.error ? note('bad', r.error) : !list.length && note('warn', 'I can’t see any network. H-Buddy only uses 2.4 GHz Wi-Fi: check that the router has it switched on.'),
      h('div.networks', list.map((x) => {
        const [n, label] = signal(x.rssi);
        return h('button', { type: 'button', 'data-ssid': x.ssid, 'aria-pressed': String(x.ssid === selected()), onclick: () => { onSelect(x); mark(); } },
          h('span.bars', { 'aria-hidden': 'true' }, [1, 2, 3, 4].map((i) => h(i <= n ? 'i.on' : 'i'))),
          h('strong', x.ssid, h('span.sr-only', `, ${label} signal, ${x.secured ? 'password needed' : 'no password'}`)), h('span'), h('small', { 'aria-hidden': 'true' }, x.secured ? 'Signal: ' + label : 'Open, no password'));
      })), h('button.linklike', { type: 'button', onclick: search }, 'Search again'));
  }
  const mark = () => e.querySelectorAll('[data-ssid]').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.ssid === selected())));
  e.mark = mark;
  search();
  return e;
}

function wifiPage() {
  const s = S.status.network, parts = fields([
    ['network.ssid', 'text', { label: 'Network name', length: 32 }],
    ['network.password', 'password', { label: 'Wi-Fi password' }]]);
  const slot = h('div.stack');
  const open = button('Choose another network', () => {
    open.remove();
    slot.append(networkList(() => value('network.ssid'), (x) => {
      $('#network-ssid').value = x.ssid;
      change('network.ssid', x.ssid);
      change('network.password', x.secured ? null : '');
      const p = $('#network-password');
      p.value = '';
      p.placeholder = x.secured ? '' : 'Not needed';
      if (x.secured) p.focus();
    }));
  });
  const fixed = () => value('network.static_ip');
  return page('Wi-Fi', '', s.connected
    ? h('dl.facts', [['Connected to', s.ssid], ['Signal', signal(s.rssi)[1]], ['Address', s.ip], ['Name on the network', s.hostname + '.local'], ['Board code', s.mac]].map(([a, b]) => h('div', h('dt', a), h('dd', b))))
    : note('warn', networkFault(s.error)), h('hr.stitched'), h('h3', 'Change network'), slot, open, parts,
  h('details', { open: !!fixed() }, h('summary', 'Address on the network'), h('div.stack', fields([
    ['network.hostname', 'text', { label: 'Name on the network', length: 32, hint: 'You open the page with this name: only lower-case letters, numbers and hyphens.' }],
    ['network.static_ip', 'switch', { label: 'Fixed address', hint: 'If you don’t know what this is, leave it off.' }],
    ['network.ip', 'text', { label: 'Address', keyboard: 'decimal', when: fixed }],
    ['network.netmask', 'text', { label: 'Netmask', keyboard: 'decimal', when: fixed }],
    ['network.gateway', 'text', { label: 'Router', keyboard: 'decimal', when: fixed }],
    ['network.dns', 'text', { label: 'DNS', keyboard: 'decimal', hint: 'If you leave it empty the router is used.', when: fixed }]]))));
}
const networkFault = (e) => ({ password: 'The Wi-Fi password is wrong.', not_found: 'The network is not visible. It may be far away, switched off or 5 GHz only.', address: 'Connected to the Wi-Fi, but the router gave it no address.' }[e] || 'It is not connected to the Wi-Fi.');

// Pairing code with a countdown; when Home Assistant accepts it, the page notices by itself.
function pairing(done, askAddress) {
  const e = h('div.stack');
  const intro = () => refill(e, button('Show the code', request, '.filled'));
  // At the first setup there is no address yet: it is typed here and saved, then the code comes.
  function withAddress() {
    const i = h('input#g-ha', { type: 'url', maxlength: '96', autocomplete: 'off', autocapitalize: 'off', spellcheck: 'false', placeholder: 'https://home.example.org', 'aria-describedby': 'g-ha-a g-ha-e' });
    const f = h('form.stack', { novalidate: true, onsubmit: async (ev) => {
      ev.preventDefault();
      const address = i.value.trim();
      if (!address) return fieldError(f, 'g-ha', 'Enter the Home Assistant address.').focus();
      try { await api('config', { method: 'PATCH', body: { assistant: { address } } }); } catch (g) { return fieldError(f, 'g-ha', g.data?.errors?.['assistant.address'] || g.message).focus(); }
      request();
    } }, field('g-ha', 'Home Assistant address', i, 'It must start with https://'), h('button.btn.filled', 'Show the code'));
    refill(e, f);
  }
  async function request() {
    let r;
    try { r = await api('assistant/pair', { method: 'POST' }); } catch (g) { refill(e, note('bad', g.message), button('Try again', request)); return; }
    const end = Date.now() + r.expires_s * 1000, left = h('p.muted');
    refill(e, h('div.code', h('p', 'Code to enter in Home Assistant'),
      h('output', { 'aria-label': r.code.split('').join(' ') }, r.code.slice(0, 3) + ' ' + r.code.slice(3)), left),
    h('ol.steps', ['In Home Assistant open Settings, then Devices & services.', 'Choose “H-Buddy”, then “Add speaker”.', 'Enter the code and choose who answers. With Assist, what you expose runs without confirmation.'].map((t) => h('li', h('span', t)))),
    h('p', { role: 'status' }, 'Waiting for Home Assistant…'));
    while (e.isConnected) {
      const m = Math.max(0, Math.ceil((end - Date.now()) / 1000));
      left.textContent = `Valid for ${Math.floor(m / 60)}:${String(m % 60).padStart(2, '0')}`;
      if (!m) return refill(e, note('warn', 'The code has expired.'), button('Show a new code', request, '.filled'));
      if (m % 2 === 0) await readStatus();
      if (S.status.assistant.paired) return done();
      await wait(1000);
    }
  }
  askAddress ? withAddress() : intro();
  return e;
}

function assistantPage() {
  const s = S.status.assistant;
  const unpair = async () => {
    if (!(await confirmed('Unlink the assistant?', 'H-Buddy will not answer until you link it again with a code.', 'Unlink', '.filled.bad'))) return;
    try { await api('assistant/pair', { method: 'DELETE' }); await readStatus(); show(); toast('Unlinked.'); } catch (g) { toast(g.message); }
  };
  const who = h('div.note', h('p', h('strong', 'H-Buddy'), h('br'), h('span.mac', S.status.network.mac.toLowerCase())),
    h('p', 'This name and number identify it in Home Assistant, among the devices and in the log of what it has done.'));
  const missing = fromConf('assistant.address') === '';
  const address = fields([['assistant.address', 'url', { label: 'Home Assistant address', length: 96, keyboard: 'url', example: 'https://home.example.org', hint: 'It must start with https://' }]]);
  return page('Home assistant', 'It understands the questions and prepares the answers. It lives in Home Assistant.',
    missing ? [note('warn', 'Not configured. Enter the Home Assistant address and press Save.'), address, s.paired && button('Unlink', unpair, '.bad')]
      : s.paired
        ? [s.connected ? note('good', 'Connected and ready.' + (s.latency_ms > 400 ? ' But the network is slow: answers may be late.' : '')) : note('warn', s.error || 'Not answering. Check that Home Assistant is on: I keep trying here.'), button('Unlink', unpair, '.bad')]
        : [s.error && note('warn', s.error), h('p', 'It is linked with a six-digit code that lasts five minutes.'), pairing(() => { show(); toast('Linked to the assistant.'); })],
    h('hr.stitched'), h('h3', 'How it appears'), who, h('h3', 'What it can do'),
    h('p', 'That is decided only in Home Assistant, not on this page. It takes effect at once, even while it is connected.'),
    h('ul.steps.plain', h('li', h('span', h('strong', 'Things in the home'), h('br'), 'Settings, Voice assistants, Expose. It can only see and control the ticked ones.')),
      h('li', h('span', h('strong', 'Assistant and permissions'), h('br'), 'Settings, Devices & services, H-Buddy, menu of the speaker, “Change speaker”. Permission switches appear only if the assistant has them.'))),
    h('p.muted', 'It does not recognise who is speaking: anyone in the room can use it. Some assistants ask for confirmation before important actions; Assist does not.'),
    !missing && [h('hr.stitched'), address]);
}
