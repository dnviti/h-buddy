// The pebble, with the real light, and the everyday controls.
const PHRASES = {
  boot: 'Starting up', setup: 'Needs setup', offline: 'No Wi-Fi', idle: 'Ready', listening: 'Listening',
  thinking: 'Thinking', speaking: 'Speaking', muted: 'Microphones off', error: 'Something is wrong', updating: 'Updating',
};
const busy = () => ['listening', 'thinking', 'speaking'].includes(S.status?.state);

function pebble() {
  const e = h('div.pebble', $('#pebble').content.cloneNode(true));
  const svg = $('svg', e);
  follow('conf', e, () => { document.documentElement.dataset.light = S.conf?.light?.enabled === false ? 'off' : 'on'; });
  return follow('status', e, () => svg.setAttribute('aria-label', 'H-Buddy. Light: ' + (PHRASES[document.documentElement.dataset.state] || 'off')));
}

function explain() {
  const s = S.status;
  if (S.away) return ['I can’t reach it. I try again every few seconds.'];
  if (s.state === 'error') return [s.error || 'See Status and restart to find out what happened.', 'status', 'Open Status and restart'];
  if (s.state === 'offline') return ['It is looking for the Wi-Fi by itself. If you changed network or password, enter them here.', 'wifi', 'Open Wi-Fi'];
  if (busy()) return [{ listening: 'Go ahead: H-Buddy is listening to you, not this device.', thinking: 'The answer is on its way.', speaking: 'You can stop it whenever you like.' }[s.state]];
  if (S.conf?.assistant?.address === '') return ['The assistant is not configured: the Home Assistant address is missing.', 'assistant', 'Enter it'];
  if (!s.assistant.paired) return ['It is not linked to the home assistant yet.', 'assistant', 'Link it'];
  if (!s.assistant.connected) return ['The assistant is not answering. H-Buddy keeps trying.', 'assistant', 'See why'];
  if (s.audio.muted) return ['It is not listening, not even for the wake word. Turn the microphones on to talk; meanwhile you can type.'];
  if (!s.audio.microphones.some(Boolean)) return [s.audio.microphones.length ? 'The microphones are not connected, but you can type.' : 'It can’t listen yet: you can type.'];
  if (s.state !== 'idle') return ['One more moment.'];
  const p = S.conf?.wake_word, m = p?.models?.find((x) => x.id === p.model);
  return [p?.enabled && m ? `Say “${m.name}” and ask your question.` : 'Press Talk, here or on H-Buddy, and ask your question.'];
}

function device() {
  const headline = h('div.headline', { role: 'status' });
  let last = '';
  follow('conf', headline, () => { last = ''; });
  follow('status', headline, () => {
    const [text, where, label] = explain(), title = S.away ? 'Unreachable' : PHRASES[S.status.audio.muted && S.status.state === 'idle' ? 'muted' : S.status.state];
    if (last === (last = title + text)) return;
    refill(headline, h('h2', title), h('p', text), where && h('a', { href: '#/' + where }, label));
  });

  let sending;
  const amount = h('output', { for: 'vol' });
  const vol = h('input.thread#vol', { type: 'range', min: '0', max: '100', step: '1',
    oninput: () => { mark(+vol.value); clearTimeout(sending); sending = setTimeout(send, 180); } });
  const mark = (v) => { amount.textContent = v ? v + '%' : 'zero'; vol.style.setProperty('--v', v + '%'); vol.setAttribute('aria-valuetext', v + ' per cent'); };
  async function send() {
    const v = +vol.value;
    if (await command({ action: 'volume', value: v })) S.status.audio.volume = v;
    sending = null;
    if (S.conf?.audio) S.conf.audio.volume = S.status.audio.volume;
  }
  const volume = h('div.volume', h('label', { for: 'vol' }, 'Volume'), amount, vol);
  follow('status', volume, () => {
    vol.disabled = S.away;
    if (!sending && document.activeElement !== vol || !amount.textContent) { vol.value = S.status.audio.volume; mark(S.status.audio.volume); }
  });
  return h('aside.device', { 'aria-label': 'H-Buddy' }, waves(pebble()), headline, talk(), musicPanel(volume), microphones());
}

