const $ = (id) => document.getElementById(id),
  esc = (v) =>
    String(v ?? '').replace(
      /[&<>"']/g,
      (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c],
    );
let token = '',
  rows = [],
  stockHistory = [];
const fmt = (v) => (v === null ? 'A confirmar' : String(v));
async function req(body) {
  const r = await fetch('/api/admin.php', {
    method: body ? 'POST' : 'GET',
    cache: 'no-store',
    credentials: 'same-origin',
    headers: { 'Content-Type': 'application/json' },
    ...(body ? { body: JSON.stringify(body) } : {}),
  });
  const data = await r.json();
  if (r.status === 401) {
    lockAdmin();
    throw Error('Sessão expirada. Entre novamente.');
  }
  if (!r.ok) throw Error(data.error || 'Falha na operação');
  return data;
}
async function load() {
  const data = await req();
  rows = data.products;
  stockHistory = data.history;
  render();
}
function render() {
  const counts = [
    ['Produtos', rows.length],
    ['Disponíveis', rows.filter((p) => p.active && p.stock > 0).length],
    ['Esgotados', rows.filter((p) => p.active && p.stock === 0).length],
    ['A confirmar', rows.filter((p) => p.active && p.stock === null).length],
  ];
  $('stats').innerHTML = counts
    .map(
      ([k, v]) => '<div class="stat"><span class="muted">' + k + '</span><strong>' + v + '</strong></div>',
    )
    .join('');
  const q = $('search').value.toLowerCase();
  $('editors').innerHTML = rows
    .filter((p) => (p.name + ' ' + p.brand).toLowerCase().includes(q))
    .map(
      (p) =>
        '<details class="editor"><summary>' +
        esc(p.brand + ' ' + p.name) +
        ' · ' +
        esc(fmt(p.stock)) +
        (p.active ? '' : ' · Oculto') +
        '</summary><form data-id="' +
        p.id +
        '" class="editgrid" style="margin-top:14px"><label>Nome<input name="name" required maxlength="140" value="' +
        esc(p.name) +
        '"></label><label>Marca<input name="brand" maxlength="100" value="' +
        esc(p.brand) +
        '"></label><label>Preço (R$)<input name="price" type="number" min="0.01" max="100000" step="0.01" required value="' +
        (p.price_cents / 100).toFixed(2) +
        '"></label><label>Quantidade<input name="stock" type="number" min="0" max="100000" step="1" value="' +
        esc(p.stock) +
        '" placeholder="A confirmar"></label><label>Desconto à vista (%)<input name="discount" type="number" min="0" max="100" step="1" required value="' +
        p.discount +
        '"></label><label>Desconto válido para<select name="discount_scope"><option value="cash_pix" ' +
        (p.discount_scope !== 'cash' ? 'selected' : '') +
        '>Pix e dinheiro</option><option value="cash" ' +
        (p.discount_scope === 'cash' ? 'selected' : '') +
        '>Somente dinheiro</option></select></label><label>Família olfativa<input name="family" required maxlength="100" value="' +
        esc(p.family) +
        '"></label><label class="wide">Descrição<textarea name="description" maxlength="1000">' +
        esc(p.description) +
        '</textarea></label><label class="wide">Notas olfativas<textarea name="notes" maxlength="2000">' +
        esc(p.notes) +
        '</textarea></label><label class="wide"><span><input name="active" type="checkbox" ' +
        (p.active ? 'checked' : '') +
        '> Exibir na loja</span></label><button class="btn">Salvar produto</button></form></details>',
    )
    .join('');
  $('history').innerHTML = stockHistory.length
    ? '<table><thead><tr><th>Data</th><th>Produto</th><th>Antes</th><th>Depois</th></tr></thead><tbody>' +
      stockHistory
        .map(
          (h) =>
            '<tr><td>' +
            esc(new Date(h.changed_at).toLocaleString('pt-BR', { timeZone: 'America/Sao_Paulo' })) +
            '</td><td>' +
            esc(h.name) +
            '</td><td>' +
            esc(fmt(h.previous_stock)) +
            '</td><td>' +
            esc(fmt(h.new_stock)) +
            '</td></tr>',
        )
        .join('') +
      '</tbody></table>'
    : '<p class="muted">Nenhuma alteração registrada.</p>';
}
function lockAdmin() {
  document.dispatchEvent(new Event('itj:locked'));
  $('stats').replaceChildren();
  $('search').value = '';
  $('message').textContent = '';
  token = '';
  rows = [];
  stockHistory = [];
  $('editors').replaceChildren();
  $('history').replaceChildren();
  $('dashboard').hidden = true;
  $('login').hidden = false;
}
$('login').onsubmit = async (e) => {
  e.preventDefault();
  const btn = $('login').querySelector('button');
  btn.disabled = true;
  $('loginMsg').textContent = 'Validando acesso…';
  try {
    const r = await fetch('/api/login.php', {
      method: 'POST',
      credentials: 'same-origin',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email: $('email').value.trim(), password: $('token').value }),
    });
    const d = await r.json();
    if (!r.ok) throw Error(d.error || 'Não foi possível entrar.');
    token = 'session';
    await load();
    $('login').hidden = true;
    $('dashboard').hidden = false;
    $('token').value = '';
    $('loginMsg').textContent = '';
  } catch (e) {
    lockAdmin();
    $('loginMsg').textContent = e.message;
    $('token').value = '';
  } finally {
    btn.disabled = false;
  }
};
$('logout').onclick = async () => {
  lockAdmin();
  try {
    const r = await fetch('/api/login.php', {
      method: 'POST',
      credentials: 'same-origin',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ action: 'logout' }),
    });
    if (!r.ok) throw Error();
    $('loginMsg').textContent = 'Sessão encerrada.';
  } catch {
    $('loginMsg').textContent =
      'Não foi possível confirmar o encerramento no servidor. Tente sair novamente.';
  }
};
$('reload').onclick = async () => {
  try {
    await load();
    $('message').textContent = 'Dados atualizados.';
  } catch (e) {
    $('message').textContent = e.message;
  }
};
$('search').oninput = render;
$('editors').onsubmit = async (e) => {
  e.preventDefault();
  const f = e.target,
    p = rows.find((x) => x.id === Number(f.dataset.id));
  if (!p) return;
  const a = new FormData(f),
    v = Object.fromEntries(a);
  const button = f.querySelector('button');
  button.disabled = true;
  try {
    await req({
      id: p.id,
      version: p.version,
      name: v.name,
      brand: v.brand,
      price_cents: Math.round(Number(v.price) * 100),
      stock: v.stock === '' ? null : Number(v.stock),
      discount: Number(v.discount),
      discount_scope: v.discount_scope,
      family: v.family,
      description: v.description,
      notes: v.notes,
      active: a.has('active'),
    });
    await load();
    $('message').textContent = 'Produto salvo. A loja já consulta os dados atualizados.';
  } catch (e) {
    $('message').textContent = e.message;
    button.disabled = false;
  }
};
