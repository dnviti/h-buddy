// Login: the same form is used at the entrance and when the session expires.
function passwordField(id, label, attr = {}, hint) {
  const i = h('input', { id, type: 'password', autocomplete: 'current-password', autocapitalize: 'off', spellcheck: 'false', 'aria-describedby': id + '-a ' + id + '-e', ...attr });
  const b = button('Show', () => {
    const reveal = i.type === 'password';
    i.type = reveal ? 'text' : 'password';
    b.textContent = reveal ? 'Hide' : 'Show';
    b.setAttribute('aria-label', (reveal ? 'Hide' : 'Show') + ' password');
  }, '', { 'aria-label': 'Show password' });
  return field(id, label, h('div.with-button', i, b), hint);
}
const field = (id, label, inner, hint) => h('div.field', { 'data-field': id },
  h('label', { for: id }, label), inner, hint && h('small', { id: id + '-a' }, hint), h('p.field-error', { id: id + '-e', hidden: true }));

// Writes (or removes) the error under the right field.
function fieldError(from, id, text) {
  const c = [...from.querySelectorAll('[data-field]')].find((x) => x.dataset.field === id);
  if (!c) return null;
  const p = $('.field-error', c), i = $('input,select,textarea', c);
  p.textContent = text || '';
  p.hidden = !text;
  c.classList.toggle('invalid', !!text);
  text ? i.setAttribute('aria-invalid', 'true') : i.removeAttribute('aria-invalid');
  return i;
}

function loginForm(entered) {
  const c = passwordField('password', 'Page password', { required: true });
  const b = h('button.btn.filled', 'Log in');
  const f = h('form.stack', {
    novalidate: true,
    onsubmit: async (e) => {
      e.preventDefault();
      if (b.disabled) return;
      const i = $('input', f);
      if (!i.value) return fieldError(f, 'password', 'Enter the password.').focus();
      b.disabled = true;
      try {
        S.csrf = (await api('login', { method: 'POST', body: { password: i.value } })).csrf;
        b.disabled = false;
        return entered();
      } catch (g) {
        const d = g.data || {};
        if (d.wait_s) {
          for (let s = d.wait_s; s > 0 && f.isConnected; s--) {
            if (s === d.wait_s) fieldError(f, 'password', `Too many attempts. Wait ${s} seconds and try again.`);
            b.textContent = `Try again in ${s} s`;
            await wait(1000);
          }
          b.textContent = 'Log in';
          fieldError(f, 'password', '');
        } else if (g.http === 401) {
          const n = d.attempts_left;
          fieldError(f, 'password', 'Wrong password.' + (n ? ` ${n === 1 ? '1 attempt' : `${n} attempts`} left.` : ''));
        } else fieldError(f, 'password', g.message);
        b.disabled = false;
        i.focus();
        i.select();
      }
    },
  }, c, b, h('details', h('summary', 'Forgotten it?'),
    h('p.muted', 'Hold the button on H-Buddy for 10 seconds: it goes back to factory settings and you choose a new password. If that function is off, you need the cable.')));
  return f;
}

let signingIn = null;
function signBackIn(text = 'For safety the page closed itself. The changes you were making are still here.') {
  return signingIn ||= new Promise((done) => {
    const d = h('dialog', { 'aria-labelledby': 'sb', closedby: 'none', oncancel: (e) => e.preventDefault(), onclose: () => signingIn && d.showModal() },
      h('div.stack', h('h2#sb', 'Log in again'), h('p', text), loginForm(() => {
        signingIn = null;
        d.close();
        d.remove();
        backoff = 1000;
        done();
        openLive();
      })));
    document.body.append(d);
    d.showModal();
  });
}

function loginPage(name) {
  setTitle(name);
  solo(h('div.title', name && name !== 'H-Buddy' && h('p.muted', 'H-Buddy'), h('h1', name || 'H-Buddy'), h('p.muted', 'Enter the password you chose when you set it up.')),
    loginForm(enter));
  $('#password').focus();
}