// The speaker's button, here. To interrupt it sends "stop", which has the same effect but does not reopen
// the microphones if the answer ended a moment before the touch.
const RESULTS = {
  muted: 'The microphones are off. Turn them on to talk.',
  no_microphones: 'H-Buddy’s microphones are not connected. Type your question below.',
  offline: 'The assistant is not answering. H-Buddy keeps trying.',
  busy: 'It can’t listen right now. Try again shortly.',
};
function talk() {
  const b = h('button.talk', { type: 'button', 'aria-describedby': 'who-listens', onclick: press });
  const hint = h('p.muted#who-listens', 'H-Buddy’s microphones listen, not this device’s.');
  let pending = false;
  const draw = () => {
    const s = S.status, label = { listening: 'Cancel', thinking: 'Stop', speaking: 'Stop' }[s.state];
    const can = !S.away && s.state === 'idle' && s.assistant.connected && !s.audio.muted && s.audio.microphones.some(Boolean);
    b.textContent = label || 'Talk';
    b.disabled = pending || S.away || !(label || can);
    hint.hidden = !can;
  };
  async function press() {
    const action = busy() ? 'stop' : 'button';
    pending = true;
    draw();
    try {
      const { result } = await api('command', { method: 'POST', body: { action } });
      if (RESULTS[result]) toast(RESULTS[result]);
    } catch (g) { toast(g.message); }
    // The board accepts one press every half second.
    await Promise.all([readStatus(), wait(500)]);
    pending = false;
    draw();
    if (document.activeElement === document.body) b.focus();
  }
  return follow('status', h('div.talk-block', b, hint, microphoneSwitch()), draw);
}
function microphoneSwitch() {
  const b = button('', async () => {
    const enabled = !S.status.audio.muted;
    b.disabled = true;
    // "Off" is said only if the board confirms it.
    try {
      const { muted } = await api('command', { method: 'POST', body: { action: 'mute', enabled } });
      toast(muted !== enabled ? 'That didn’t work. Try again.' : muted ? 'Microphones off.' : 'Microphones on.');
    } catch (g) { toast(g.message); }
    await readStatus();
    draw();
    if (document.activeElement === document.body) b.focus();
  });
  const draw = () => {
    const { muted, microphones } = S.status.audio;
    b.textContent = muted ? 'Unmute microphones' : 'Mute microphones';
    b.classList.toggle('filled', muted);
    b.disabled = S.away;
    b.hidden = !microphones.length;
  };
  return follow('status', b, draw);
}

// Names from the position declared by the board (millimetres from the centre, x to the right of the person in front, y towards the back).
const SIDES = ['Front', 'Front right', 'Right', 'Rear right', 'Rear', 'Rear left', 'Left', 'Front left'];
function place(i) {
  const { microphones, positions } = S.status.audio, p = positions?.[i];
  if (p) return SIDES[(Math.round(Math.atan2(p[0], -p[1]) / (Math.PI / 4)) + 8) % 8];
  return microphones.length === 2 ? ['Left', 'Right'][i] : 'Microphone ' + (i + 1);
}
const inUse = (i) => S.status.audio.used?.[i] ?? true;
const countInUse = () => S.status.audio.microphones.filter((_, i) => inUse(i)).length;
const loudness = (db) => Math.max(0, Math.min(1, (db + 70) / 70));

// The waves come from the side the voice is on, all the way round; each microphone lights up as much as it hears.
function waves(e) {
  const g = $('.s-waves', e), turn = $('.s-turn', e), spot = $('.s-mics', e);
  let angle = 0, heard = [], last = '';
  follow('status', e, () => {
    const a = S.status?.audio, alive = a?.microphones || [];
    if (last === (last = JSON.stringify([alive, a?.positions, a?.used, a?.muted]))) return;
    heard = [];
    refill(spot, alive.map((ok, i) => {
      const [x, y] = a.positions?.[i] || (alive.length === 2 ? [i ? 35 : -35, 0] : [0, 0]);
      const oval = (cls) => {
        const o = document.createElementNS('http://www.w3.org/2000/svg', 'ellipse');
        for (const [k, v] of Object.entries({ class: cls, cx: 750 + x * 5.73, cy: 293 - y * 2.29, rx: 62, ry: 25 })) o.setAttribute(k, v);
        return o;
      };
      const m = document.createElementNS('http://www.w3.org/2000/svg', 'g');
      m.setAttribute('class', 's-mic' + (a.muted || !inUse(i) ? ' idle' : !ok && alive.some(Boolean) ? ' broken' : ''));
      // No drawing is better than a wrong one.
      if (alive.length > 2 && !a.positions) return null;
      m.append(oval('s-cap'), heard[i] = oval('s-heard'));
      return m;
    }));
  });
  return follow('metrics', e, () => {
    const m = S.metrics, peak = m ? Math.max(...m.levels) : -90;
    heard.forEach((x, i) => { x.style.opacity = m && !m.muted && inUse(i) && m.levels[i] != null ? loudness(m.levels[i]) : 0; });
    const live = !!m && m.direction != null && peak > -55 && !m.muted;
    g.classList.toggle('live', live);
    if (!live) return;
    // The shortest way round, also when passing behind.
    angle += (((-m.direction - angle) % 360) + 540) % 360 - 180;
    turn.style.transform = `rotate(${angle}deg)`;
    g.dataset.strength = peak > -25 ? 3 : peak > -40 ? 2 : 1;
  });
}
// With two microphones in use front and back get confused: only the side is said.
function voiceSide(g, count) {
  const a = Math.abs(g), side = g < 0 ? 'left' : 'right';
  if (a < 22.5) return 'from the front';
  if (count < 3 || (a >= 67.5 && a < 112.5)) return 'from the ' + side;
  return a < 67.5 ? 'from the front ' + side : a < 157.5 ? 'from the rear ' + side : 'from behind';
}

