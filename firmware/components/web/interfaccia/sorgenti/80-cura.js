// Aggiornamento, stato di salute, registro, riavvio e ripristino.
const PROGRAMMA = {
  dove: 'aggiorna', id: 'file', buono: (primo) => primo === 0xe9, no: 'non è un aggiornamento per H-Buddy.',
  prima: 'Ci vuole circa un minuto. Non togliere la corrente. Le impostazioni restano.', ferma: true, guasto: 'Continua a funzionare la versione di prima.',
};
// Dei modelli c'è una copia sola: niente pulsante per interrompere, e se l'invio cade va detto che cosa smette di funzionare.
const MODELLI = {
  dove: 'aggiorna/modelli', id: 'file-modelli', buono: (primo) => primo > 0 && primo <= 32, no: 'non contiene modelli vocali.',
  prima: 'Può volerci qualche minuto. Non togliere la corrente e non chiudere la pagina: finché il file non è arrivato tutto, H-Buddy non sente la voce.',
  guasto: 'Finché non carichi un file completo, H-Buddy può non sentire la voce. Questa pagina funziona lo stesso.',
};

function caricatore(cosa) {
  const e = h('div.pila');
  let xhr;
  const scegli = (guaio) => {
    const f = h('input.solo-voce', { id: cosa.id, type: 'file', accept: '.bin', onchange: () => f.files[0] && prepara(f.files[0]) });
    const z = h('label.zona', { for: cosa.id, ondragover: (ev) => { ev.preventDefault(); z.classList.add('sopra'); }, ondragleave: () => z.classList.remove('sopra'),
      ondrop: (ev) => { ev.preventDefault(); z.classList.remove('sopra'); const x = ev.dataTransfer.files[0]; if (x) prepara(x); } },
    f, h('strong', 'Scegli il file'), h('small', 'Oppure trascinalo qui. Finisce con .bin'));
    svuota(e, guaio && h('div', { role: 'alert' }, nota('male', guaio)), z);
  };
  async function prepara(file) {
    const primo = new Uint8Array(await file.slice(0, 1).arrayBuffer())[0];
    if (!/\.bin$/i.test(file.name) || !cosa.buono(primo)) return scegli(`«${file.name}» ${cosa.no}`);
    svuota(e, h('p', h('strong', file.name), h('br'), h('span.tenue', numero(file.size / 1048576, 2) + ' MB')),
      nota('', cosa.prima), h('div.fila', tasto('Installa', () => manda(file), '.pieno'), tasto('Annulla', () => scegli())));
    $('.tasto', e).focus();
  }
  function manda(file) {
    const p = h('progress', { max: '100', 'aria-label': 'Avanzamento' }), t = h('p', { role: 'status' }, 'Invio il file…'), quanto = h('strong', '0%');
    svuota(e, h('div.capi', t, quanto), p, cosa.ferma && tasto('Interrompi', () => xhr.abort()));
    p.value = 0;
    clearTimeout(turno);
    xhr = new XMLHttpRequest();
    xhr.open('POST', '/api/' + cosa.dove);
    xhr.setRequestHeader('X-CSRF', S.csrf);
    xhr.setRequestHeader('Content-Type', 'application/octet-stream');
    xhr.upload.onprogress = (ev) => {
      const v = Math.floor((ev.loaded / ev.total) * 100);
      p.value = v;
      quanto.textContent = v + '%';
      if (v === 100) t.textContent = 'Controllo il file…';
    };
    const fine = (guaio) => { removeEventListener('beforeunload', blocca); xhr = null; giraStato(); if (guaio) scegli(guaio); };
    xhr.onload = () => {
      const vecchia = S.stato.versione;
      if (xhr.status < 300) {
        fine();
        return aspettaRitorno('aggiornamento', () => {
          mostra();
          if (S.stato.aggiornamento.annullato) return;
          avviso(S.stato.versione === vecchia ? 'Aggiornamento finito.' : 'Ora ha la versione ' + S.stato.versione + '.');
        });
      }
      let m;
      try { m = JSON.parse(xhr.responseText).messaggio; } catch { m = ''; }
      if (xhr.status === 401) return rientra().then(() => fine('La sessione era scaduta. Scegli di nuovo il file.'));
      fine(m || 'Il file non è stato accettato. ' + cosa.guasto);
    };
    xhr.onerror = () => fine('L’invio si è interrotto: riprova. ' + cosa.guasto);
    xhr.onabort = () => fine('Hai interrotto l’aggiornamento. ' + cosa.guasto);
    addEventListener('beforeunload', blocca);
    xhr.send(file);
  }
  const blocca = (ev) => ev.preventDefault();
  scegli();
  return e;
}

