// Update, health, log, restart and factory reset.
const FIRMWARE = {
  path: 'update', id: 'file', valid: (first) => first === 0xe9, no: 'is not an H-Buddy update.',
  before: 'It takes about a minute. Don’t disconnect the power. Settings are kept.', abortable: true, failed: 'The previous version keeps working.',
};
// There is only one copy of the models: no button to interrupt, and if the upload fails we must say what stops working.
const MODELS = {
  path: 'update/models', id: 'file-models', valid: (first) => first > 0 && first <= 32, no: 'does not contain voice models.',
  before: 'It may take a few minutes. Don’t disconnect the power or close the page: until the whole file has arrived, H-Buddy can’t hear voices.',
  failed: 'Until you upload a complete file, H-Buddy may not hear voices. This page still works.',
};

function uploader(what) {
  const e = h('div.stack');
  let xhr;
  const pick = (failure) => {
    const f = h('input.sr-only', { id: what.id, type: 'file', accept: '.bin', onchange: () => f.files[0] && prepare(f.files[0]) });
    const z = h('label.dropzone', { for: what.id, ondragover: (ev) => { ev.preventDefault(); z.classList.add('over'); }, ondragleave: () => z.classList.remove('over'),
      ondrop: (ev) => { ev.preventDefault(); z.classList.remove('over'); const x = ev.dataTransfer.files[0]; if (x) prepare(x); } },
    f, h('strong', 'Choose the file'), h('small', 'Or drag it here. It ends in .bin'));
    refill(e, failure && h('div', { role: 'alert' }, note('bad', failure)), z);
  };
  async function prepare(file) {
    const first = new Uint8Array(await file.slice(0, 1).arrayBuffer())[0];
    if (!/\.bin$/i.test(file.name) || !what.valid(first)) return pick(`“${file.name}” ${what.no}`);
    refill(e, h('p', h('strong', file.name), h('br'), h('span.muted', num(file.size / 1048576, 2) + ' MB')),
      note('', what.before), h('div.cluster', button('Install', () => send(file), '.filled'), button('Cancel', () => pick())));
    $('.btn', e).focus();
  }
  function send(file) {
    const p = h('progress', { max: '100', 'aria-label': 'Progress' }), t = h('p', { role: 'status' }, 'Sending the file…'), amount = h('strong', '0%');
    refill(e, h('div.ends', t, amount), p, what.abortable && button('Stop', () => xhr.abort()));
    p.value = 0;
    clearTimeout(pollTimer);
    xhr = new XMLHttpRequest();
    xhr.open('POST', '/api/' + what.path);
    xhr.setRequestHeader('X-CSRF', S.csrf);
    xhr.setRequestHeader('Content-Type', 'application/octet-stream');
    xhr.upload.onprogress = (ev) => {
      const v = Math.floor((ev.loaded / ev.total) * 100);
      p.value = v;
      amount.textContent = v + '%';
      if (v === 100) t.textContent = 'Checking the file…';
    };
    const end = (failure) => { removeEventListener('beforeunload', block); xhr = null; pollStatus(); if (failure) pick(failure); };
    xhr.onload = () => {
      const old = S.status.version;
      if (xhr.status < 300) {
        end();
        return awaitReturn('update', () => {
          show();
          if (S.status.update.rolled_back) return;
          toast(S.status.version === old ? 'Update finished.' : 'It now has version ' + S.status.version + '.');
        });
      }
      let m;
      try { m = JSON.parse(xhr.responseText).message; } catch { m = ''; }
      if (xhr.status === 401) return signBackIn().then(() => end('The session had expired. Choose the file again.'));
      end(m || 'The file was not accepted. ' + what.failed);
    };
    xhr.onerror = () => end('The upload broke off: try again. ' + what.failed);
    xhr.onabort = () => end('You stopped the update. ' + what.failed);
    addEventListener('beforeunload', block);
    xhr.send(file);
  }
  const block = (ev) => ev.preventDefault();
  pick();
  return e;
}

function updatePage() {
  const s = S.status;
  return page('Update', `It now has version ${s.version}.`,
    s.update.rolled_back && note('warn', 'The last update did not start properly. H-Buddy went back to the previous version by itself.'),
    s.update.on_trial && note('', 'This version is on trial. If something goes wrong in the first few minutes, it goes back to the previous one by itself.'), uploader(FIRMWARE),
    s.update.models && [h('hr.stitched'), h('h3', 'Voice models'), h('p.muted', 'They are used to hear voices and recognise the wake word. They are updated separately, only when a new file comes out.'), uploader(MODELS)]);
}

const REASONS = {
  power_on: 'It was switched on', requested: 'You restarted it', update: 'Update', watchdog: 'It had frozen', brownout: 'The power dropped too low',
  error: 'Program error', factory_reset: 'Factory reset', other: 'Unknown reason',
};
function health(s) {
  const g = [];
  if (s.state === 'error') g.push(s.error || 'H-Buddy reports a problem. The log below says which.');
  if (s.restart.reason === 'brownout') g.push('It last restarted because the power dropped. Try another power supply or another cable.');
  if (['watchdog', 'error'].includes(s.restart.reason)) g.push('It last restarted by itself because of an error. If it happens again, download the diagnostics file.');
  if (s.memory.free < 30720 || s.memory.block < 16384) g.push('Memory is almost full. A restart frees it.');
  if (overload()) g.push(overload());
  if (s.temperature_c > 85) g.push('It is very hot. Let it cool down and check that air can get through.');
  if (s.network.connected && s.network.rssi < -76) g.push('The Wi-Fi signal is very weak. Move it closer to the router.');
  return g;
}

