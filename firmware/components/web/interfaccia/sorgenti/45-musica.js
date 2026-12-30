// Musica: il riquadro c'è solo mentre suona qualcosa. Bluetooth: solo se la scheda dice di averlo.
const musica = () => { const m = S.stato?.musica; return m && ['carica', 'suona', 'pausa'].includes(m.stato) ? m : null; };

// Contiene sempre il volume; quando c'è musica gli mette sopra titolo e comandi.
function riquadroMusica(volume) {
  const testa = h('div.brano'), e = h('section.lettore', testa, volume);
  let prima = null;
  return segui('stato', e, () => {
    const m = S.lontano ? null : musica();
    const ora = m && JSON.stringify([m.stato, m.titolo, m.artista, m.uscita, m.abbassata]);
    if (prima === ora) return;
    prima = ora;
    e.classList.toggle('suona', !!m);
    m ? e.setAttribute('aria-label', 'Musica') : e.removeAttribute('aria-label');
    testa.hidden = !m;
    if (!m) return svuota(testa);
    const fuoco = testa.contains(document.activeElement) && document.activeElement.dataset.cosa;
    const fai = async (ev) => {
      ev.currentTarget.disabled = true;
      await comando({ azione: ev.currentTarget.dataset.cosa });
      prima = '';
      await leggiStato();
    };
    const bluetooth = m.uscita === 'bluetooth' && `Su ${S.stato.bluetooth?.nome || 'Bluetooth'}`;
    svuota(testa, h('h3', m.titolo || 'Musica'), m.artista && h('p', m.artista),
      h('p.tenue', { role: 'status' }, m.abbassata ? h('span.bassa', 'Abbassata mentre parli') : [{ carica: 'Sta per partire', suona: '', pausa: 'In pausa' }[m.stato], bluetooth].filter(Boolean).join('. ')),
      h('div.fila', m.stato === 'pausa' ? tasto('Riprendi', fai, '.pieno', { 'data-cosa': 'musica_riprendi' }) : tasto('Pausa', fai, '.pieno', { 'data-cosa': 'musica_pausa', disabled: m.stato === 'carica' }),
        tasto('Ferma la musica', fai, '', { 'data-cosa': 'musica_ferma' })));
    if (fuoco) ($(`[data-cosa=${fuoco}]`, testa) || $('.pieno', testa)).focus();
  });
}

function paginaBluetooth() {
  const e = h('div.pila');
  const b = () => S.stato.bluetooth;
  const stacca = async () => {
    if (!(await conferma(`Dimenticare «${b().nome}»?`, 'La musica torna sulle casse di H-Buddy. Per usare ancora quell’altoparlante esterno dovrai abbinarlo di nuovo.', 'Dimentica', '.pieno.male'))) return;
    try { await api('bluetooth', { metodo: 'DELETE' }); await Promise.all([leggiStato(), leggiConf()]); mostra(); avviso('Dimenticato.'); } catch (g) { avviso(g.message); }
  };
  async function abbinaA(x) {
    svuota(e, h('p', { role: 'status' }, `Mi collego a «${x.nome}»…`));
    try {
      await api('bluetooth', { metodo: 'POST', corpo: { id: x.id } });
      for (let i = 0; i < 15 && e.isConnected; i++) {
        await attendi(1500);
        await leggiStato();
        if (b().collegato) { await leggiConf(); mostra(); return avviso(`Collegato a «${b().nome}».`); }
        if (b().errore) break;
      }
      if (e.isConnected) pronto(b().errore || 'Non sono riuscito a collegarmi. Controlla che sia acceso, vicino e in attesa di abbinamento.');
    } catch (g) { pronto(g.message); }
  }
  async function cerca() {
    svuota(e, h('p', { role: 'status' }, 'Cerco qui intorno…'));
    let r;
    try {
      for (let i = 0; i < 15 && e.isConnected; i++) {
        r = await api('bluetooth');
        if (!r.in_corso) break;
        await attendi(1500);
      }
    } catch (g) { return pronto(g.message); }
    if (!r.dispositivi?.length) return pronto('Non ho trovato niente. Controlla che sia acceso, vicino e in attesa di abbinamento.');
    svuota(e, h('p', 'Scegli quello giusto.'), h('div.reti', r.dispositivi.map((x) => {
      const [n, voce] = segnale(x.rssi);
      return h('button', { type: 'button', onclick: () => abbinaA(x) }, h('span.tacche', { 'aria-hidden': 'true' }, [1, 2, 3, 4].map((i) => h(i <= n ? 'i.si' : 'i'))),
        h('strong', x.nome || 'Senza nome'), h('span'), h('small', 'Segnale ' + voce));
    })), tasto('Cerca di nuovo', cerca));
  }
  const pronto = (guaio) => svuota(e, guaio && nota('avviso', guaio), h('p', 'Accendi l’altoparlante esterno e mettilo in attesa di abbinamento. Di solito si tiene premuto il suo tasto Bluetooth.'), tasto('Cerca', cerca, '.pieno'));
  pronto();
  const s = b();
  return pagina('Bluetooth', 'Manda la musica a un altoparlante esterno. Le risposte dell’assistente restano su H-Buddy.', s.nome
    ? [s.collegato ? nota('bene', `Collegato a «${s.nome}».`) : nota('avviso', `«${s.nome}» non è collegato. Accendilo e avvicinalo: riprovo da solo.`),
      s.collegato && s.ritardo_ms > 0 && h('p.tenue', `Il suono arriva con ${numero(s.ritardo_ms / 1000, 1)} secondi di ritardo.`), campi([USCITA]), tasto('Dimentica', stacca, '.male')]
    : e);
}
const USCITA = ['audio.uscita_musica', 'scelta', { etichetta: 'Dove suona la musica', voci: { casse: 'Su H-Buddy', bluetooth: 'Sull’altoparlante Bluetooth' } }];
const conBluetooth = () => !!S.stato?.bluetooth?.disponibile;