function paginaAggiorna() {
  const s = S.stato;
  return pagina('Aggiornamento', `Ora ha la versione ${s.versione}.`,
    s.aggiornamento.annullato && nota('avviso', 'L’ultimo aggiornamento non è partito bene. H-Buddy è tornato da solo alla versione di prima.'),
    s.aggiornamento.in_prova && nota('', 'Questa versione è in prova. Se nei primi minuti qualcosa va storto, torna da solo a quella di prima.'), caricatore(PROGRAMMA),
    s.aggiornamento.modelli && [h('hr.cucito'), h('h3', 'Modelli vocali'), h('p.tenue', 'Servono a sentire la voce e a riconoscere la parola. Si aggiornano a parte, solo quando esce un file nuovo.'), caricatore(MODELLI)]);
}

const MOTIVI = {
  accensione: 'È stato acceso', richiesta: 'L’hai riavviato tu', aggiornamento: 'Aggiornamento', blocco: 'Si era bloccato', tensione: 'La corrente è scesa troppo',
  errore: 'Errore del programma', ripristino: 'Ripristino', altro: 'Motivo sconosciuto',
};
function salute(s) {
  const g = [];
  if (s.stato === 'errore') g.push(s.errore || 'H-Buddy segnala un problema. Il registro qui sotto dice quale.');
  if (s.riavvio.motivo === 'tensione') g.push('L’ultima volta è ripartito perché la corrente è scesa. Prova un altro alimentatore o un altro cavo.');
  if (['blocco', 'errore'].includes(s.riavvio.motivo)) g.push('L’ultima volta è ripartito da solo per un errore. Se ricapita, scarica il file di diagnosi.');
  if (s.memoria.libera < 30720 || s.memoria.blocco < 16384) g.push('La memoria è quasi finita. Un riavvio la libera.');
  if (affanno()) g.push(affanno());
  if (s.temperatura_c > 85) g.push('È molto caldo. Lascialo raffreddare e controlla che l’aria passi.');
  if (s.rete.collegata && s.rete.rssi < -76) g.push('Il Wi-Fi arriva molto debole. Avvicinalo al router.');
  return g;
}

function paginaStato() {
  const e = h('div.pila');
  segui('stato', e, () => {
    const s = S.stato, g = salute(s), kb = (n) => numero(n / 1024) + ' kB';
    const cpu = (s.cpu || []).filter((x) => x != null);
    svuota(e, g.length ? nota('avviso', ...g) : nota('bene', 'Tutto a posto.'), h('dl.dati', [
      ['Acceso da', durata(s.acceso_da_s)], ['Ultima partenza', MOTIVI[s.riavvio.motivo] || MOTIVI.altro], ['Partenze in tutto', numero(s.riavvio.numero)],
      ['Ora', s.ora ? new Date(s.ora * 1000).toLocaleString('it-IT', { dateStyle: 'medium', timeStyle: 'short' }) : 'Non ancora a posto'],
      s.temperatura_c != null && ['Temperatura del chip', numero(s.temperatura_c) + ' °C'],
      ['Memoria libera', kb(s.memoria.libera)], ['Memoria libera, minimo', kb(s.memoria.minima)], ['Pezzo di memoria più grande', kb(s.memoria.blocco)],
      cpu.length && ['Lavoro del processore', cpu.map((x) => numero(x) + '%').join(' e ')],
      ['Modello', s.modello], ['Versione', s.versione]].filter(Boolean).map(([a, b]) => h('div', h('dt', a), h('dd', b)))));
  });
  return pagina('Stato e riavvio', '', e, h('hr.cucito'), h('h3', 'Registro'), registro(), h('hr.cucito'), h('h3', 'Riavvio e ripristino'),
    h('p.tenue', 'Riavviare risolve quasi tutto e non cancella niente. Il ripristino lo riporta come nuovo.'),
    h('div.fila', tasto('Riavvia', riavvia, '.pieno'), tasto('Cancella tutto', ripristina, '.male')));
}

