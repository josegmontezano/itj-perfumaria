(() => {
  const pref = 'itj-statistics-v1',
    identity = 'itj-statistics-id',
    sess = 'itj-statistics-session';
  const get = (k) => {
      try {
        return localStorage.getItem(k);
      } catch {
        return null;
      }
    },
    set = (k, v) => {
      try {
        localStorage.setItem(k, v);
      } catch {}
    },
    del = (k) => {
      try {
        localStorage.removeItem(k);
      } catch {}
    };
  let sent = false;
  const uuid = () => crypto.randomUUID();
  async function track() {
    if (sent || get(pref) !== 'yes' || document.visibilityState === 'hidden' || !crypto.randomUUID) return;
    let v = get(identity);
    if (!v) {
      v = uuid();
      set(identity, v);
    }
    let s;
    try {
      s = JSON.parse(get(sess) || 'null');
    } catch {}
    if (!s || Date.now() - s.last > 1800000) s = { id: uuid(), last: Date.now() };
    s.last = Date.now();
    set(sess, JSON.stringify(s));
    sent = true;
    try {
      const r = await fetch('/api/visit.php', {
        method: 'POST',
        credentials: 'same-origin',
        keepalive: true,
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ consent: true, visitor: v, session: s.id, event: uuid() }),
      });
      if (!r.ok) sent = false;
    } catch {
      sent = false;
    }
  }
  function preferences() {
    let existing = document.getElementById('trafficConsent');
    if (existing) {
      existing.scrollIntoView({ block: 'nearest' });
      return;
    }
    const box = document.createElement('section');
    box.id = 'trafficConsent';
    box.className = 'traffic-consent wrap';
    box.innerHTML =
      '<strong>Privacidade e estatísticas</strong><p>Com sua autorização, usamos um identificador aleatório no navegador para medir visitas e localização aproximada (cidade, estado e país). Não gravamos seu IP completo nem usamos GPS no banco de estatísticas. Você pode recusar sem prejudicar sua compra ou retirar a autorização no rodapé. A estimativa é feita no servidor da loja com a base <a href="https://db-ip.com/" target="_blank" rel="noopener noreferrer"><u>DB-IP</u></a>.</p><div class="traffic-choice"><button type="button" class="secondary" id="trafficNo">Não permitir</button><button type="button" class="btn" id="trafficYes">Permitir estatísticas</button></div><p id="trafficConsentMsg" role="status"></p>';
    const target = document.querySelector('#catalogo') || document.querySelector('main');
    target.before(box);
    box.querySelector('#trafficYes').onclick = () => {
      set(pref, 'yes');
      box.remove();
      track();
    };
    box.querySelector('#trafficNo').onclick = async () => {
      set(pref, 'no');
      const v = get(identity);
      if (v) {
        try {
          const r = await fetch('/api/visit.php', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ visitor: v, action: 'revoke' }),
          });
          if (!r.ok) throw Error();
        } catch {
          box.querySelector('#trafficConsentMsg').textContent =
            'Coleta desativada. Não foi possível apagar os registros anteriores; tente novamente.';
          return;
        }
      }
      del(identity);
      del(sess);
      sent = false;
      box.remove();
    };
  }
  document.getElementById('trafficPrefs')?.addEventListener('click', preferences);
  if (get(pref) === 'yes') track();
  else if (get(pref) !== 'no') preferences();
  document.addEventListener('visibilitychange', () => {
    if (document.visibilityState === 'visible') track();
  });
})();
