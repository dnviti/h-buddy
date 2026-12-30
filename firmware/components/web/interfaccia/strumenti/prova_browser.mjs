// Prova la pagina in Chrome vero contro il server finto: percorsi, stati, larghezze, temi, errori in console.
// Uso: node prova_browser.mjs [cartella per le schermate] [percorsi|stati|grande]     Serve Node 22+ e google-chrome.
import { spawn } from 'node:child_process';
import { mkdtempSync, rmSync, writeFileSync, mkdirSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const QUI = dirname(fileURLToPath(import.meta.url)), PORTA = 8097, SITO = `http://127.0.0.1:${PORTA}`;
const foto = process.argv[2], solo = process.argv[3], tmp = mkdtempSync(join(tmpdir(), 'alto-web-'));
if (foto) mkdirSync(foto, { recursive: true });
const server = spawn('python3', ['-B', join(QUI, 'server_finto.py'), PORTA], { stdio: 'inherit' });
const chrome = spawn('google-chrome', ['--headless=new', '--remote-debugging-port=9337', `--user-data-dir=${tmp}/p`, '--no-first-run', '--hide-scrollbars', '--lang=it', 'about:blank'], { stdio: 'ignore' });
const dormi = (ms) => new Promise((r) => setTimeout(r, ms));

let ws, n = 0, fatte = 0;
const attese = new Map(), guai = [], falliti = [];
async function collega() {
  for (let i = 0; i < 60; i++, await dormi(200)) {
    try {
      const t = (await (await fetch('http://127.0.0.1:9337/json')).json()).find((x) => x.type === 'page');
      ws = new WebSocket(t.webSocketDebuggerUrl);
      await new Promise((ok, no) => { ws.onopen = ok; ws.onerror = no; });
      break;
    } catch { /* il browser sta partendo */ }
  }
  ws.onmessage = ({ data }) => {
    const m = JSON.parse(data);
    if (m.id) { attese.get(m.id)?.(m); attese.delete(m.id); }
    if (m.method === 'Runtime.exceptionThrown') guai.push(m.params.exceptionDetails.exception?.description || m.params.exceptionDetails.text);
    // Le risposte 401/400 volute e la scheda «sparita» lasciano righe di rete: non sono errori della pagina.
    if (m.method === 'Log.entryAdded' && m.params.entry.level === 'error' && m.params.entry.source !== 'network') guai.push(m.params.entry.text);
    if (m.method === 'Runtime.consoleAPICalled' && m.params.type === 'error') guai.push(JSON.stringify(m.params.args));
    if (m.method === 'Page.javascriptDialogOpening') cdp('Page.handleJavaScriptDialog', { accept: true });
  };
  for (const d of ['Page', 'Runtime', 'Log', 'Network', 'DOM']) await cdp(d + '.enable');
}
const cdp = (method, params = {}) => new Promise((ok, no) => {
  const io = ++n, scade = setTimeout(() => { attese.delete(io); no(new Error('Nessuna risposta: ' + method + ' ' + (params.expression || params.url || '').slice(0, 120))); }, 12000);
  attese.set(io, (m) => { clearTimeout(scade); ok(m.result ?? m); });
  ws.send(JSON.stringify({ id: io, method, params }));
});
async function js(codice) {
  const r = await cdp('Runtime.evaluate', { expression: codice, awaitPromise: true, returnByValue: true, userGesture: true });
  if (r.exceptionDetails) throw new Error(codice + '\n' + r.exceptionDetails.exception?.description);
  return r.result.value;
}
async function finche(codice, ms = 6000) {
  for (const t = Date.now(); Date.now() - t < ms; await dormi(60)) if (await js(codice).catch(() => false)) return true;
  return false;
}
async function prova(nome, codice, ms) {
  fatte++;
  if (!(await finche(codice, ms))) { falliti.push(nome); console.log('NO  ' + nome); }
}
const testo = (t) => `document.body.innerText.replaceAll('\\u2060','').includes(${JSON.stringify(t)})`;
const premi = async (t) => { if (!(await finche(`[...document.querySelectorAll('button,a.riga,a')].some(b=>b.offsetParent&&b.innerText.trim().startsWith(${JSON.stringify(t)}))`))) throw new Error('Manca il pulsante ' + t);
  await js(`{const l=[...document.querySelectorAll('button,a')].filter(b=>b.offsetParent&&b.innerText.trim().startsWith(${JSON.stringify(t)}));(l.find(b=>b.closest('dialog'))||l[0]).click()}`); await dormi(80); };
const scrivi = (sel, v) => js(`{const e=document.querySelector(${JSON.stringify(sel)});e.focus();e.value=${JSON.stringify(v)};e.dispatchEvent(new Event('input',{bubbles:true}))}`);
const finto = (q) => fetch(`${SITO}/finto?${q}`);
let largo = 0;
const misura = (width, height, scala = 1) => cdp('Emulation.setDeviceMetricsOverride', { width: (largo = width), height, deviceScaleFactor: scala, mobile: width < 700 });
const media = (tema, fermo) => cdp('Emulation.setEmulatedMedia', { features: [{ name: 'prefers-color-scheme', value: tema }, { name: 'prefers-reduced-motion', value: fermo ? 'reduce' : 'no-preference' }] });
async function apri(scena, dove = '', entra = true) {
  await finto('scena=' + scena);
  await cdp('Page.navigate', { url: 'about:blank' });
  await finche('location.href==="about:blank"&&document.readyState==="complete"'); // due navigazioni accavallate bloccano Chrome
  await cdp('Page.navigate', { url: `${SITO}/#/${dove}` });
  if (!(await finche('document.querySelector("main")'))) throw new Error('Pagina vuota');
  if (entra && await js('!!document.querySelector("#chiave")')) { await scrivi('#chiave', 'prova1234'); await premi('Entra'); }
  await finche(entra ? 'document.querySelector(".pezzo")' : 'document.querySelector("form")');
  await js('document.fonts.ready.then(()=>1)');
  await dormi(250);
}
async function scatta(nome, tutta = true) {
  if (!foto) return;
  const r = await cdp('Page.captureScreenshot', { captureBeyondViewport: tutta, ...(tutta && { clip: { x: 0, y: 0, scale: 1, ...(await js('({width:innerWidth,height:Math.max(innerHeight,document.documentElement.scrollHeight)})')) } }) });
  writeFileSync(join(foto, nome + '.png'), Buffer.from(r.data, 'base64'));
}
// Regole che valgono in ogni schermata: niente scorrimento laterale, bersagli grandi, contrasto, nomi per i lettori di schermo.
const REGOLE = `(()=>{const g=[];const L=LARGHEZZA;
if(document.documentElement.scrollWidth>L)g.push('scorre di lato: '+document.documentElement.scrollWidth+' > '+L+' '+[...document.querySelectorAll('#app *')].filter(e=>e.getBoundingClientRect().right>L+1&&!e.closest('svg')).slice(0,3).map(e=>e.tagName+'.'+e.className));
const vis=e=>{const r=e.getBoundingClientRect();return r.width&&r.height&&getComputedStyle(e).visibility!='hidden'&&!e.closest('.solo-voce,.salta,svg')};
const c=document.createElement('canvas').getContext('2d',{willReadFrequently:true});
const rgb=s=>{c.clearRect(0,0,1,1);c.fillStyle=s;c.fillRect(0,0,1,1);const d=c.getImageData(0,0,1,1).data;return[d[0],d[1],d[2],d[3]/255]};
const lum=a=>{const[r,v,b]=a.map(x=>(x/=255)<=.04045?x/12.92:((x+.055)/1.055)**2.4);return .2126*r+.7152*v+.0722*b};
const sfondo=e=>{for(;e;e=e.parentElement){const x=rgb(getComputedStyle(e).backgroundColor);if(x[3]>.9)return x}return rgb(getComputedStyle(document.body).backgroundColor)};
for(const e of document.querySelectorAll('body *')){if(!vis(e)||e.closest(':disabled')||![...e.childNodes].some(x=>x.nodeType==3&&x.data.trim()))continue;
const a=lum(rgb(getComputedStyle(e).color)),b=lum(sfondo(e)),k=(Math.max(a,b)+.05)/(Math.min(a,b)+.05);if(k<4.5)g.push('contrasto '+k.toFixed(2)+' «'+e.textContent.trim().slice(0,30)+'»')}
for(const e of document.querySelectorAll('button,a,input,select,textarea,summary')){if(!vis(e))continue;const r=e.getBoundingClientRect();
if(r.height<24||r.width<24)g.push('piccolo: '+e.outerHTML.slice(0,70));
if(!(e.innerText?.trim()||e.getAttribute('aria-label')||e.labels?.length))g.push('senza nome: '+e.outerHTML.slice(0,70))}
const id=[...document.querySelectorAll('[id]')].map(e=>e.id);id.filter((x,i)=>id.indexOf(x)!=i).forEach(x=>g.push('id doppio '+x));
for(const e of document.querySelectorAll('[style]'))if(e.getAttribute('style')&&!e.style.length)g.push('stile bloccato');
return g})()`;
async function regole(nome) {
  fatte++;
  const g = await js(REGOLE.replaceAll('LARGHEZZA', largo));
  if (g.length) { falliti.push(nome); console.log('NO  ' + nome + '\n    ' + [...new Set(g)].join('\n    ')); }
}

async function percorsi() {
  await misura(390, 844);
  await media('light', false);
  await apri('nuova', '', false);
  await prova('guida: nome del prodotto e microfoni nel disegno', `${testo('Prima configurazione di H-Buddy, passo 1 di 3')}&&document.querySelectorAll('.s-mic').length===4`);
  await premi('Avanti');
  await prova('guida: chiede la rete', testo('Scegli una rete qui sopra'));
  await finche('document.querySelector("[data-ssid]")');
  await prova('guida: reti doppie unite', 'document.querySelectorAll("[data-ssid]").length===4');
  await js('document.querySelector("[data-ssid=\\"Casa Rossi\\"]").click()');
  await prova('guida: fuoco sulla password', 'document.activeElement.id==="g-wifi"');
  await scrivi('#g-wifi', 'sbagliata');
  await premi('Avanti'); await scrivi('#g-nome', 'Cucina'); await premi('Avanti'); await scrivi('#g-chiave', 'corta'); await premi('Collega');
  await prova('guida: password corta', testo('Usa almeno 8 caratteri'));
  await scrivi('#g-chiave', 'prova1234'); await premi('Collega');
  await prova('guida: Wi-Fi sbagliato torna al campo', `${testo('La password del Wi-Fi non è giusta')}&&document.activeElement.id==="g-wifi"`, 9000);
  await scrivi('#g-wifi', 'giusta-giusta'); await premi('Avanti'); await premi('Avanti'); await premi('Collega');
  await prova('guida: in rete con indirizzo', `${testo('Cucina è in rete')}&&${testo('h-buddy-3f8c.local')}`, 9000);
  await premi('Mostra il codice');
  await prova('guida: senza indirizzo niente codice', testo('Scrivi l’indirizzo di Home Assistant'));
  await scrivi('#g-ha', 'casa'); await premi('Mostra il codice');
  await prova('guida: indirizzo sbagliato', testo('Scrivi un indirizzo come'));
  await scrivi('#g-ha', 'https://casa.example.org'); await premi('Mostra il codice');
  await prova('abbinamento: codice', testo('482 615'));
  await regole('abbinamento'); await scatta('codice');
  await finto('azione=abbina');
  await prova('abbinamento: finisce da solo', 'document.querySelector(".pezzo")', 9000);

  await apri('casa', '', false);
  await finto('scena=casa'); await finto('azione=scadi');
  await cdp('Page.reload'); await finche('document.querySelector("#chiave")');
  await scrivi('#chiave', 'no'); await premi('Entra');
  await prova('accesso: tentativi rimasti', testo('Restano 4 tentativi'));
  for (let i = 0; i < 4; i++) { await dormi(150); await premi('Entra'); }
  await prova('accesso: attesa', testo('Riprova tra'));
  await finche('!document.querySelector("form button.pieno").disabled', 8000);

  await apri('casa');
  await scrivi('#domanda', 'Quanta energia ho usato ieri?'); await premi('Chiedi');
  await prova('domanda: luce viola', 'document.documentElement.dataset.stato==="pensa"');
  await prova('domanda: risposta', testo('11,4 kWh')); await scatta('risposta');
  await premi('Ferma');
  await prova('ferma', 'document.documentElement.dataset.stato==="riposo"');
  await dormi(2600); await scrivi('#domanda', 'dammi un errore'); await premi('Chiedi');
  await prova('domanda: errore', testo('non riesce a rispondere'));
  await js('{const v=document.querySelector("#vol");v.value=70;v.dispatchEvent(new Event("input"))}');
  await dormi(500);
  await prova('volume arrivato', 'fetch("/api/stato").then(r=>r.json()).then(s=>s.audio.volume===70)');

  await premi('MQTT');
  await prova('fuoco sul titolo', 'document.activeElement.tagName==="H2"');
  await js('document.querySelector("#mqtt-attivo").click()');
  await scrivi('#mqtt-indirizzo', 'sbagliato'); await scatta('modifiche', false); await regole('modifiche'); await premi('Salva');
  await prova('errore sul campo giusto', `${testo('non è scritto bene')}&&document.activeElement.id==="mqtt-indirizzo"`);
  await premi('Torna all');
  await prova('avviso modifiche non salvate', testo('Salvare le modifiche?')); await regole('finestra'); await premi('Resta qui');
  await prova('resta sulla pagina', 'location.hash==="#/mqtt"&&document.querySelector("#mqtt-indirizzo").value==="sbagliato"');
  await finto('azione=scadi'); await scrivi('#mqtt-indirizzo', '192.168.1.10'); await premi('Salva');
  await prova('sessione scaduta: finestra', testo('Rientra')); await scatta('scaduta', false);
  await js('document.querySelector("dialog #chiave").focus()'); await scrivi('dialog #chiave', 'prova1234'); await premi('Entra');
  await prova('sessione scaduta: salva lo stesso', `${testo('Salvato.')}&&document.querySelector('.salva').hidden`);
  await premi('Torna all');
  await prova('ritorno: fuoco sulla riga', 'document.activeElement.getAttribute("href")==="#/mqtt"');

  await premi('Nome e password'); await scrivi('#accesso-password', 'nuovissima'); await premi('Salva');
  await prova('password: chiede quella di adesso', testo('Scrivi la password che usi adesso')); await premi('Annulla');
  await premi('Torna all'); await premi('Wi-Fi'); await premi('Scegli un’altra rete'); await finche('document.querySelector("[data-ssid]")');
  await js('document.querySelector("[data-ssid=Ospiti]").click()');
  await prova('rete aperta senza password', 'document.querySelector("#rete-password").placeholder==="Non serve"'); await premi('Annulla');

  await finto('azione=sparisci');
  await prova('irraggiungibile', testo('Non raggiungo H-Buddy'), 20000); await regole('irraggiungibile'); await scatta('lontano');
  await finto('azione=torna');
  await prova('torna da solo', `!${testo('Non raggiungo H-Buddy')}`, 8000);
  await premi('Torna all'); await premi('Stato e riavvio'); await prova('registro', testo('Il microfono 4 non risponde'));
  await premi('Riavvia'); await premi('Riavvia');
  await prova('riavvio in corso', testo('Si sta riavviando')); await scatta('riavvio');
  await prova('riavvio: chiede la password', testo('è ripartito'), 15000);
  await scrivi('dialog #chiave', 'prova1234'); await premi('Entra');
  await prova('riavvio: torna alla pagina', testo('L’hai riavviato tu'), 8000);

  await premi('Torna all'); await premi('Aggiornamento');
  const { root } = await cdp('DOM.getDocument');
  const carica = async (nome, dati, dove = '#file') => {
    writeFileSync(join(tmp, nome), dati);
    const { nodeId } = await cdp('DOM.querySelector', { nodeId: root.nodeId, selector: dove });
    const nodo = nodeId || (await cdp('DOM.querySelector', { nodeId: (await cdp('DOM.getDocument')).root.nodeId, selector: dove })).nodeId;
    await cdp('DOM.setFileInputFiles', { nodeId: nodo, files: [join(tmp, nome)] });
  };
  await carica('foto.bin', 'ciao'); await prova('aggiornamento: file sbagliato', testo('non è un aggiornamento'));
  await carica('corto.bin', Buffer.from([0xe9, 1, 2])); await premi('Installa'); await prova('aggiornamento: rifiutato dalla scheda', testo('rovinato o incompleto'));
  await carica('buono.bin', Buffer.concat([Buffer.from([0xe9]), Buffer.alloc(1500000)]));
  await cdp('Network.emulateNetworkConditions', { offline: false, latency: 5, downloadThroughput: 1e7, uploadThroughput: 6e5 });
  await premi('Installa'); await prova('aggiornamento: avanzamento', '+document.querySelector("progress")?.value>15&&+document.querySelector("progress").value<100'); await scatta('avanzamento'); await regole('avanzamento');
  await prova('aggiornamento: installo', testo('Installo l’aggiornamento'), 9000);
  await cdp('Network.emulateNetworkConditions', { offline: false, latency: 0, downloadThroughput: -1, uploadThroughput: -1 });
  await finche('document.querySelector("dialog #chiave")', 15000); await scrivi('dialog #chiave', 'prova1234'); await premi('Entra');
  await prova('aggiornamento: versione nuova', testo('Ora ha la versione 1.1.0'), 8000);
  await premi('Torna all'); await premi('Stato e riavvio'); await premi('Cancella tutto'); await scrivi('#chiave-r', 'no'); await premi('Cancella tutto');
  await prova('ripristino: password sbagliata', testo('La password non è giusta')); await scrivi('#chiave-r', 'prova1234');
  await premi('Cancella tutto'); await prova('ripristino: istruzioni', testo('Torna come nuovo'));

  await apri('casa');
  await prova('musica: niente riquadro senza musica', '!document.querySelector(".suona")&&!document.querySelector("a[href=\\"#/bluetooth\\"]")');
  await apri('musica');
  await premi('Pausa'); await prova('musica: in pausa', testo('In pausa')); await premi('Riprendi');
  await finche('[...document.querySelectorAll("button")].some(b=>b.innerText==="Pausa")');
  await scrivi('#domanda', 'Piove domani?'); await premi('Chiedi');
  await prova('musica: abbassata', testo('Abbassata mentre parli'), 1400); await prova('musica: risale alla fine', `!${testo('Abbassata')}`, 9000);
  await premi('Ferma la musica'); await prova('musica: riquadro sparisce', '!document.querySelector(".suona")');
  await apri('bluetooth_vuoto', 'bluetooth'); await premi('Cerca'); await finche(testo('TV camera')); await regole('bluetooth: elenco'); await scatta('bluetooth-elenco');
  await premi('TV camera'); await prova('bluetooth: rifiutato', testo('ha rifiutato'));
  await premi('Cerca'); await premi('Cassa del salotto'); await prova('bluetooth: collegato', testo('Collegato a «Cassa del salotto»'));
  await premi('Dimentica'); await premi('Dimentica'); await prova('bluetooth: dimenticato', testo('mettilo in attesa di abbinamento'));

  await apri('ascolto');
  await prova('quattro microfoni: nomi e disegno', `[...document.querySelectorAll('.livello')].map(e=>e.innerText.trim()).join()==='Sinistra,Destra,Davanti,Dietro'&&document.querySelectorAll('.livello').length===4&&document.querySelectorAll('.s-mic').length===4&&[...document.querySelectorAll('.s-mic')].every(m=>m.getBoundingClientRect().width>0)`);
  await prova('quattro microfoni: davanti a sinistra', testo('La voce arriva da davanti a sinistra.'));
  await apri('dietro');
  await prova('direzione: dietro', testo('La voce arriva da dietro.'));
  const giri = await js(`new Promise(r=>{const v=[];const t=setInterval(()=>{v.push(parseFloat(document.querySelector('.s-gira').style.transform.slice(7)));if(v.length>30){clearInterval(t);r(Math.max(...v.slice(1).map((x,i)=>Math.abs(x-v[i]))))}},100)})`);
  await prova('direzione: niente giro completo passando da dietro', `${giri}<20`);
  await apri('due_microfoni');
  await prova('due microfoni: nomi, disegno, solo il lato', `document.querySelectorAll('.livello').length===2&&${testo('La voce arriva da sinistra.')}&&document.querySelectorAll('.s-mic').length===2`);
  await premi('Parola di attivazione'); await prova('interrompere: nascosta se la scheda non la manda', `!${testo('Posso interromperti')}`);
  await apri('microfono_guasto'); await prova('microfono guasto', `${testo('non risponde')}&&document.querySelectorAll('.s-mic.guasto').length===1`);
  await apri('casa', 'parola'); await js('document.querySelector("#audio-interrompibile").click()'); await premi('Salva');
  await prova('interrompere: si salva', 'fetch("/api/config").then(r=>r.json()).then(c=>c.audio.interrompibile===false)');

  await apri('due_microfoni', 'aggiorna'); await prova('modelli: nascosti se la scheda non li ha', `!${testo('Modelli vocali')}`);
  await apri('casa', 'aggiorna');
  await carica('programma.bin', Buffer.from([0xe9, 1, 2]), '#file-modelli'); await prova('modelli: file sbagliato', testo('non contiene modelli vocali'));
  await carica('corti.bin', Buffer.from([2, 0, 0, 0, 65]), '#file-modelli'); await premi('Installa'); await prova('modelli: rifiutati dalla scheda', testo('grandezza sbagliata'));
  await carica('srmodels.bin', Buffer.concat([Buffer.from([2, 0, 0, 0, 65]), Buffer.alloc(900000)]), '#file-modelli'); await regole('modelli: conferma'); await scatta('modelli');
  await premi('Installa'); await prova('modelli: riparte', testo('Installo l’aggiornamento'));
  await finche('document.querySelector("dialog #chiave")', 15000); await scrivi('dialog #chiave', 'prova1234'); await premi('Entra');
  await prova('modelli: finito', testo('Aggiornamento finito'), 8000);

  await apri('ascolto', 'suono'); await js('{const s=document.querySelector("#audio-microfoni_usati");s.selectedIndex=1;s.dispatchEvent(new Event("change"))}'); await premi('Salva');
  await prova('microfoni usati: si salva come numero', 'fetch("/api/config").then(r=>r.json()).then(c=>c.audio.microfoni_usati===3)'); await premi('Torna all');
  await prova('microfoni usati: uno a riposo', `${testo('a riposo')}&&document.querySelectorAll('.s-mic.fermo').length===1`); await regole('microfoni usati'); await scatta('usati');
  await apri('casa', 'assistente'); await prova('assistente: identità', `${testo('a0:b1:c2:d3:3f:8c')}&&${testo('H-Buddy')}`);
  await prova('nome: quello scelto viene prima', 'document.title==="Cucina (H-Buddy)"&&document.querySelector("h1").innerText==="Cucina"');
  await prova('assistente: voci del menu di Home Assistant', testo('«Permessi di un H-Buddy»'));
  await apri('senza_indirizzo'); await prova('senza indirizzo: lo dice', `${testo('L’assistente non è configurato')}&&${testo('Non configurato')}`);
  await apri('senza_indirizzo', 'assistente'); await prova('senza indirizzo: niente codice', `${testo('Non configurato. Scrivi')}&&!${testo('Mostra il codice')}`);
  await scrivi('#assistente-indirizzo', 'https://casa.example.org'); await premi('Salva');
  await prova('senza indirizzo: dopo il salvataggio offre il codice', testo('Mostra il codice'));
  await scrivi('#assistente-indirizzo', ''); await premi('Salva');
  await prova('indirizzo: si può togliere', testo('Non configurato. Scrivi'));
  await apri('predefinito'); await prova('nome: predefinito non ripetuto', 'document.title==="H-Buddy"');
  await prova('nome vecchio sparito', '!/\\baltoparlante\\b/i.test(document.body.innerText)');

  const grande = (t, spento = false) => `(b=>b.innerText===${JSON.stringify(t)}&&b.disabled===${spento})(document.querySelector('.parla'))`;
  await apri('casa');
  await prova('parla: dice chi ascolta', `${grande('Parla')}&&${testo('Ascoltano i microfoni di H-Buddy, non quelli di questo dispositivo.')}`);
  await premi('Parla'); await prova('parla: diventa Annulla', `${grande('Annulla')}&&document.documentElement.dataset.stato==='ascolto'`); await regole('parla: ascolta'); await scatta('parla');
  await prova('parla: il fuoco resta sul pulsante', 'document.activeElement.className==="parla"');
  await premi('Annulla'); await prova('parla: annullato', grande('Parla'));
  await finto('scena=parla'); await prova('parla: Ferma, un pulsante solo', `${grande('Ferma')}&&[...document.querySelectorAll('button')].filter(b=>b.innerText.startsWith('Ferma')).length===1`, 7000);
  await premi('Ferma'); await prova('parla: fermato', grande('Parla'));
  await finto('azione=muto'); await prova('muto dal tasto vero: si vede subito', `${grande('Parla', true)}&&${testo('Riaccendi i microfoni')}`, 1500);
  await apri('casa'); await finto('azione=rotto'); await premi('Spegni i microfoni');
  await prova('muto non riuscito: non dice spenti', `${testo('Non sono riuscito a spegnere')}&&${testo('Spegni i microfoni')}&&!${testo('Microfoni spenti')}`);
  await apri('casa'); await premi('Spegni i microfoni');
  await prova('muto: si vede dappertutto', `${grande('Parla', true)}&&${testo('Per parlare riaccendili')}&&${testo('Riaccendi i microfoni')}&&document.documentElement.dataset.stato==='muto'&&document.querySelectorAll('.s-mic.fermo').length===4&&!document.querySelector('.livello')`);
  await prova('muto: il fuoco resta sul pulsante', 'document.activeElement.innerText==="Riaccendi i microfoni"', 3000); await dormi(250); await regole('muto'); await scatta('muto'); // il colore del pulsante cambia in 150 ms
  await premi('Riaccendi i microfoni'); await prova('muto: tolto', `${grande('Parla')}&&document.querySelectorAll('.livello').length===4&&document.querySelectorAll('.s-mic.fermo').length===0`);
  await apri('muto'); await prova('muto: microfoni fermi non sembrano guasti', `!${testo('Non sento nessun microfono')}&&!document.querySelector('.s-mic.guasto')`);
  await premi('Tasto'); await prova('tasto: tre durate', `${testo('Un tocco')}&&${testo('3 secondi')}&&${testo('10 secondi')}`);
  await apri('senza_microfoni'); await prova('parla: spento senza microfoni', `${grande('Parla', true)}&&${testo('I microfoni non sono collegati')}`);
  await apri('musica_ascolto'); await prova('parla: con la musica resta distinto', `${grande('Annulla')}&&${testo('Ferma la musica')}&&!${testo('Ferma la risposta')}`);

  // Tastiera: dal primo Tab si arriva al contenuto e i pulsanti rispondono a Invio.
  await apri('casa'); await apri('casa'); // la seconda volta senza passare dall'accesso, che sposta il fuoco
  const premiTasto = async (key, code) => { for (const type of ['keyDown', 'keyUp']) await cdp('Input.dispatchKeyEvent', { type, key, code: key, windowsVirtualKeyCode: code, text: type === 'keyDown' && code === 13 ? '\r' : undefined }); };
  await premiTasto('Tab', 9);
  await prova('tastiera: salta al contenuto', 'document.activeElement.className==="salta"&&document.activeElement.getBoundingClientRect().top>=0');
  await media('light', true); await finto('scena=pensa'); await dormi(300);
  await prova('movimento ridotto', 'getComputedStyle(document.querySelector(".s-luce")).animationName==="none"');
  await apri('casa', 'stato');
}

async function schermate() {
  const pagine = [['casa', ''], ['ascolto', ''], ['pensa', ''], ['parla', ''], ['muto', ''], ['senza_rete', ''], ['errore', ''], ['senza_microfoni', ''], ['microfono_guasto', ''], ['due_microfoni', ''], ['dietro', ''], ['voce_ridotta', ''], ['affanno', ''], ['affanno', 'suono'], ['affanno', 'stato'], ['predefinito', ''], ['non_abbinato', ''], ['non_collegato', ''],
    ...['suono', 'parola', 'luce', 'tasto', 'wifi', 'assistente', 'mqtt', 'nome', 'aggiorna', 'stato'].map((p) => ['casa', p]), ['errore', 'stato'], ['annullato', 'aggiorna'], ['musica', ''], ['musica_ascolto', ''], ['bluetooth', ''], ['bluetooth', 'suono'], ['bluetooth', 'bluetooth'], ['bluetooth_vuoto', 'bluetooth'], ['non_abbinato', 'assistente'], ['senza_indirizzo', ''], ['senza_indirizzo', 'assistente']];
  for (const tema of solo === 'grande' ? [] : ['light', 'dark']) {
    for (const [l, a] of [[320, 640], [390, 844], [768, 1024], [1280, 860]]) {
      await misura(l, a);
      await media(tema, true);
      for (const [scena, dove] of pagine) {
        await apri(scena, dove);
        if (scena === 'ascolto') await dormi(300);
        const nome = `${tema}-${l}-${scena}${dove && '-' + dove}`;
        await regole(nome);
        await scatta(nome);
      }
      await finto('azione=scadi'); await apri('casa', '', false); await regole(`${tema}-${l}-accesso`); await scatta(`${tema}-${l}-accesso`);
      await apri('nuova', '', false); await finche('document.querySelector("[data-ssid]")'); await regole(`${tema}-${l}-guida`); await scatta(`${tema}-${l}-guida`);
    }
  }
  // Testo al 200% su 320 px.
  await misura(320, 640); await media('light', true);
  for (const [scena, dove] of pagine) {
    await apri(scena, dove);
    await js('{const r=[...document.styleSheets][0];r.insertRule("html{font-size:200%!important}",r.cssRules.length)}');
    await dormi(80); await regole(`grande-${scena}-${dove}`); await scatta(`grande-${scena}${dove && '-' + dove}`);
  }
}

let esito = 1;
try {
  await collega();
  if (!solo || solo === 'percorsi') await percorsi();
  if (solo !== 'percorsi') await schermate();
  if (guai.length) console.log('ERRORI IN CONSOLE\n' + [...new Set(guai)].join('\n'));
  console.log(`${fatte} prove, ${falliti.length} fallite, ${guai.length} errori in console`);
  esito = falliti.length || guai.length ? 1 : 0;
} catch (e) { console.log(e.message, guai); if (foto) await scatta('_guasto').catch(() => {}); } finally {
  ws?.close(); server.kill(); chrome.kill();
  await dormi(800);
  rmSync(tmp, { recursive: true, force: true, maxRetries: 5, retryDelay: 300 });
}
process.exit(esito);