function registro() {
  const e = h('div.pila'), qui = h('div.pila');
  let soloGuai = false, righe = [];
  const disegna = () => {
    const viste = righe.filter((r) => !soloGuai || 'EW'.includes(r.livello));
    const l = viste.length ? h('ol.registro', { tabindex: '0', 'aria-label': 'Righe del registro' }, viste.map((r) => h('li.' + r.livello.toLowerCase(),
      `${r.s == null ? '' : numero(r.s, 1) + ' '}${{ E: 'ERRORE ', W: 'Attenzione ' }[r.livello] || ''}${r.modulo ? r.modulo + ': ' : ''}${r.testo}`))) : h('p.tenue', soloGuai ? 'Nessun problema registrato.' : 'Il registro è vuoto.');
    svuota(qui, l);
    l.scrollTop = l.scrollHeight;
  };
  const leggi = async () => { try { righe = (await api('registro')).righe; disegna(); } catch (g) { svuota(qui, nota('male', g.message)); } };
  const scarica = async (ev) => {
    const b = ev.currentTarget;
    b.disabled = true;
    try {
      const r = await api('diagnosi', { attesa: 30000 }), u = URL.createObjectURL(await r.blob());
      const nome = /filename="?([^";]+)/.exec(r.headers.get('Content-Disposition') || '')?.[1] || 'diagnosi.txt';
      h('a', { href: u, download: nome }).click();
      setTimeout(() => URL.revokeObjectURL(u), 10000);
      avviso('File scaricato. Non contiene password.');
    } catch (g) { avviso(g.message); }
    b.disabled = false;
  };
  metti(e, h('div.leva', h('label', { for: 'guai' }, 'Solo i problemi'), h('input#guai', { type: 'checkbox', role: 'switch', onchange: (ev) => { soloGuai = ev.target.checked; disegna(); } })), qui,
    h('div.fila', tasto('Aggiorna il registro', leggi), tasto('Scarica il file di diagnosi', scarica)));
  leggi();
  return e;
}

async function riavvia() {
  if (!(await conferma('Riavviare H-Buddy?', 'Per circa mezzo minuto non risponde. La pagina torna da sola.', 'Riavvia'))) return;
  if (await comando({ azione: 'riavvia' })) aspettaRitorno('riavvio');
}
async function ripristina() {
  const c = campoPassword('chiave-r', 'Password della pagina');
  const d = h('dialog', { 'aria-labelledby': 'cr', onclose: () => d.remove() });
  const f = h('form.pila', { novalidate: true, onsubmit: async (e) => {
    e.preventDefault();
    const i = $('input', c);
    if (!i.value) return sbaglio(f, 'chiave-r', 'Scrivi la password per confermare.').focus();
    try {
      await api('comando', { metodo: 'POST', corpo: { azione: 'ripristina', password: i.value } });
      d.close();
      clearTimeout(turno);
      S.dentro = false;
      chiudiVivo();
      modifiche.clear();
      document.documentElement.dataset.stato = 'configurazione';
      sola(h('div.titolo', h('h1', 'Torna come nuovo')), h('div.pila', h('p', 'Tra circa mezzo minuto l’anello diventa blu. Allora:'),
        h('ol.punti', ['Apri il Wi-Fi del telefono e scegli la rete che comincia con «H-Buddy».', 'La configurazione si apre da sola. Se non succede, scrivi 192.168.4.1 nel browser.'].map((t) => h('li', h('span', t))))));
    } catch (g) { sbaglio(f, 'chiave-r', g.message)?.focus(); }
  } }, h('h2#cr', 'Cancellare tutto?'), h('p', 'Spariscono Wi-Fi, password, impostazioni e collegamento all’assistente. Non si può annullare.'), c,
  h('div.fila', h('button.tasto.pieno.male', 'Cancella tutto'), tasto('Annulla', () => d.close())));
  d.append(f);
  document.body.append(d);
  d.showModal();
}
