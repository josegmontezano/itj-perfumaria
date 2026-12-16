(() => {
  const el = (id) => document.getElementById(id),
    safe = (v) =>
      String(v ?? '').replace(
        /[&<>"']/g,
        (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c],
      ),
    cash = (n) => (Number(n) / 100).toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' }),
    localDate = () =>
      new Intl.DateTimeFormat('sv-SE', {
        timeZone: 'America/Sao_Paulo',
        year: 'numeric',
        month: '2-digit',
        day: '2-digit',
      }).format(new Date()),
    date = (v) => String(v ?? '').slice(0, 10),
    dateBR = (v) => date(v).split('-').reverse().join('/'),
    direction = { income: 'Receita', expense: 'Despesa' },
    statuses = { paid: 'Liquidado', pending: 'Pendente', cancelled: 'Cancelado' },
    payments = {
      pix: 'Pix',
      card: 'Cartão',
      cash: 'Dinheiro',
      transfer: 'Transferência',
      other: 'Outro',
      unknown: 'A confirmar',
    };
  let entries = [],
    audit = [],
    editing = null,
    sequence = 0,
    loadedMonth = '';
  const month = el('financeMonth');
  month.value = localDate().slice(0, 7);
  async function request(body) {
    const r = await fetch('/api/finance.php?month=' + encodeURIComponent(month.value), {
      method: body ? 'POST' : 'GET',
      cache: 'no-store',
      credentials: 'same-origin',
      headers: { 'Content-Type': 'application/json' },
      ...(body ? { body: JSON.stringify(body) } : {}),
    });
    const d = await r.json();
    if (r.status === 401) {
      lockAdmin();
      throw Error('Sessão expirada. Entre novamente.');
    }
    if (!r.ok) throw Error(d.error || 'Não foi possível concluir a operação');
    return d;
  }
  function render() {
    const sum = (type, status) =>
        entries
          .filter((e) => e.direction === type && e.status === status)
          .reduce((a, e) => a + Number(e.amount_cents), 0),
      inc = sum('income', 'paid'),
      out = sum('expense', 'paid');
    const cards = [
      ['Receitas recebidas', inc, 'money-in'],
      ['Despesas pagas', out, 'money-out'],
      ['Saldo do mês', inc - out, inc - out < 0 ? 'money-out' : 'money-in'],
      ['A receber', sum('income', 'pending'), ''],
      ['A pagar', sum('expense', 'pending'), ''],
      ['Lançamentos', entries.length, ''],
    ];
    el('financeStats').innerHTML = cards
      .map(
        ([label, value, cls], i) =>
          '<div class="stat"><span class="muted">' +
          label +
          '</span><strong class="' +
          cls +
          '">' +
          (i === 5 ? value : cash(value)) +
          '</strong></div>',
      )
      .join('');
    const list = entries.filter(
      (e) =>
        (!el('financeType').value || e.direction === el('financeType').value) &&
        (!el('financeStatus').value || e.status === el('financeStatus').value),
    );
    el('financeRows').innerHTML = list.length
      ? list
          .map(
            (e) =>
              '<tr><td>' +
              dateBR(e.entry_date) +
              '</td><td><strong>' +
              safe(e.description) +
              '</strong><div class="finance-note">' +
              safe(e.category) +
              '</div></td><td>' +
              direction[e.direction] +
              '</td><td class="' +
              (e.direction === 'income' ? 'money-in' : 'money-out') +
              '">' +
              cash(e.amount_cents) +
              '</td><td>' +
              statuses[e.status] +
              '</td><td>' +
              payments[e.payment_method] +
              '</td><td><button class="secondary small" data-entry="' +
              e.id +
              '">Editar</button></td></tr>',
          )
          .join('')
      : '<tr><td colspan="7" class="muted">Nenhum lançamento para este filtro.</td></tr>';
    el('financeHistory').innerHTML = audit.length
      ? '<table><thead><tr><th>Data/hora</th><th>Descrição</th><th>Ação</th><th>Valor anterior</th><th>Valor novo</th><th>Situação</th></tr></thead><tbody>' +
        audit
          .map(
            (h) =>
              '<tr><td>' +
              safe(new Date(h.changed_at).toLocaleString('pt-BR', { timeZone: 'America/Sao_Paulo' })) +
              '</td><td>' +
              safe(h.after_data.description) +
              '</td><td>' +
              (h.action === 'insert' ? 'Inclusão' : 'Alteração') +
              '</td><td>' +
              (h.before_data ? cash(h.before_data.amount_cents) : '—') +
              '</td><td>' +
              cash(h.after_data.amount_cents) +
              '</td><td>' +
              statuses[h.after_data.status] +
              '</td></tr>',
          )
          .join('') +
        '</tbody></table>'
      : '<p class="muted">Nenhuma movimentação registrada.</p>';
  }
  async function loadFinance() {
    const seq = ++sequence;
    el('financeMsg').textContent = 'Carregando lançamentos…';
    el('financeStats').replaceChildren();
    el('financeRows').replaceChildren();
    el('financeHistory').replaceChildren();
    try {
      const data = await request();
      if (seq !== sequence || !token) return;
      entries = data.entries;
      audit = data.history;
      loadedMonth = month.value;
      render();
      el('financeMsg').textContent = '';
    } catch (e) {
      if (seq === sequence) {
        entries = [];
        audit = [];
        loadedMonth = '';
        el('financeMsg').textContent = e.message;
      }
    }
  }
  function tab(finance) {
    el('trafficPane').hidden = true;
    el('trafficTab').classList.remove('active');
    el('trafficTab').removeAttribute('aria-current');
    el('stockPane').hidden = finance;
    el('financePane').hidden = !finance;
    for (const [id, on] of [
      ['stockTab', !finance],
      ['financeTab', finance],
    ]) {
      el(id).classList.toggle('active', on);
      if (on) el(id).setAttribute('aria-current', 'page');
      else el(id).removeAttribute('aria-current');
    }
    if (finance) loadFinance();
  }
  el('stockTab').onclick = () => tab(false);
  el('financeTab').onclick = () => tab(true);
  document.addEventListener('itj:locked', () => {
    sequence++;
    entries = [];
    audit = [];
    loadedMonth = '';
    editing = null;
    el('financeDialog').close();
    form.reset();
    el('financeStats').replaceChildren();
    el('financeRows').replaceChildren();
    el('financeHistory').replaceChildren();
    el('financeMsg').textContent = '';
    tab(false);
  });
  month.onchange = loadFinance;
  for (const id of ['financeType', 'financeStatus'])
    el(id).onchange = () => {
      if (loadedMonth === month.value) render();
    };
  const form = el('financeForm');
  function openEntry(e) {
    editing = e || null;
    form.reset();
    el('financeTitle').textContent = e ? 'Editar lançamento' : 'Novo lançamento';
    el('financeFormMsg').textContent = '';
    const vals = e
      ? { ...e, amount: (e.amount_cents / 100).toFixed(2), entry_date: date(e.entry_date) }
      : {
          entry_date: month.value === localDate().slice(0, 7) ? localDate() : month.value + '-01',
          direction: 'income',
          status: 'paid',
          payment_method: 'pix',
        };
    for (const [k, v] of Object.entries(vals))
      if (form.elements.namedItem(k)) form.elements.namedItem(k).value = v ?? '';
    el('financeDialog').showModal();
  }
  el('newEntry').onclick = () => openEntry(null);
  el('closeFinance').onclick = () => el('financeDialog').close();
  el('financeRows').onclick = (e) => {
    const b = e.target.closest('[data-entry]');
    if (b) {
      const row = entries.find((x) => x.id === Number(b.dataset.entry));
      if (row) openEntry(row);
    }
  };
  form.onsubmit = async (e) => {
    e.preventDefault();
    const button = form.querySelector('button[type=submit]') || form.querySelector('button');
    button.disabled = true;
    el('financeFormMsg').textContent = 'Salvando…';
    try {
      const v = Object.fromEntries(new FormData(form));
      const payload = {
        description: v.description,
        category: v.category,
        direction: v.direction,
        amount_cents: Math.round(Number(v.amount) * 100),
        entry_date: v.entry_date,
        status: v.status,
        payment_method: v.payment_method,
        notes: v.notes,
        ...(editing ? { id: editing.id, version: editing.version } : {}),
      };
      await request(payload);
      el('financeDialog').close();
      month.value = payload.entry_date.slice(0, 7);
      await loadFinance();
      el('financeMsg').textContent = 'Lançamento salvo.';
    } catch (e) {
      el('financeFormMsg').textContent = e.message;
    } finally {
      button.disabled = false;
    }
  };
})();
