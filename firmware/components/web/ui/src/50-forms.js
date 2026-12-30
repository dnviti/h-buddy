// Settings forms: they show only the fields the board really has and keep the changes until saved.
const changes = new Map();
const fromConf = (k) => { const [a, b] = k.split('.'); return S.conf?.[a]?.[b]; };
const value = (k) => (changes.has(k) ? changes.get(k) : fromConf(k));
function change(k, v) {
  const before = fromConf(k);
  const secret = before && typeof before === 'object';
  if (secret || before === undefined ? v == null : before === v) changes.delete(k); else changes.set(k, v);
  fieldError(document, k, '');
  notify('changes');
}

function fieldFrom(c) {
  const [k, type] = c;
  const { label, hint, when, ...o } = c[2];
  const now = value(k);
  if (now === undefined && !o.extra) return null;
  const id = k.replace('.', '-'), desc = `${id}-a ${id}-e`;
  let e;
  if (type === 'switch') {
    e = h('div.field', h('div.switch', h('label', { for: id }, h('strong', label)),
      h('input', { id, type: 'checkbox', role: 'switch', checked: !!now, 'aria-describedby': desc, onchange: (ev) => change(k, ev.target.checked) }),
      hint && h('small', { id: id + '-a' }, hint)), h('p.field-error', { id: id + '-e', hidden: true }));
  } else if (type === 'choice') {
    e = h('fieldset.field', h('legend', label), hint && h('small', hint), h('div.choices', Object.entries(o.options).map(([v, t]) =>
      h('label', h('input', { type: 'radio', name: id, value: v, checked: String(now) === v, onchange: () => change(k, v) }), t))), h('p.field-error', { hidden: true }));
  } else if (type === 'select') {
    const options = typeof o.options === 'function' ? o.options() : o.options;
    if (!options.some(([v]) => v === now)) options.push([now, typeof now === 'number' ? now + ' minutes' : now]);
    e = field(id, label, h('select', { id, 'aria-describedby': desc, onchange: (ev) => change(k, options[ev.target.selectedIndex][0]) },
      options.map(([v, t]) => h('option', { selected: v === now }, t))), hint);
  } else if (type === 'slider') {
    const q = h('output', { for: id });
    const i = h('input.thread', { id, type: 'range', min: o.min ?? 0, max: o.max ?? 100, step: o.step ?? 1, 'aria-describedby': desc,
      oninput: () => { mark(); change(k, +i.value); } });
    const mark = () => {
      q.textContent = o.format ? o.format(+i.value) : i.value + '%';
      i.style.setProperty('--v', ((i.value - i.min) / (i.max - i.min)) * 100 + '%');
      i.setAttribute('aria-valuetext', q.textContent);
    };
    i.value = now;
    mark();
    e = h('div.field', h('div.ends', h('label', { for: id }, h('strong', label)), q), i, hint && h('small', { id: id + '-a' }, hint), h('p.field-error', { id: id + '-e', hidden: true }));
  } else if (type === 'password') {
    e = passwordField(id, label, { autocomplete: o.autocomplete || 'off', placeholder: fromConf(k)?.set ? 'Already set' : '', value: changes.get(k) || '',
      oninput: (ev) => change(k, ev.target.value || null) }, hint);
  } else {
    e = field(id, label, h('input', { id, type: type === 'number' ? 'text' : type, inputmode: type === 'number' ? 'numeric' : o.keyboard,
      maxlength: o.length || 64, autocomplete: 'off', autocapitalize: o.capitalize ? 'sentences' : 'off', spellcheck: 'false', placeholder: o.example, value: String(now ?? ''), 'aria-describedby': desc,
      oninput: (ev) => { const v = ev.target.value.trim(); change(k, type === 'number' && /^\d+$/.test(v) ? +v : v); } }), hint);
  }
  e.dataset.field = k;
  if (when) follow('changes', e, () => { e.hidden = !when(); });
  return e;
}
const fields = (list) => list.map(fieldFrom);

