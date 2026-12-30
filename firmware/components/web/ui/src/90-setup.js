// First setup: three steps, the connection, then pairing. The data is sent only once, at the end of the steps.
const W = { step: 1, ssid: '', wifi: null, secured: true, name: '', password: '' };

function setup(error) {
  const steps = [null, networkStep, nameStep, passwordStep];
  const f = h('form.stack', { novalidate: true });
  const go = (n) => { W.step = n; setup(); };
  const [title, body, next] = steps[W.step](f);
  f.onsubmit = (e) => { e.preventDefault(); if (next()) W.step < 3 ? go(W.step + 1) : connect(); };
  put(f, body, h('div.cluster', h('button.btn.filled', W.step < 3 ? 'Next' : 'Connect'), W.step > 1 && button('Back', () => go(W.step - 1))));
  solo(h('div.title', h('p.muted', `H-Buddy setup, step ${W.step} of 3`), h('h1', { tabindex: '-1' }, title)), f);
  if (error) fieldError(f, error[0], error[1])?.focus(); else if (W.step > 1) $('input', f).focus();
}

function networkStep(f) {
  const name = field('g-ssid', 'Network name', h('input#g-ssid', { type: 'text', value: W.ssid, maxlength: '32', autocomplete: 'off', autocapitalize: 'off', spellcheck: 'false', oninput: (e) => { W.ssid = e.target.value; W.secured = true; list.mark(); } }));
  const wifi = passwordField('g-wifi', 'Wi-Fi password', { autocomplete: 'off', maxlength: '64', value: W.wifi || '', oninput: (e) => { W.wifi = e.target.value; } });
  const list = networkList(() => W.ssid, (x) => {
    W.ssid = x.ssid;
    W.secured = x.secured;
    $('input', name).value = x.ssid;
    wifi.hidden = !x.secured;
    fieldError(f, 'g-ssid', '');
    if (x.secured) $('input', wifi).focus();
  });
  wifi.hidden = !W.secured;
  return ['Choose your Wi-Fi', [list, name, wifi], () => {
    if (!W.ssid.trim()) return fieldError(f, 'g-ssid', 'Choose a network above, or enter its name.').focus();
    if (!W.secured) W.wifi = '';
    else if (W.wifi && W.wifi.length < 8) return fieldError(f, 'g-wifi', 'A Wi-Fi password has at least 8 characters.').focus();
    return true;
  }];
}
function nameStep(f) {
  const c = field('g-name', 'Name', h('input#g-name', { type: 'text', value: W.name, maxlength: '32', autocomplete: 'off', placeholder: 'Kitchen', 'aria-describedby': 'g-name-a g-name-e', oninput: (e) => { W.name = e.target.value; } }), 'Usually the room it is in. If you leave it empty it is called H-Buddy.');
  return ['What is its name?', c, () => true];
}
function passwordStep(f) {
  const c = passwordField('g-password', 'Page password', { autocomplete: 'new-password', value: W.password, oninput: (e) => { W.password = e.target.value; } }, 'At least 8 characters. Different from the Wi-Fi one.');
  return ['Protect this page', [h('p', 'The password is for anyone who wants to change H-Buddy’s settings.'), c], () => {
    if (W.password.length < 8) return fieldError(f, 'g-password', 'Use at least 8 characters.').focus();
    if (W.password === W.wifi) return fieldError(f, 'g-password', 'It is the same as the Wi-Fi one: choose another.').focus();
    return true;
  }];
}

async function connect() {
  const box = h('div.stack', { role: 'status' }, h('p', 'It may take half a minute. If your phone changes network by itself, go back to H-Buddy’s network.'));
  solo(h('div.title', h('h1', `Connecting to “${W.ssid}”`)), box);
  document.documentElement.dataset.state = 'boot';
  const backTo = (step, fieldId, text) => { W.step = step; document.documentElement.dataset.state = 'setup'; setup([fieldId, text]); };
  try {
    const r = await api('config', { method: 'PATCH', timeout: 20000, body: { general: { name: W.name.trim() || 'H-Buddy' }, network: { ssid: W.ssid.trim(), password: W.wifi || '' }, access: { password: W.password } } });
    if (r.csrf) S.csrf = r.csrf;
  } catch (g) {
    const err = g.data?.errors || {};
    if (err['network.ssid']) return backTo(1, 'g-ssid', err['network.ssid']);
    if (err['network.password']) return backTo(1, 'g-wifi', err['network.password']);
    if (err['general.name']) return backTo(2, 'g-name', err['general.name']);
    return backTo(3, 'g-password', err['access.password'] || g.message);
  }
  for (const start = Date.now(); box.isConnected; await wait(1500)) {
    let s = null;
    // The board's network may disappear for a moment: try again.
    try { s = await api('status', { timeout: 4000, retried: true }); } catch { }
    if (s?.network.connected) { newStatus(s); return connected(s); }
    if (s?.network.error) return backTo(1, s.network.error === 'password' ? 'g-wifi' : 'g-ssid', networkFault(s.network.error));
    if (Date.now() - start > 45000) {
      return refill(box, note('warn', 'I am no longer hearing from H-Buddy.'), h('ol.steps', [
        `If the ring is not orange, it worked: connect your phone to “${W.ssid}” and open ${localAddress()}.`,
        'Otherwise connect your phone to the network that starts with “H-Buddy” and try again.'].map((t) => h('li', h('span', t)))),
      button('Try again', () => location.reload(), '.filled'));
    }
  }
}
const localAddress = () => `http://${S.status?.network.hostname || 'h-buddy'}.local`;

function connected(s) {
  const e = h('div.stack', h('p', 'From now on you open this page from your home network, at one of these addresses. Keep them.'),
    h('ul.stack', [localAddress(), 'http://' + s.network.ip].map((u) => h('li', h('a', { href: u }, h('strong', u))))),
    h('p.muted', `First reconnect your phone to “${s.network.ssid}”.`), h('hr.stitched'), h('h2', 'Last step: the assistant'),
    h('p', 'If you have Home Assistant to hand you can link it now. If not, do it later from the home page.'),
    pairing(() => { toast('Linked to the assistant.'); enter(); }, true), button('I’ll do it later', enter));
  solo(h('div.title', h('h1', `${s.name} is online`)), e);
}