function microphones() {
  const e = h('section.hearing', { 'aria-labelledby': 'mt' });
  let shape = '';
  let bars = [], where;
  const draw = () => {
    const mic = S.status.audio.microphones, muted = S.status.audio.muted;
    if (shape === (shape = JSON.stringify([S.status.audio.used, mic, muted, S.live, S.away]))) return;
    bars = [];
    if (S.away) return refill(e);
    e.classList.toggle('many', mic.length > 2);
    where = null;
    if (muted) return refill(e, h('h3#mt', 'Microphones'), h('p.muted', 'Off. H-Buddy hears nothing.'));
    if (!mic.some(Boolean)) {
      return refill(e, h('h3#mt', 'Microphones'), mic.length ? note('warn', 'I can’t hear any microphone. That is normal if you haven’t fitted them yet; otherwise check the wires inside the case.') : note('', 'The program installed on this board does not use the microphones.'));
    }
    const line = (i) => {
      const name = place(i);
      if (!inUse(i)) return h('div.level', h('span', name), h('span.muted', 'resting'));
      const b = h('b');
      const m = h('i', { role: 'meter', 'aria-label': 'Microphone, ' + name.toLowerCase(), 'aria-valuemin': '0', 'aria-valuemax': '100', 'aria-valuenow': '0' }, b);
      bars.push([b, m, i]);
      return h('div.level', h('span', name), mic[i] ? m : h('span.muted', 'not responding'));
    };
    where = h('p.muted');
    refill(e, h('h3#mt', 'What it hears'), mic.map((_, i) => line(i)), where);
  };
  follow('status', e, draw);
  let tick = 0;
  follow('metrics', e, () => {
    draw();
    const m = S.metrics;
    for (const [b, meter, i] of bars) {
      const v = m && !m.muted ? Math.round(loudness(m.levels[i]) * 100) : 0;
      b.style.width = v + '%';
      if (tick % 10 === 0) meter.setAttribute('aria-valuenow', v);
    }
    if (where && tick++ % 5 === 0) {
      where.textContent = !m ? 'Connecting to the microphones…'
        : Math.max(...m.levels) <= -55 ? 'No voice nearby.' : m.direction == null ? 'It hears something, but can’t tell from where.' : `The voice is coming ${voiceSide(m.direction, countInUse())}.`;
    }
  });
  return e;
}

function askBox() {
  const t = h('textarea#question', { rows: '1', maxlength: '500', enterkeyhint: 'send', placeholder: 'Will it rain tomorrow?',
    onkeydown: (e) => { if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) { e.preventDefault(); f.requestSubmit(); } } });
  const b = h('button.btn.filled', 'Ask');
  const why = h('p.muted#why');
  const f = h('form.ask', {
    onsubmit: async (e) => {
      e.preventDefault();
      const text = t.value.trim();
      if (!text || b.disabled) return t.focus();
      S.dialogue = { question: text, phase: 'waiting', since: Date.now() };
      notify('dialogue');
      try { await api('ask', { method: 'POST', body: { text } }); t.value = ''; } catch (g) {
        S.dialogue = { question: text, error: g.message, phase: 'error' };
        notify('dialogue');
      }
    },
  }, h('h2', h('label', { for: 'question' }, 'Ask something')), h('div.entry', t, b), why);
  t.setAttribute('aria-describedby', 'why');
  follow('status', f, () => {
    const ready = S.status.assistant.connected && !S.away;
    b.disabled = !ready || busy();
    why.textContent = ready ? '' : S.away ? 'Waiting until H-Buddy is reachable again.' : S.status.assistant.paired ? 'Waiting for the assistant to answer.' : 'First link H-Buddy to the assistant.';
    why.hidden = ready;
  });
  const exchange = h('div.exchange', { 'aria-live': 'polite' });
  const slow = setInterval(() => { if (!exchange.isConnected) clearInterval(slow); else if (S.dialogue?.phase === 'waiting') draw(); }, 5000);
  let last = '';
  function draw() {
    const d = S.dialogue;
    exchange.hidden = !d;
    if (!d) return;
    const late = Date.now() - d.since > 25000;
    if (last === (last = JSON.stringify([d.question, d.answer, d.error, d.phase, late, S.live]))) return;
    refill(exchange, d.question && h('p.said', d.question),
      d.phase === 'waiting' && h('p.muted', !S.live ? 'Question sent. Waiting for the connection to show you the answer.' : late ? 'It is taking longer than usual. Still waiting.' : 'Thinking…'),
      d.phase === 'ready' && h('p.answer', d.answer), d.phase === 'empty' && h('p.muted', 'Stopped before the answer.'),
      d.phase === 'error' && note('bad', d.error));
  }
  follow('dialogue', exchange, draw);
  follow('metrics', exchange, draw);
  f.append(exchange);
  return f;
}
