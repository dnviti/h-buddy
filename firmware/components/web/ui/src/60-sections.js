// List of the sections and the pages made only of fields.
const page = (title, text, ...rest) => [
  h('header.title', h('a.back', { href: '#/' }, 'Back to home'), h('h2', { tabindex: '-1' }, title), text && h('p.muted', text)),
  h('div.stack', ...rest)];

const BUTTON = { talk: 'Listen for a question', stop: 'Stop the answer', none: 'Do nothing' };
const buttonOptions = (...v) => Object.fromEntries(v.map((x) => [x, BUTTON[x]]));

const SECTIONS = {
  sound: {
    group: 'How it behaves', name: 'Sound and microphones', needs: 'audio', line: (c) => (S.status.audio.muted ? 'Microphones off' : overload() ? 'Too many microphones in use' : `Maximum volume ${c.audio.max_volume}%`), attention: () => S.status.audio.muted || !!overload(),
    build: () => page('Sound and microphones', '', overload() && note('warn', overload()), fields([
      ['audio.max_volume', 'slider', { label: 'Maximum volume', min: 10, step: 5, hint: 'The volume never goes above this point.' }],
      ['audio.music_during_dialogue', 'slider', { label: 'Music volume while talking', step: 5, format: (v) => (v ? v + '%' : 'silent'), hint: 'The music turns down when you call H-Buddy and comes back up when you have finished.' }],
      ['audio.gain_db', 'slider', { label: 'Microphone sensitivity', max: 36, step: 3, format: (v) => (v < 12 ? 'Low' : v < 24 ? 'Medium' : 'High') + `, ${v} dB`, hint: 'Raise it if you have to speak loudly. Lower it if the room is noisy.' }],
      ['audio.mics_used', 'select', { label: 'Microphones used', options: () => { const n = S.status.audio.microphones.length; return Array.from({ length: n - 1 }, (_, i) => [n - i, i ? String(n - i) : `All ${['', '', 'two', 'three', 'four'][n]}`]); },
        hint: 'With all of them it understands better when several people speak. Use fewer only if music or answers stutter. When you change this, it does not listen for a second.' }],
      ['audio.sounds', 'switch', { label: 'Start and end sounds', hint: 'A short sound tells you when it is listening and when it has finished.' }],
      ['audio.mic_clock_reduced', 'switch', { label: 'Long wire remedy', hint: 'Leave it off. Try turning it on only if the microphone wires are long and the levels jump for no reason.' }],
    ]), h('p.muted', 'Muting the microphones is a software command, it does not disconnect the wires. To be certain, unplug the power cable.'), hasBluetooth() && S.status.bluetooth.name && fields([OUTPUT]), button('Play test sound', async () => { if (await command({ action: 'test_sound' })) toast('Sound sent. If you can’t hear it, check the volume and the speakers.'); })),
  },
  wake_word: {
    group: 'How it behaves', name: 'Wake word', needs: 'wake_word',
    line: (c) => (c.wake_word.enabled ? `“${c.wake_word.models?.find((m) => m.id === c.wake_word.model)?.name ?? c.wake_word.model}”` : 'Off: use the button'),
    build: () => page('Wake word', 'The word is recognised inside the device: until you say it, your voice does not leave H-Buddy.', fields([
      ['wake_word.enabled', 'switch', { label: 'Listen for the word', hint: 'When off, press the button to talk.' }],
      ['wake_word.model', 'select', { label: 'Which word', options: () => (S.conf.wake_word.models || []).map((m) => [m.id, m.name]), when: () => value('wake_word.enabled') }],
      ['wake_word.sensitivity', 'slider', { label: 'How readily it hears it', when: () => value('wake_word.enabled'), hint: 'The higher it is, the further away it hears you. If it wakes by itself, lower it.' }],
      ['audio.interruptible', 'switch', { label: 'Interrupt by calling it', when: () => value('wake_word.enabled'), hint: 'While it answers, say the word again: it stops and listens to the new question. Just talking does not stop it. When off, press the button to stop it.' }],
    ]), wakeWordTest()),
  },
  light: {
    group: 'How it behaves', name: 'Light', needs: 'light', line: (c) => (c.light.enabled ? `On, ${c.light.brightness}%` + (c.light.night ? ', dimmer at night' : '') : 'Off'),
    build: () => page('Light', 'The ring shows what H-Buddy is doing.', fields([
      ['light.enabled', 'switch', { label: 'Use the light' }],
      ['light.brightness', 'slider', { label: 'Brightness', min: 5, step: 5, when: () => value('light.enabled') }],
      ['light.night', 'switch', { label: 'Dimmer at night', when: () => value('light.enabled') }],
      ['light.night_from', 'time', { label: 'From', when: () => value('light.enabled') && value('light.night') }],
      ['light.night_to', 'time', { label: 'To', when: () => value('light.enabled') && value('light.night') }],
      ['light.night_brightness', 'slider', { label: 'Night brightness', step: 5, format: (v) => (v ? v + '%' : 'off'), when: () => value('light.enabled') && value('light.night') }],
    ]), blinkButton()),
  },
  button: {
    group: 'How it behaves', name: 'Button', needs: 'button', line: (c) => BUTTON[c.button.short],
    build: () => page('Button', 'The button on top of H-Buddy does three things, depending on how long you hold it.', h('dl.gestures', [
      ['One tap', { talk: 'Listens for a question. If it is already listening or answering, it stops.', stop: 'Stops the answer.', none: 'Does nothing: you chose this below.' }[S.conf.button.short]],
      ['3 seconds', 'When you let go, it turns the microphones off or back on. While they are off the ring stays red.'],
      ['10 seconds', S.conf.button.factory_reset ? 'Erases everything and returns to factory settings. After 6 seconds the ring blinks red: if you let go then, nothing happens.' : 'Does nothing: you chose this below.'],
    ].map(([a, b]) => h('div', h('dt', a), h('dd', b)))), h('hr.stitched'), fields([
      ['button.short', 'choice', { label: 'On one tap', options: buttonOptions('talk', 'stop', 'none') }],
      ['button.factory_reset', 'switch', { label: 'Erase everything after 10 seconds', hint: 'It is the only way back in if you forget the password.' }],
    ])),
  },
  wifi: { group: 'Connections', name: 'Wi-Fi', needs: 'network', build: () => wifiPage(),
    line: (c, s) => (s.network.connected ? `${s.network.ssid}, ${signal(s.network.rssi)[1]} signal` : 'Not connected'), attention: (s) => !s.network.connected },
  assistant: { group: 'Connections', name: 'Home assistant', needs: 'assistant', build: () => assistantPage(),
    line: (c, s) => (c.assistant.address === '' ? 'Not configured' : !s.assistant.paired ? 'Not linked yet' : s.assistant.connected ? 'Connected' : 'Not answering'), attention: (s) => !s.assistant.connected },
  bluetooth: { group: 'Connections', name: 'Bluetooth', visible: hasBluetooth, build: () => bluetoothPage(),
    line: (c, s) => (!s.bluetooth.name ? 'No external speaker' : s.bluetooth.name + (s.bluetooth.connected ? ', connected' : ', not connected')), attention: (s) => !!s.bluetooth.name && !s.bluetooth.connected },
  mqtt: {
    group: 'Connections', name: 'MQTT', needs: 'mqtt', line: (c, s) => (!s.mqtt.enabled ? 'Off' : s.mqtt.connected ? 'Connected' : 'Can’t connect'), attention: (s) => s.mqtt.enabled && !s.mqtt.connected,
    build: () => page('MQTT', 'Optional. Shows H-Buddy’s volume, state and signal in Home Assistant. Questions and answers never go through here.',
      S.status.mqtt.enabled && !S.status.mqtt.connected && note('warn', S.status.mqtt.error || 'Can’t connect. Check the address, user name and password.'), fields([
        ['mqtt.enabled', 'switch', { label: 'Use MQTT' }],
        ...[['mqtt.address', 'text', { label: 'Server address', example: '192.168.1.10', keyboard: 'url' }],
          ['mqtt.port', 'number', { label: 'Port', length: 5 }],
          ['mqtt.user', 'text', { label: 'User name', hint: 'Leave it empty if the server does not ask for one.' }],
          ['mqtt.password', 'password', { label: 'Password' }],
          ['mqtt.prefix', 'text', { label: 'Discovery prefix', hint: 'Change it only if you changed it in Home Assistant too. It is usually homeassistant.' }]]
          .map(([k, t, o]) => [k, t, { ...o, when: () => value('mqtt.enabled') }]),
      ])),
  },
  name: {
    group: 'H-Buddy', name: 'Name and password', needs: 'general', line: (c) => c.general.name,
    build: () => page('Name and password', '', fields([
      ['general.name', 'text', { label: 'Name', length: 32, capitalize: true, hint: 'Usually the room: Kitchen, Living room.' }]]), blinkButton(), h('hr.stitched'),
    h('h3', 'Password of this page'), fields([
      ['access.current_password', 'password', { label: 'Current password', extra: true, autocomplete: 'current-password' }],
      ['access.password', 'password', { label: 'New password', autocomplete: 'new-password', hint: 'At least 8 characters.' }],
      ['access.session_min', 'select', { label: 'Close the page after', options: [[15, '15 minutes'], [60, '1 hour'], [480, '8 hours'], [1440, '1 day'], [10080, '7 days']], hint: 'Then it asks for the password again.' }],
    ])),
  },
  update: { group: 'H-Buddy', name: 'Update', line: (c, s) => 'Version ' + s.version, attention: (s) => s.update.rolled_back, build: () => updatePage() },
  status: { group: 'H-Buddy', name: 'Status and restart', line: (c, s) => 'On for ' + duration(s.uptime_s), attention: (s) => s.state === 'error', build: () => statusPage() },
};
// The board says whether it can keep up with the microphones in time: 0 fine, 1 at the limit, 2 no.
const overload = () => S.status.audio.realtime === 2 && (fromConf('audio.mics_used') > 2 ? 'H-Buddy struggles to keep up with all the microphones and may miss words. Use one fewer.' : 'H-Buddy struggles to keep up with the microphones and may miss words.');
const blinkButton = () => button('Blink the light', async () => { if (await command({ action: 'identify' })) toast('Look at H-Buddy: the light is blinking.'); });

