// Talking to the board: requests, session, periodic status and live connection.
class Failure extends Error {
  constructor(message, data = {}) { super(message); Object.assign(this, data); }
}
const UNREACHABLE = 'I can’t reach H-Buddy. Check that you are on the same Wi-Fi network.';

async function api(path, { method = 'GET', body, timeout = 12000, retried = false } = {}) {
  let r;
  try {
    r = await fetch('/api/' + path, {
      method, credentials: 'same-origin', cache: 'no-store', signal: AbortSignal.timeout(timeout),
      headers: { ...(body && { 'Content-Type': 'application/json' }), ...(method !== 'GET' && { 'X-CSRF': S.csrf }) },
      body: body && JSON.stringify(body),
    });
  } catch { throw new Failure(UNREACHABLE, { network: true }); }
  const type = r.headers.get('Content-Type') || '';
  const data = type.includes('json') && !r.headers.get('Content-Disposition') ? await r.json().catch(() => ({})) : r;
  if (r.ok) return data;
  const failure = new Failure(data.message || 'H-Buddy did not accept the request. Try again.', { http: r.status, data });
  if (path === 'login' || retried) throw failure;
  if (r.status === 401 && S.inside && !S.restarting) {
    await signBackIn();
    return api(path, { method, body, timeout, retried: true });
  }
  if (r.status === 403) {
    S.csrf = (await api('status', { retried: true })).csrf;
    return api(path, { method, body, timeout, retried: true });
  }
  throw failure;
}

function newStatus(s) {
  S.status = s;
  if (s.csrf) S.csrf = s.csrf;
  document.documentElement.dataset.state = s.state;
  setTitle(s.name);
  notify('status');
}
async function readStatus() {
  try {
    const s = await api('status', { timeout: 6000 });
    missed = 0;
    if (S.away) { S.away = false; toast('Connected again.'); openLive(); }
    newStatus(s);
  } catch (e) {
    if (!e.network) return;
    if (++missed > 1 && !S.away) { S.away = true; S.metrics = null; notify('metrics'); notify('status'); }
  }
}
let missed = 0, pollTimer;
async function pollStatus() {
  clearTimeout(pollTimer);
  if (!S.inside || S.restarting) return;
  if (!document.hidden) await readStatus();
  clearTimeout(pollTimer);
  pollTimer = setTimeout(pollStatus, S.away ? 2500 : 5000);
}

// Live data: open only while the page is visible, so the board does not work for nobody.
let socket = null, backoff = 1000, reconnectTimer;
function openLive() {
  if (socket || document.hidden || !S.inside || S.restarting || S.away) return;
  const w = socket = new WebSocket(location.origin.replace(/^http/, 'ws') + '/api/live');
  w.onopen = () => { S.live = true; backoff = 1000; notify('metrics'); };
  w.onmessage = (e) => received(JSON.parse(e.data));
  w.onclose = () => {
    if (socket !== w) return;
    closeLive();
    clearTimeout(reconnectTimer);
    reconnectTimer = setTimeout(openLive, backoff);
    backoff = Math.min(backoff * 2, 20000);
  };
}
function closeLive() {
  const w = socket;
  socket = null;
  S.live = false;
  S.metrics = null;
  w?.close();
  notify('metrics');
}
function received(m) {
  if (m.type === 'metrics') {
    S.metrics = m;
    if (S.status && (m.state !== S.status.state || m.muted !== S.status.audio.muted)) {
      S.status.state = m.state;
      // Also when someone else pressed the button.
      S.status.audio.muted = m.muted;
      document.documentElement.dataset.state = m.state;
      if (m.state === 'idle' && S.dialogue?.phase === 'waiting' && S.dialogue.seen) S.dialogue.phase = 'empty';
      notify('status');
      notify('dialogue');
      // Ducking follows the state of the dialogue.
      if (music()) readStatus();
    }
    if (S.dialogue?.phase === 'waiting' && m.state === 'thinking') S.dialogue.seen = true;
    return notify('metrics');
  }
  if (m.type === 'question_text') S.dialogue = { question: m.text, phase: 'waiting', since: Date.now() };
  if (m.type === 'answer_text') S.dialogue = { ...S.dialogue, answer: m.text, phase: 'ready' };
  if (m.type === 'error') S.dialogue = { ...S.dialogue, error: m.message, phase: 'error' };
  notify('dialogue');
}
document.addEventListener('visibilitychange', () => {
  if (document.hidden) { clearTimeout(reconnectTimer); closeLive(); } else { pollStatus(); openLive(); }
});

// Restart: wait for the board to disappear and come back, without reloading the page by hand.
async function awaitReturn(reason, then) {
  const start = Date.now();
  S.restarting = { reason, since: start };
  changes.clear();
  S.needsRestart = false;
  closeLive();
  S.status.state = document.documentElement.dataset.state = 'boot';
  show();
  await wait(2500);
  for (let gone = false; ; await wait(2000)) {
    let s;
    try { s = await api('status', { timeout: 4000, retried: true }); } catch (e) {
      if (e.network) gone = true;
      else if (e.http === 401) s = { signedOut: true };
    }
    const elapsed = (Date.now() - start) / 1000;
    if (s && (gone || s.signedOut || s.uptime_s < elapsed + 5)) {
      if (s.setup) return location.reload();
      if (s.signedOut) await signBackIn('H-Buddy has restarted. For safety the password is needed again.');
      else newStatus(s);
      break;
    }
    if (elapsed > 60) { S.restarting.slow = true; notify('restart'); }
  }
  S.restarting = null;
  S.away = false;
  missed = 0;
  await Promise.all([readStatus(), readConf()]);
  pollStatus();
  openLive();
  toast('H-Buddy is back.');
  // "then" can say something more precise.
  then ? then() : show();
}

const readConf = async () => { S.conf = await api('config'); notify('conf'); };
async function command(body) {
  try { await api('command', { method: 'POST', body }); return true; } catch (e) { toast(e.message); return false; }
}
