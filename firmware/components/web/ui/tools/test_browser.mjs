// Tests the page in real Chrome against the fake server: paths, states, widths, themes, console errors.
// Usage: node test_browser.mjs [folder for screenshots] [paths|screens|large]     Needs Node 22+ and google-chrome.
import { spawn } from 'node:child_process';
import { mkdtempSync, rmSync, writeFileSync, mkdirSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const HERE = dirname(fileURLToPath(import.meta.url)), PORT = 8097, SITE = `http://127.0.0.1:${PORT}`;
const shots = process.argv[2], only = process.argv[3], tmp = mkdtempSync(join(tmpdir(), 'h-buddy-web-'));
if (shots) mkdirSync(shots, { recursive: true });
const server = spawn('python3', ['-B', join(HERE, 'fake_server.py'), PORT], { stdio: 'inherit' });
const chrome = spawn('google-chrome', ['--headless=new', '--remote-debugging-port=9337', `--user-data-dir=${tmp}/p`, '--no-first-run', '--hide-scrollbars', '--lang=en-GB', 'about:blank'], { stdio: 'ignore' });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

let ws, n = 0, done = 0;
const waiting = new Map(), problems = [], failed = [];
async function connect() {
  for (let i = 0; i < 60; i++, await sleep(200)) {
    try {
      const t = (await (await fetch('http://127.0.0.1:9337/json')).json()).find((x) => x.type === 'page');
      ws = new WebSocket(t.webSocketDebuggerUrl);
      await new Promise((ok, no) => { ws.onopen = ok; ws.onerror = no; });
      break;
    } catch { /* the browser is starting */ }
  }
  ws.onmessage = ({ data }) => {
    const m = JSON.parse(data);
    if (m.id) { waiting.get(m.id)?.(m); waiting.delete(m.id); }
    if (m.method === 'Runtime.exceptionThrown') problems.push(m.params.exceptionDetails.exception?.description || m.params.exceptionDetails.text);
    // The intended 401/400 responses and the "vanished" board leave network lines: they are not page errors.
    if (m.method === 'Log.entryAdded' && m.params.entry.level === 'error' && m.params.entry.source !== 'network') problems.push(m.params.entry.text);
    if (m.method === 'Runtime.consoleAPICalled' && m.params.type === 'error') problems.push(JSON.stringify(m.params.args));
    if (m.method === 'Page.javascriptDialogOpening') cdp('Page.handleJavaScriptDialog', { accept: true });
  };
  for (const d of ['Page', 'Runtime', 'Log', 'Network', 'DOM']) await cdp(d + '.enable');
}
const cdp = (method, params = {}) => new Promise((ok, no) => {
  const io = ++n, expiry = setTimeout(() => { waiting.delete(io); no(new Error('No response: ' + method + ' ' + (params.expression || params.url || '').slice(0, 120))); }, 12000);
  waiting.set(io, (m) => { clearTimeout(expiry); ok(m.result ?? m); });
  ws.send(JSON.stringify({ id: io, method, params }));
});
async function js(code) {
  const r = await cdp('Runtime.evaluate', { expression: code, awaitPromise: true, returnByValue: true, userGesture: true });
  if (r.exceptionDetails) throw new Error(code + '\n' + r.exceptionDetails.exception?.description);
  return r.result.value;
}
async function until(code, ms = 6000) {
  for (const t = Date.now(); Date.now() - t < ms; await sleep(60)) if (await js(code).catch(() => false)) return true;
  return false;
}
async function check(name, code, ms) {
  done++;
  if (!(await until(code, ms))) { failed.push(name); console.log('NO  ' + name); }
}
const has = (t) => `document.body.innerText.replaceAll('\\u2060','').includes(${JSON.stringify(t)})`;
const press = async (t) => { if (!(await until(`[...document.querySelectorAll('button,a.row,a')].some(b=>b.offsetParent&&b.innerText.trim().startsWith(${JSON.stringify(t)}))`))) throw new Error('Missing button ' + t);
  await js(`{const l=[...document.querySelectorAll('button,a')].filter(b=>b.offsetParent&&b.innerText.trim().startsWith(${JSON.stringify(t)}));(l.find(b=>b.closest('dialog'))||l[0]).click()}`); await sleep(80); };
const type = (sel, v) => js(`{const e=document.querySelector(${JSON.stringify(sel)});e.focus();e.value=${JSON.stringify(v)};e.dispatchEvent(new Event('input',{bubbles:true}))}`);
const fake = (q) => fetch(`${SITE}/fake?${q}`);
let wide = 0;
const size = (width, height, scale = 1) => cdp('Emulation.setDeviceMetricsOverride', { width: (wide = width), height, deviceScaleFactor: scale, mobile: width < 700 });
const media = (theme, still) => cdp('Emulation.setEmulatedMedia', { features: [{ name: 'prefers-color-scheme', value: theme }, { name: 'prefers-reduced-motion', value: still ? 'reduce' : 'no-preference' }] });
async function open(scene, route = '', login = true) {
  await fake('scene=' + scene);
  await cdp('Page.navigate', { url: 'about:blank' });
  // Two overlapping navigations hang Chrome.
  await until('location.href==="about:blank"&&document.readyState==="complete"');
  await cdp('Page.navigate', { url: `${SITE}/#/${route}` });
  if (!(await until('document.querySelector("main")'))) throw new Error('Empty page');
  if (login && await js('!!document.querySelector("#password")')) { await type('#password', 'test1234'); await press('Log in'); }
  await until(login ? 'document.querySelector(".device")' : 'document.querySelector("form")');
  await js('document.fonts.ready.then(()=>1)');
  await sleep(250);
}
async function shoot(name, full = true) {
  if (!shots) return;
  const r = await cdp('Page.captureScreenshot', { captureBeyondViewport: full, ...(full && { clip: { x: 0, y: 0, scale: 1, ...(await js('({width:innerWidth,height:Math.max(innerHeight,document.documentElement.scrollHeight)})')) } }) });
  writeFileSync(join(shots, name + '.png'), Buffer.from(r.data, 'base64'));
}
// Rules that hold on every screen: no sideways scrolling, large targets, contrast, names for screen readers.
const RULES = `(()=>{const g=[];const L=WIDTH;
if(document.documentElement.scrollWidth>L)g.push('scrolls sideways: '+document.documentElement.scrollWidth+' > '+L+' '+[...document.querySelectorAll('#app *')].filter(e=>e.getBoundingClientRect().right>L+1&&!e.closest('svg')).slice(0,3).map(e=>e.tagName+'.'+e.className));
const vis=e=>{const r=e.getBoundingClientRect();return r.width&&r.height&&getComputedStyle(e).visibility!='hidden'&&!e.closest('.sr-only,.skip,svg')};
const c=document.createElement('canvas').getContext('2d',{willReadFrequently:true});
const rgb=s=>{c.clearRect(0,0,1,1);c.fillStyle=s;c.fillRect(0,0,1,1);const d=c.getImageData(0,0,1,1).data;return[d[0],d[1],d[2],d[3]/255]};
const lum=a=>{const[r,v,b]=a.map(x=>(x/=255)<=.04045?x/12.92:((x+.055)/1.055)**2.4);return .2126*r+.7152*v+.0722*b};
const backdrop=e=>{for(;e;e=e.parentElement){const x=rgb(getComputedStyle(e).backgroundColor);if(x[3]>.9)return x}return rgb(getComputedStyle(document.body).backgroundColor)};
for(const e of document.querySelectorAll('body *')){if(!vis(e)||e.closest(':disabled')||![...e.childNodes].some(x=>x.nodeType==3&&x.data.trim()))continue;
const a=lum(rgb(getComputedStyle(e).color)),b=lum(backdrop(e)),k=(Math.max(a,b)+.05)/(Math.min(a,b)+.05);if(k<4.5)g.push('contrast '+k.toFixed(2)+' “'+e.textContent.trim().slice(0,30)+'”')}
for(const e of document.querySelectorAll('button,a,input,select,textarea,summary')){if(!vis(e))continue;const r=e.getBoundingClientRect();
if(r.height<24||r.width<24)g.push('small: '+e.outerHTML.slice(0,70));
if(!(e.innerText?.trim()||e.getAttribute('aria-label')||e.labels?.length))g.push('no name: '+e.outerHTML.slice(0,70))}
const id=[...document.querySelectorAll('[id]')].map(e=>e.id);id.filter((x,i)=>id.indexOf(x)!=i).forEach(x=>g.push('duplicate id '+x));
for(const e of document.querySelectorAll('[style]'))if(e.getAttribute('style')&&!e.style.length)g.push('blocked style');
return g})()`;
async function rules(name) {
  done++;
  const g = await js(RULES.replaceAll('WIDTH', wide));
  if (g.length) { failed.push(name); console.log('NO  ' + name + '\n    ' + [...new Set(g)].join('\n    ')); }
}

async function paths() {
  await size(390, 844);
  await media('light', false);
  await open('new', '', false);
  await check('setup: product name and microphones in the drawing', `${has('H-Buddy setup, step 1 of 3')}&&document.querySelectorAll('.s-mic').length===4`);
  await press('Next');
  await check('setup: asks for the network', has('Choose a network above'));
  await until('document.querySelector("[data-ssid]")');
  await check('setup: duplicate networks merged', 'document.querySelectorAll("[data-ssid]").length===4');
  await js('document.querySelector("[data-ssid=\\"Smith Home\\"]").click()');
  await check('setup: focus on the password', 'document.activeElement.id==="g-wifi"');
  await type('#g-wifi', 'wrong-one');
  await press('Next'); await type('#g-name', 'Kitchen'); await press('Next'); await type('#g-password', 'short'); await press('Connect');
  await check('setup: short password', has('Use at least 8 characters'));
  await type('#g-password', 'test1234'); await press('Connect');
  await check('setup: wrong Wi-Fi goes back to the field', `${has('The Wi-Fi password is wrong')}&&document.activeElement.id==="g-wifi"`, 9000);
  await type('#g-wifi', 'right-one'); await press('Next'); await press('Next'); await press('Connect');
  await check('setup: online with address', `${has('Kitchen is online')}&&${has('h-buddy-3f8c.local')}`, 9000);
  await press('Show the code');
  await check('setup: no code without an address', has('Enter the Home Assistant address'));
  await type('#g-ha', 'house'); await press('Show the code');
  await check('setup: wrong address', has('Enter an address like'));
  await type('#g-ha', 'https://home.example.org'); await press('Show the code');
  await check('pairing: code', has('482 615'));
  await rules('pairing'); await shoot('code');
  await fake('action=pair');
  await check('pairing: finishes by itself', 'document.querySelector(".device")', 9000);

  await open('home', '', false);
  await fake('scene=home'); await fake('action=expire');
  await cdp('Page.reload'); await until('document.querySelector("#password")');
  await type('#password', 'no'); await press('Log in');
  await check('login: attempts left', has('4 attempts left'));
  for (let i = 0; i < 4; i++) { await sleep(150); await press('Log in'); }
  await check('login: wait', has('Try again in'));
  await until('!document.querySelector("form button.filled").disabled', 8000);

  await open('home');
  await type('#question', 'How much energy did I use yesterday?'); await press('Ask');
  await check('question: purple light', 'document.documentElement.dataset.state==="thinking"');
  await check('question: answer', has('11.4 kWh')); await shoot('answer');
  await press('Stop');
  await check('stop', 'document.documentElement.dataset.state==="idle"');
  await sleep(2600); await type('#question', 'give me an error'); await press('Ask');
  await check('question: error', has('can’t answer right now'));
  await js('{const v=document.querySelector("#vol");v.value=70;v.dispatchEvent(new Event("input"))}');
  await sleep(500);
  await check('volume arrived', 'fetch("/api/status").then(r=>r.json()).then(s=>s.audio.volume===70)');

  await press('MQTT');
  await check('focus on the heading', 'document.activeElement.tagName==="H2"');
  await js('document.querySelector("#mqtt-enabled").click()');
  await type('#mqtt-address', 'wrong'); await shoot('changes', false); await rules('changes'); await press('Save');
  await check('error on the right field', `${has('not written correctly')}&&document.activeElement.id==="mqtt-address"`);
  await press('Back to');
  await check('unsaved changes warning', has('Save the changes?')); await rules('dialog'); await press('Stay here');
  await check('stays on the page', 'location.hash==="#/mqtt"&&document.querySelector("#mqtt-address").value==="wrong"');
  await fake('action=expire'); await type('#mqtt-address', '192.168.1.10'); await press('Save');
  await check('expired session: dialog', has('Log in again')); await shoot('expired', false);
  await js('document.querySelector("dialog #password").focus()'); await type('dialog #password', 'test1234'); await press('Log in');
  await check('expired session: saves anyway', `${has('Saved.')}&&document.querySelector('.savebar').hidden`);
  await press('Back to');
  await check('return: focus on the row', 'document.activeElement.getAttribute("href")==="#/mqtt"');

  await press('Name and password'); await type('#access-password', 'brand-new-one'); await press('Save');
  await check('password: asks for the current one', has('Enter the password you use now')); await press('Cancel');
  await press('Back to'); await press('Wi-Fi'); await press('Choose another network'); await until('document.querySelector("[data-ssid]")');
  await js('document.querySelector("[data-ssid=Guests]").click()');
  await check('open network without password', 'document.querySelector("#network-password").placeholder==="Not needed"'); await press('Cancel');

  await fake('action=vanish');
  await check('unreachable', has('I can’t reach H-Buddy'), 20000); await rules('unreachable'); await shoot('away');
  await fake('action=return');
  await check('comes back by itself', `!${has('I can’t reach H-Buddy')}`, 8000);
  await press('Back to'); await press('Status and restart'); await check('log', has('Microphone 4 is not responding'));
  await press('Restart'); await press('Restart');
  await check('restart in progress', has('Restarting')); await shoot('restart');
  await check('restart: asks for the password', has('has restarted'), 15000);
  await type('dialog #password', 'test1234'); await press('Log in');
  await check('restart: back to the page', has('You restarted it'), 8000);

  await press('Back to'); await press('Update');
  const { root } = await cdp('DOM.getDocument');
  const upload = async (name, data, target = '#file') => {
    writeFileSync(join(tmp, name), data);
    const { nodeId } = await cdp('DOM.querySelector', { nodeId: root.nodeId, selector: target });
    const node = nodeId || (await cdp('DOM.querySelector', { nodeId: (await cdp('DOM.getDocument')).root.nodeId, selector: target })).nodeId;
    await cdp('DOM.setFileInputFiles', { nodeId: node, files: [join(tmp, name)] });
  };
  await upload('photo.bin', 'hello'); await check('update: wrong file', has('is not an H-Buddy update'));
  await upload('short.bin', Buffer.from([0xe9, 1, 2])); await press('Install'); await check('update: rejected by the board', has('damaged or incomplete'));
  await upload('good.bin', Buffer.concat([Buffer.from([0xe9]), Buffer.alloc(1500000)]));
  await cdp('Network.emulateNetworkConditions', { offline: false, latency: 5, downloadThroughput: 1e7, uploadThroughput: 6e5 });
  await press('Install'); await check('update: progress', '+document.querySelector("progress")?.value>15&&+document.querySelector("progress").value<100'); await shoot('progress'); await rules('progress');
  await check('update: installing', has('Installing the update'), 9000);
  await cdp('Network.emulateNetworkConditions', { offline: false, latency: 0, downloadThroughput: -1, uploadThroughput: -1 });
  await until('document.querySelector("dialog #password")', 15000); await type('dialog #password', 'test1234'); await press('Log in');
  await check('update: new version', has('It now has version 1.1.0'), 8000);
  await press('Back to'); await press('Status and restart'); await press('Erase everything'); await type('#password-reset', 'no'); await press('Erase everything');
  await check('factory reset: wrong password', has('Wrong password')); await type('#password-reset', 'test1234');
  await press('Erase everything'); await check('factory reset: instructions', has('Back to factory settings'));

  await open('home');
  await check('music: no panel without music', '!document.querySelector(".playing")&&!document.querySelector("a[href=\\"#/bluetooth\\"]")');
  await open('music');
  await press('Pause'); await check('music: paused', has('Paused')); await press('Resume');
  await until('[...document.querySelectorAll("button")].some(b=>b.innerText==="Pause")');
  await type('#question', 'Will it rain tomorrow?'); await press('Ask');
  await check('music: turned down', has('Turned down while you talk'), 1400); await check('music: comes back at the end', `!${has('Turned down')}`, 9000);
  await press('Stop music'); await check('music: panel disappears', '!document.querySelector(".playing")');
  await open('bluetooth_empty', 'bluetooth'); await press('Search'); await until(has('Bedroom TV')); await rules('bluetooth: list'); await shoot('bluetooth-list');
  await press('Bedroom TV'); await check('bluetooth: refused', has('refused'));
  await press('Search'); await press('Living room speaker'); await check('bluetooth: connected', has('Connected to “Living room speaker”'));
  await press('Forget'); await press('Forget'); await check('bluetooth: forgotten', has('put it in pairing mode'));

  await open('listening');
  await check('four microphones: names and drawing', `[...document.querySelectorAll('.level')].map(e=>e.innerText.trim()).join()==='Left,Right,Front,Rear'&&document.querySelectorAll('.level').length===4&&document.querySelectorAll('.s-mic').length===4&&[...document.querySelectorAll('.s-mic')].every(m=>m.getBoundingClientRect().width>0)`);
  await check('four microphones: front left', has('The voice is coming from the front left.'));
  await open('behind');
  await check('direction: behind', has('The voice is coming from behind.'));
  const turns = await js(`new Promise(r=>{const v=[];const t=setInterval(()=>{v.push(parseFloat(document.querySelector('.s-turn').style.transform.slice(7)));if(v.length>30){clearInterval(t);r(Math.max(...v.slice(1).map((x,i)=>Math.abs(x-v[i]))))}},100)})`);
  await check('direction: no full turn when passing behind', `${turns}<20`);
  await open('two_microphones');
  await check('two microphones: names, drawing, side only', `document.querySelectorAll('.level').length===2&&${has('The voice is coming from the left.')}&&document.querySelectorAll('.s-mic').length===2`);
  await press('Wake word'); await check('interrupt: hidden if the board does not send it', `!${has('Interrupt by calling it')}`);
  await open('broken_microphone'); await check('broken microphone', `${has('not responding')}&&document.querySelectorAll('.s-mic.broken').length===1`);
  await open('home', 'wake_word'); await js('document.querySelector("#audio-interruptible").click()'); await press('Save');
  await check('interrupt: is saved', 'fetch("/api/config").then(r=>r.json()).then(c=>c.audio.interruptible===false)');

  await open('two_microphones', 'update'); await check('models: hidden if the board has none', `!${has('Voice models')}`);
  await open('home', 'update');
  await upload('program.bin', Buffer.from([0xe9, 1, 2]), '#file-models'); await check('models: wrong file', has('does not contain voice models'));
  await upload('short.bin', Buffer.from([2, 0, 0, 0, 65]), '#file-models'); await press('Install'); await check('models: rejected by the board', has('wrong size'));
  await upload('srmodels.bin', Buffer.concat([Buffer.from([2, 0, 0, 0, 65]), Buffer.alloc(900000)]), '#file-models'); await rules('models: confirmation'); await shoot('models');
  await press('Install'); await check('models: restarts', has('Installing the update'));
  await until('document.querySelector("dialog #password")', 15000); await type('dialog #password', 'test1234'); await press('Log in');
  await check('models: finished', has('Update finished'), 8000);

  await open('listening', 'sound'); await js('{const s=document.querySelector("#audio-mics_used");s.selectedIndex=1;s.dispatchEvent(new Event("change"))}'); await press('Save');
  await check('microphones used: saved as a number', 'fetch("/api/config").then(r=>r.json()).then(c=>c.audio.mics_used===3)'); await press('Back to');
  await check('microphones used: one resting', `${has('resting')}&&document.querySelectorAll('.s-mic.idle').length===1`); await rules('microphones used'); await shoot('used');
  await open('home', 'assistant'); await check('assistant: identity', `${has('a0:b1:c2:d3:3f:8c')}&&${has('H-Buddy')}`);
  await check('name: the chosen one comes first', 'document.title==="Kitchen (H-Buddy)"&&document.querySelector("h1").innerText==="Kitchen"');
  await check('assistant: Home Assistant menu items', has('“H-Buddy permissions”'));
  await open('no_address'); await check('no address: says so', `${has('The assistant is not configured')}&&${has('Not configured')}`);
  await open('no_address', 'assistant'); await check('no address: no code', `${has('Not configured. Enter')}&&!${has('Show the code')}`);
  await type('#assistant-address', 'https://home.example.org'); await press('Save');
  await check('no address: offers the code after saving', has('Show the code'));
  await type('#assistant-address', ''); await press('Save');
  await check('address: can be removed', has('Not configured. Enter'));
  await open('default_name'); await check('name: default not repeated', 'document.title==="H-Buddy"');

  const big = (t, off = false) => `(b=>b.innerText===${JSON.stringify(t)}&&b.disabled===${off})(document.querySelector('.talk'))`;
  await open('home');
  await check('talk: says who listens', `${big('Talk')}&&${has('H-Buddy’s microphones listen, not this device’s.')}`);
  await press('Talk'); await check('talk: becomes Cancel', `${big('Cancel')}&&document.documentElement.dataset.state==='listening'`); await rules('talk: listening'); await shoot('talk');
  await check('talk: focus stays on the button', 'document.activeElement.className==="talk"');
  await press('Cancel'); await check('talk: cancelled', big('Talk'));
  await fake('scene=speaking'); await check('talk: Stop, one button only', `${big('Stop')}&&[...document.querySelectorAll('button')].filter(b=>b.innerText.startsWith('Stop')).length===1`, 7000);
  await press('Stop'); await check('talk: stopped', big('Talk'));
  await fake('action=mute'); await check('muted from the real button: shows at once', `${big('Talk', true)}&&${has('Unmute microphones')}`, 1500);
  await open('home'); await fake('action=broken'); await press('Mute microphones');
  await check('failed mute: does not say off', `${has('I couldn’t mute')}&&${has('Mute microphones')}&&!${has('Microphones off')}`);
  await open('home'); await press('Mute microphones');
  await check('muted: shows everywhere', `${big('Talk', true)}&&${has('Turn the microphones on to talk')}&&${has('Unmute microphones')}&&document.documentElement.dataset.state==='muted'&&document.querySelectorAll('.s-mic.idle').length===4&&!document.querySelector('.level')`);
  // The button color changes in 150 ms.
  await check('muted: focus stays on the button', 'document.activeElement.innerText==="Unmute microphones"', 3000); await sleep(250); await rules('muted'); await shoot('muted');
  await press('Unmute microphones'); await check('muted: removed', `${big('Talk')}&&document.querySelectorAll('.level').length===4&&document.querySelectorAll('.s-mic.idle').length===0`);
  await open('muted'); await check('muted: stopped microphones do not look broken', `!${has('I can’t hear any microphone')}&&!document.querySelector('.s-mic.broken')`);
  await press('Button'); await check('button: three durations', `${has('One tap')}&&${has('3 seconds')}&&${has('10 seconds')}`);
  await open('no_microphones'); await check('talk: off without microphones', `${big('Talk', true)}&&${has('The microphones are not connected')}`);
  await open('music_listening'); await check('talk: stays distinct with music', `${big('Cancel')}&&${has('Stop music')}&&!${has('Stop the answer')}`);

  // Keyboard: from the first Tab you reach the content and the buttons answer to Enter.
  // The second time without going through the login, which moves the focus.
  await open('home'); await open('home');
  const key = async (k, code) => { for (const t of ['keyDown', 'keyUp']) await cdp('Input.dispatchKeyEvent', { type: t, key: k, code: k, windowsVirtualKeyCode: code, text: t === 'keyDown' && code === 13 ? '\r' : undefined }); };
  await key('Tab', 9);
  await check('keyboard: skip to content', 'document.activeElement.className==="skip"&&document.activeElement.getBoundingClientRect().top>=0');
  await media('light', true); await fake('scene=thinking'); await sleep(300);
  await check('reduced motion', 'getComputedStyle(document.querySelector(".s-light")).animationName==="none"');
  await open('home', 'status');
}

async function screens() {
  const pages = [['home', ''], ['listening', ''], ['thinking', ''], ['speaking', ''], ['muted', ''], ['no_network', ''], ['error', ''], ['no_microphones', ''], ['broken_microphone', ''], ['two_microphones', ''], ['behind', ''], ['voice_lite', ''], ['overload', ''], ['overload', 'sound'], ['overload', 'status'], ['default_name', ''], ['unpaired', ''], ['disconnected', ''],
    ...['sound', 'wake_word', 'light', 'button', 'wifi', 'assistant', 'mqtt', 'name', 'update', 'status'].map((p) => ['home', p]), ['error', 'status'], ['rolled_back', 'update'], ['music', ''], ['music_listening', ''], ['bluetooth', ''], ['bluetooth', 'sound'], ['bluetooth', 'bluetooth'], ['bluetooth_empty', 'bluetooth'], ['unpaired', 'assistant'], ['no_address', ''], ['no_address', 'assistant']];
  for (const theme of only === 'large' ? [] : ['light', 'dark']) {
    for (const [l, a] of [[320, 640], [390, 844], [768, 1024], [1280, 860]]) {
      await size(l, a);
      await media(theme, true);
      for (const [scene, route] of pages) {
        await open(scene, route);
        if (scene === 'listening') await sleep(300);
        const name = `${theme}-${l}-${scene}${route && '-' + route}`;
        await rules(name);
        await shoot(name);
      }
      await fake('action=expire'); await open('home', '', false); await rules(`${theme}-${l}-login`); await shoot(`${theme}-${l}-login`);
      await open('new', '', false); await until('document.querySelector("[data-ssid]")'); await rules(`${theme}-${l}-setup`); await shoot(`${theme}-${l}-setup`);
    }
  }
  // Text at 200% on 320 px.
  await size(320, 640); await media('light', true);
  for (const [scene, route] of pages) {
    await open(scene, route);
    await js('{const r=[...document.styleSheets][0];r.insertRule("html{font-size:200%!important}",r.cssRules.length)}');
    await sleep(80); await rules(`large-${scene}-${route}`); await shoot(`large-${scene}${route && '-' + route}`);
  }
}

let exitCode = 1;
try {
  await connect();
  if (!only || only === 'paths') await paths();
  if (only !== 'paths') await screens();
  if (problems.length) console.log('CONSOLE ERRORS\n' + [...new Set(problems)].join('\n'));
  console.log(`${done} checks, ${failed.length} failed, ${problems.length} console errors`);
  exitCode = failed.length || problems.length ? 1 : 0;
} catch (e) { console.log(e.message, problems); if (shots) await shoot('_failure').catch(() => {}); } finally {
  ws?.close(); server.kill(); chrome.kill();
  await sleep(800);
  rmSync(tmp, { recursive: true, force: true, maxRetries: 5, retryDelay: 300 });
}
process.exit(exitCode);
