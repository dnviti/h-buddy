// Accesso: la stessa scheda serve all'ingresso e quando la sessione scade.
function campoPassword(id, etichetta, attr = {}, aiuto) {
  const i = h('input', { id, type: 'password', autocomplete: 'current-password', autocapitalize: 'off', spellcheck: 'false', 'aria-describedby': id + '-a ' + id + '-e', ...attr });
  const b = tasto('Mostra', () => {
    const vede = i.type === 'password';
    i.type = vede ? 'text' : 'password';
    b.textContent = vede ? 'Nascondi' : 'Mostra';
    b.setAttribute('aria-label', (vede ? 'Nascondi' : 'Mostra') + ' la password');
  }, '', { 'aria-label': 'Mostra la password' });
  return campo(id, etichetta, h('div.con-tasto', i, b), aiuto);
}
const campo = (id, etichetta, dentro, aiuto) => h('div.campo', { 'data-campo': id },
  h('label', { for: id }, etichetta), dentro, aiuto && h('small', { id: id + '-a' }, aiuto), h('p.sbaglio', { id: id + '-e', hidden: true }));

// Scrive (o toglie) l'errore sotto il campo giusto.
function sbaglio(da, id, testo) {
  const c = [...da.querySelectorAll('[data-campo]')].find((x) => x.dataset.campo === id);
  if (!c) return null;
  const p = $('.sbaglio', c), i = $('input,select,textarea', c);
  p.textContent = testo || '';
  p.hidden = !testo;
  c.classList.toggle('errato', !!testo);
  testo ? i.setAttribute('aria-invalid', 'true') : i.removeAttribute('aria-invalid');
  return i;
}

function moduloAccesso(entrato) {
  const c = campoPassword('chiave', 'Password della pagina', { required: true });
  const b = h('button.tasto.pieno', 'Entra');
  const f = h('form.pila', {
    novalidate: true,
    onsubmit: async (e) => {
      e.preventDefault();
      if (b.disabled) return;
      const i = $('input', f);
      if (!i.value) return sbaglio(f, 'chiave', 'Scrivi la password.').focus();
      b.disabled = true;
      try {
        S.csrf = (await api('accesso', { metodo: 'POST', corpo: { password: i.value } })).csrf;
        b.disabled = false;
        return entrato();
      } catch (g) {
        const d = g.dati || {};
        if (d.attesa_s) {
          for (let s = d.attesa_s; s > 0 && f.isConnected; s--) {
            if (s === d.attesa_s) sbaglio(f, 'chiave', `Troppi tentativi. Aspetta ${s} secondi e riprova.`);
            b.textContent = `Riprova tra ${s} s`;
            await attendi(1000);
          }
          b.textContent = 'Entra';
          sbaglio(f, 'chiave', '');
        } else if (g.http === 401) {
          const n = d.tentativi_rimasti;
          sbaglio(f, 'chiave', 'La password non è giusta.' + (n ? ` ${n === 1 ? 'Resta un tentativo' : `Restano ${n} tentativi`}.` : ''));
        } else sbaglio(f, 'chiave', g.message);
        b.disabled = false;
        i.focus();
        i.select();
      }
    },
  }, c, b, h('details', h('summary', 'Non la ricordi?'),
    h('p.tenue', 'Tieni premuto il tasto su H-Buddy per 10 secondi: torna come nuovo e scegli una password nuova. Se quella funzione è spenta, serve il cavo.')));
  return f;
}

let rientro = null;
function rientra(testo = 'Per sicurezza la pagina si è chiusa da sola. Le modifiche che stavi facendo sono ancora qui.') {
  return rientro ||= new Promise((fatto) => {
    const d = h('dialog', { 'aria-labelledby': 'ra', closedby: 'none', oncancel: (e) => e.preventDefault(), onclose: () => rientro && d.showModal() },
      h('div.pila', h('h2#ra', 'Rientra'), h('p', testo), moduloAccesso(() => {
        rientro = null;
        d.close();
        d.remove();
        riprova = 1000;
        fatto();
        apriVivo();
      })));
    document.body.append(d);
    d.showModal();
  });
}

function paginaAccesso(nome) {
  titolo(nome);
  sola(h('div.titolo', nome && nome !== 'H-Buddy' && h('p.tenue', 'H-Buddy'), h('h1', nome || 'H-Buddy'), h('p.tenue', 'Scrivi la password scelta quando l’hai configurato.')),
    moduloAccesso(entra));
  $('#chiave').focus();
}
