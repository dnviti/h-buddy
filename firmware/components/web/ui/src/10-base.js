// Page building, shared state, toasts and confirmation dialogs.
const S = {
  inside: false, status: null, conf: null, metrics: null, csrf: '', away: false, live: false, restarting: null,
  dialogue: null, needsRestart: false,
};
const $ = (sel, from = document) => from.querySelector(sel);

// h('div.class#id', {attributes}, children…): text always stays text, never HTML.
function h(spec, attr, ...children) {
  const [, name, rest] = spec.match(/^([a-z0-9]+)(.*)$/);
  const e = document.createElement(name);
  for (const p of rest.match(/[.#][^.#]+/g) || []) p[0] === '.' ? e.classList.add(p.slice(1)) : (e.id = p.slice(1));
  if (attr && (typeof attr !== 'object' || attr.nodeType || Array.isArray(attr))) { children.unshift(attr); attr = null; }
  for (const [k, v] of Object.entries(attr || {})) {
    if (v == null || v === false) continue;
    if (k.startsWith('on')) e.addEventListener(k.slice(2), v);
    else if (k in e && !['list', 'form'].includes(k) && typeof v !== 'string') e[k] = v;
    else if (k === 'value') e.value = v;
    else e.setAttribute(k, v === true ? '' : v);
  }
  put(e, ...children);
  return e;
}
function put(e, ...children) {
  // The product name must not break at the hyphen at the end of a line.
  e.append(...children.flat(4).filter((f) => f != null && f !== false && f !== '').map((f) => (typeof f === 'string' ? f.replaceAll('H-Buddy', 'H-\u2060Buddy') : f)));
  return e;
}
const refill = (e, ...children) => { e.replaceChildren(); return put(e, ...children); };

// A listener on a topic stops by itself once its element leaves the page.
const listeners = {};
function follow(topic, element, run) {
  (listeners[topic] ||= []).push({ element, run, seen: false });
  run();
  return element;
}
function notify(topic) {
  for (const o of [...(listeners[topic] || [])]) {
    if (o.element.isConnected) o.seen = true;
    else if (o.seen) { listeners[topic].splice(listeners[topic].indexOf(o), 1); continue; }
    o.run();
  }
}

function toast(text) {
  const p = h('p', text);
  $('#toasts').replaceChildren(p);
  setTimeout(() => p.remove(), 5000);
}
const setTitle = (name) => { document.title = !name || name === 'H-Buddy' ? 'H-Buddy' : `${name} (H-Buddy)`; };
const note = (kind, ...children) => h('div.note' + (kind ? '.' + kind : ''), ...children.map((f) => (typeof f === 'string' ? h('p', f) : f)));
const button = (text, run, extra = '', attr = {}) => h('button.btn' + extra, { type: 'button', onclick: run, ...attr }, text);

// Dialog with a choice: resolves with the name of the button pressed, or null.
function ask(title, body, choices) {
  return new Promise((done) => {
    const d = h('dialog', { 'aria-labelledby': 'dt', onclose: () => { d.remove(); done(d.returnValue || null); } },
      h('div.stack', h('h2#dt', title), body,
        h('div.cluster', choices.map(([name, text, extra = '']) => button(text, () => d.close(name), extra)))));
    document.body.append(d);
    d.showModal();
  });
}
const confirmed = async (title, text, yes, extra = '.filled') =>
  (await ask(title, h('p', text), [['yes', yes, extra], ['no', 'Cancel']])) === 'yes';

const wait = (ms) => new Promise((r) => setTimeout(r, ms));
const num = (n, digits = 0) => n.toLocaleString('en-GB', { maximumFractionDigits: digits });
function duration(s) {
  const part = (n, one) => `${n} ${n === 1 ? one : one + 's'}`;
  if (s < 60) return 'less than a minute';
  const m = Math.floor(s / 60), o = Math.floor(m / 60), d = Math.floor(o / 24);
  if (d) return part(d, 'day') + (o % 24 ? ' and ' + part(o % 24, 'hour') : '');
  if (o) return part(o, 'hour') + (m % 60 ? ' and ' + part(m % 60, 'minute') : '');
  return part(m, 'minute');
}
const signal = (rssi) => (rssi >= -60 ? [4, 'excellent'] : rssi >= -68 ? [3, 'good'] : rssi >= -76 ? [2, 'weak'] : [1, 'very weak']);

// Appearance: automatic, light or dark.
const prefersDark = matchMedia('(prefers-color-scheme:dark)');
const storage = (k, v) => { try { return v === undefined ? localStorage.getItem(k) : localStorage.setItem(k, v); } catch { return null; } };
function theme(choice) {
  if (choice) storage('theme', choice);
  const s = storage('theme') || 'auto';
  const dark = s === 'dark' || (s === 'auto' && prefersDark.matches);
  document.documentElement.dataset.theme = dark ? 'dark' : 'light';
  $('meta[name=theme-color]').content = dark ? '#12161a' : '#dfe2e4';
  return s;
}
prefersDark.addEventListener('change', () => theme());
theme();