// How sure the board is that it heard the word, with the maximum held for two seconds.
function wakeWordTest() {
  const b = h('b'), m = h('i', { role: 'meter', 'aria-label': 'How well it recognised it', 'aria-valuemin': '0', 'aria-valuemax': '100' }, b), t = h('p.muted');
  let peak = 0, at = 0;
  const e = h('section.hearing', { 'aria-labelledby': 'tw' }, h('h3#tw', 'Try it'), m, t);
  follow('changes', e, () => { e.hidden = !value('wake_word.enabled') || !S.status.audio.microphones.some(Boolean); });
  return follow('metrics', e, () => {
    const f = S.metrics?.confidence ?? 0;
    if (f >= peak || Date.now() - at > 2000) { peak = f; at = Date.now(); }
    const v = Math.round(peak * 100);
    b.style.width = v + '%';
    m.setAttribute('aria-valuenow', v);
    const phrase = S.status.audio.muted ? 'The microphones are off.' : peak > 0.8 ? 'Recognised well.' : peak > 0.4 ? 'Nearly. Say it more clearly or closer.' : 'Say the word in a normal voice.';
    if (t.textContent !== phrase) t.textContent = phrase;
  });
}

function sectionList() {
  const e = h('nav', { 'aria-label': 'Settings' });
  let last = '';
  const draw = () => {
    const c = S.conf, s = S.status;
    if (!c) return;
    const lines = Object.entries(SECTIONS).filter(([, x]) => (!x.needs || c[x.needs]) && (!x.visible || x.visible())).map(([k, x]) => [k, x, x.line(c, s), !!x.attention?.(s)]);
    if (last === (last = JSON.stringify(lines.map(([k, , r, g]) => [k, r, g])))) return;
    const focused = e.contains(document.activeElement) && document.activeElement.getAttribute('href');
    refill(e, ['How it behaves', 'Connections', 'H-Buddy'].map((g) => h('section.group', h('hr.stitched'), h('h3', g),
      h('ul', lines.filter(([, x]) => x.group === g).map(([k, x, r, attention]) => h('li', h('a.row' + (attention ? '.attention' : ''), { href: '#/' + k }, h('strong', x.name), h('small', r))))))));
    if (focused) $(`a[href="${focused}"]`, e)?.focus();
  };
  follow('conf', e, draw);
  return follow('status', e, draw);
}
function footer() {
  const choice = h('select#theme', { onchange: () => theme(choice.value) }, [['auto', 'Same as device'], ['light', 'Light'], ['dark', 'Dark']].map(([v, t]) => h('option', { value: v, selected: v === theme() }, t)));
  return h('footer', h('hr.stitched'), h('div.foot', h('div.field', h('label', { for: 'theme' }, 'Page colours'), choice),
    button('Log out', async () => {
      try { await api('logout', { method: 'POST' }); location.reload(); } catch (g) { toast(g.message); }
    })));
}