function statusPage() {
  const e = h('div.stack');
  follow('status', e, () => {
    const s = S.status, g = health(s), kb = (n) => num(n / 1024) + ' kB';
    const cpu = (s.cpu || []).filter((x) => x != null);
    refill(e, g.length ? note('warn', ...g) : note('good', 'Everything is fine.'), h('dl.facts', [
      ['On for', duration(s.uptime_s)], ['Last start', REASONS[s.restart.reason] || REASONS.other], ['Starts in total', num(s.restart.count)],
      ['Time', s.time ? new Date(s.time * 1000).toLocaleString('en-GB', { dateStyle: 'medium', timeStyle: 'short' }) : 'Not set yet'],
      s.temperature_c != null && ['Chip temperature', num(s.temperature_c) + ' °C'],
      ['Free memory', kb(s.memory.free)], ['Free memory, minimum', kb(s.memory.minimum)], ['Largest memory block', kb(s.memory.block)],
      cpu.length && ['Processor load', cpu.map((x) => num(x) + '%').join(' and ')],
      ['Model', s.model], ['Version', s.version]].filter(Boolean).map(([a, b]) => h('div', h('dt', a), h('dd', b)))));
  });
  return page('Status and restart', '', e, h('hr.stitched'), h('h3', 'Log'), logView(), h('hr.stitched'), h('h3', 'Restart and reset'),
    h('p.muted', 'Restarting fixes almost everything and erases nothing. A factory reset returns it to how it was new.'),
    h('div.cluster', button('Restart', restart, '.filled'), button('Erase everything', factoryReset, '.bad')));
}

function logView() {
  const e = h('div.stack'), here = h('div.stack');
  let onlyProblems = false, lines = [];
  const draw = () => {
    const shown = lines.filter((r) => !onlyProblems || 'EW'.includes(r.level));
    const l = shown.length ? h('ol.log', { tabindex: '0', 'aria-label': 'Log lines' }, shown.map((r) => h('li.' + r.level.toLowerCase(),
      `${r.s == null ? '' : num(r.s, 1) + ' '}${{ E: 'ERROR ', W: 'Warning ' }[r.level] || ''}${r.module ? r.module + ': ' : ''}${r.text}`))) : h('p.muted', onlyProblems ? 'No problems recorded.' : 'The log is empty.');
    refill(here, l);
    l.scrollTop = l.scrollHeight;
  };
  const read = async () => { try { lines = (await api('log')).lines; draw(); } catch (g) { refill(here, note('bad', g.message)); } };
  const download = async (ev) => {
    const b = ev.currentTarget;
    b.disabled = true;
    try {
      const r = await api('diagnostics', { timeout: 30000 }), u = URL.createObjectURL(await r.blob());
      const name = /filename="?([^";]+)/.exec(r.headers.get('Content-Disposition') || '')?.[1] || 'diagnostics.txt';
      h('a', { href: u, download: name }).click();
      setTimeout(() => URL.revokeObjectURL(u), 10000);
      toast('File downloaded. It contains no passwords.');
    } catch (g) { toast(g.message); }
    b.disabled = false;
  };
  put(e, h('div.switch', h('label', { for: 'problems' }, 'Problems only'), h('input#problems', { type: 'checkbox', role: 'switch', onchange: (ev) => { onlyProblems = ev.target.checked; draw(); } })), here,
    h('div.cluster', button('Refresh log', read), button('Download diagnostics file', download)));
  read();
  return e;
}

async function restart() {
  if (!(await confirmed('Restart H-Buddy?', 'It will not respond for about half a minute. The page comes back by itself.', 'Restart'))) return;
  if (await command({ action: 'restart' })) awaitReturn('restart');
}
async function factoryReset() {
  const c = passwordField('password-reset', 'Page password');
  const d = h('dialog', { 'aria-labelledby': 'fr', onclose: () => d.remove() });
  const f = h('form.stack', { novalidate: true, onsubmit: async (e) => {
    e.preventDefault();
    const i = $('input', c);
    if (!i.value) return fieldError(f, 'password-reset', 'Enter the password to confirm.').focus();
    try {
      await api('command', { method: 'POST', body: { action: 'factory_reset', password: i.value } });
      d.close();
      clearTimeout(pollTimer);
      S.inside = false;
      closeLive();
      changes.clear();
      document.documentElement.dataset.state = 'setup';
      solo(h('div.title', h('h1', 'Back to factory settings')), h('div.stack', h('p', 'In about half a minute the ring turns blue. Then:'),
        h('ol.steps', ['Open the Wi-Fi settings on your phone and choose the network that starts with “H-Buddy”.', 'Setup opens by itself. If it doesn’t, type 192.168.4.1 in the browser.'].map((t) => h('li', h('span', t))))));
    } catch (g) { fieldError(f, 'password-reset', g.message)?.focus(); }
  } }, h('h2#fr', 'Erase everything?'), h('p', 'Wi-Fi, passwords, settings and the link to the assistant are all removed. This cannot be undone.'), c,
  h('div.cluster', h('button.btn.filled.bad', 'Erase everything'), button('Cancel', () => d.close())));
  d.append(f);
  document.body.append(d);
  d.showModal();
}