// Checks that can be made without asking the board; it reports the rest itself, field by field.
const IP = /^(25[0-5]|2[0-4]\d|1?\d?\d)(\.(25[0-5]|2[0-4]\d|1?\d?\d)){3}$/;
function validate() {
  const e = {};
  const required = (k, text) => { if (value(k) !== undefined && !String(value(k) ?? '').trim()) e[k] = text; };
  required('general.name', 'Give it a name, for example Kitchen.');
  required('network.ssid', 'Choose or enter the network name.');
  if (changes.get('network.ssid') && !changes.has('network.password')) e['network.password'] = 'Enter the password of this network. If it is open, choose it from the list.';
  if (value('mqtt.enabled')) {
    required('mqtt.address', 'Enter the server address.');
    const p = value('mqtt.port');
    if (p !== undefined && !(Number.isInteger(p) && p > 0 && p < 65536)) e['mqtt.port'] = 'The port is a number from 1 to 65535. It is usually 1883.';
  }
  if (value('network.static_ip')) for (const c of ['ip', 'netmask', 'gateway', 'dns']) if (!IP.test(value('network.' + c) || '') && (c !== 'dns' || value('network.dns'))) e['network.' + c] = 'Four numbers separated by dots are needed, for example 192.168.1.60.';
  const n = changes.get('access.password');
  if (n != null) {
    if (n.length < 8) e['access.password'] = 'Use at least 8 characters.';
    if (!changes.get('access.current_password')) e['access.current_password'] = 'Enter the password you use now.';
  }
  return e;
}
function showErrors(errors) {
  let first;
  const orphans = [];
  for (const [k, t] of Object.entries(errors)) {
    const i = fieldError($('main'), k, t);
    if (!i) orphans.push(t);
    else if (!i.closest('[hidden]')) { i.closest('details')?.setAttribute('open', ''); first ||= i; }
  }
  first?.focus();
  toast(orphans[0] || 'Check the fields marked in red.');
}

let saving = false;
async function save() {
  if (saving) return false;
  $('#toasts').replaceChildren();
  const errors = validate();
  if (Object.keys(errors).length) { showErrors(errors); return false; }
  if (changes.has('mqtt.user') && !changes.get('mqtt.user')) changes.set('mqtt.password', '');
  const network = [...changes.keys()].some((k) => k.startsWith('network.'));
  if (network && !(await confirmed('Change the connection?', 'The page may lose H-Buddy for a few seconds. If you change network, connect this device to the new one too.', 'Change'))) return false;
  const body = {};
  for (const [k, v] of changes) { const [a, b] = k.split('.'); (body[a] ||= {})[b] = v; }
  saving = true;
  notify('changes');
  try {
    const r = await api('config', { method: 'PATCH', body });
    changes.clear();
    if (r.csrf) S.csrf = r.csrf;
    if (r.restart_required) S.needsRestart = true;
    toast(network ? 'Saved. H-Buddy is changing connection.' : 'Saved.');
    await readConf().catch(() => {});
    await readStatus();
    saving = false;
    show({ still: true });
    return true;
  } catch (e) {
    if (e.data?.errors) showErrors(e.data.errors); else toast(e.message);
    return false;
  } finally { saving = false; notify('changes'); }
}
function discard() { changes.clear(); notify('changes'); show({ still: true }); }

function saveBar() {
  const text = h('span', { role: 'status' });
  const yes = button('Save', save, '.filled');
  const e = h('div.savebar', { role: 'region', 'aria-label': 'Changes' }, text, h('div.cluster', button('Cancel', discard), yes));
  return follow('changes', e, () => {
    const n = changes.size;
    e.hidden = !n;
    document.body.classList.toggle('has-save', !!n);
    text.textContent = !n ? '' : saving ? 'Saving…' : n === 1 ? 'One change to save' : n + ' changes to save';
    yes.disabled = saving;
  });
}
// Before leaving a page with changes: save, discard or stay. True if we can go.
async function leave() {
  if (!changes.size) return true;
  const r = await ask('Save the changes?', h('p', 'You changed something on this page.'), [['save', 'Save', '.filled'], ['discard', 'Don’t save'], ['stay', 'Stay here']]);
  if (r === 'save') return save();
  if (r === 'discard') { changes.clear(); notify('changes'); return true; }
  return false;
}
addEventListener('beforeunload', (e) => { if (changes.size) e.preventDefault(); });
