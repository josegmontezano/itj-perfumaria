const $ = (id) => document.getElementById(id),
  esc = (v) =>
    String(v ?? '').replace(
      /[&<>"']/g,
      (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c],
    ),
  money = (c) => (c / 100).toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' }),
  norm = (s) =>
    String(s ?? '')
      .normalize('NFD')
      .replace(/[\u0300-\u036f]/g, '')
      .toLowerCase();
let products = [],
  family = '',
  cart = {},
  online = false,
  promotions = false;
try {
  cart = JSON.parse(localStorage.getItem('itj-cart-v3') || '{}') || {};
} catch {}
if (typeof cart !== 'object' || Array.isArray(cart)) cart = {};
for (const k in cart)
  if (!/^\d+$/.test(k) || !Number.isInteger(cart[k]) || cart[k] < 1 || cart[k] > 99) delete cart[k];
const label = (p) =>
    p.id === 31 && p.stock === null
      ? 'Sob encomenda'
      : p.stock === null
        ? 'Estoque a confirmar'
        : p.stock > 0
          ? 'Disponível'
          : 'Esgotado',
  state = (p) => (p.stock === null ? 'unknown' : p.stock > 0 ? 'yes' : 'no'),
  stock = (p) => '<span class="stock ' + state(p) + '">● ' + label(p) + '</span>',
  title = (p) => (p.brand && !norm(p.name).startsWith(norm(p.brand)) ? p.brand + ' ' + p.name : p.name);
const save = () => {
  try {
    localStorage.setItem('itj-cart-v3', JSON.stringify(cart));
  } catch {}
  renderCart();
};
function filterOptions() {
  const current = $('brand').value;
  $('brand').replaceChildren(new Option('Todas as marcas', ''));
  for (const b of [...new Set(products.map((p) => p.brand).filter(Boolean))].sort())
    $('brand').add(new Option(b, b));
  $('brand').value = current;
  const fs = [...new Set(products.map((p) => p.family).filter(Boolean))];
  if (family && !fs.includes(family)) family = '';
  $('families').innerHTML = ['', ...fs]
    .map(
      (f) =>
        '<button class="chip ' +
        (f === family ? 'on' : '') +
        '" data-family="' +
        esc(f) +
        '">' +
        esc(f || 'Todas as fragrâncias') +
        '</button>',
    )
    .join('');
}
let lastStockSignature = '';
async function load() {
  try {
    const r = await fetch('/api/stock.php', { cache: 'no-store' });
    if (!r.ok) throw Error();
    const incoming = await r.json();
    if (!Array.isArray(incoming)) throw Error();
    const signature = JSON.stringify(incoming);
    const changed = !online || signature !== lastStockSignature;
    products = incoming;
    online = true;
    lastStockSignature = signature;
    if (changed) {
      filterOptions();
      render();
      renderCart();
    }
    return true;
  } catch {
    if (online || !products.length) {
      online = false;
      render();
      renderCart();
    }
    return false;
  }
}
function render() {
  const q = norm($('q').value),
    s = $('sort').value;
  let list = products.filter(
    (p) =>
      (!promotions || p.discount > 0) &&
      (!family || p.family === family) &&
      (!$('brand').value || p.brand === $('brand').value) &&
      (!$('availability').value || state(p) === $('availability').value) &&
      norm([p.name, p.brand, p.family, p.notes, p.description].join(' ')).includes(q),
  );
  if (!s) {
    const order = [20, 21, 22, 2, 3, 4, 5, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33];
    list.sort(
      (a, b) =>
        (order.includes(a.id) ? order.indexOf(a.id) : 100 + a.id) -
        (order.includes(b.id) ? order.indexOf(b.id) : 100 + b.id),
    );
  }
  if (s === 'new') list.sort((a, b) => b.id - a.id);
  if (s === 'asc') list.sort((a, b) => a.price_cents - b.price_cents);
  if (s === 'desc') list.sort((a, b) => b.price_cents - a.price_cents);
  if (s === 'name') list.sort((a, b) => title(a).localeCompare(title(b), 'pt-BR'));
  $('status').textContent = online
    ? list.length + ' perfumes encontrados'
    : 'Não foi possível atualizar o catálogo. Consulte a loja pelo WhatsApp.';
  $('products').innerHTML = list.length
    ? list
        .map(
          (p) =>
            '<article class="product"><button class="photo" data-detail="' +
            p.id +
            '" aria-label="Detalhes de ' +
            esc(title(p)) +
            '">' +
            productArt(p) +
            '</button><div class="info"><div class="brand">' +
            esc(p.brand || p.family) +
            '</div><h3><button class="product-title" data-detail="' +
            p.id +
            '">' +
            esc(p.name) +
            '</button></h3><p class="card-notes" title="' +
            esc(p.notes) +
            '">' +
            '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true"><path d="M12 2q1 6 5 9t1 8q-6 6-12 0-4-5 3-12-1 5 2 7 3-3 1-12Z"/></svg>' +
            '<span>' +
            esc((p.notes || '').split(';')[0]) +
            '</span></p>' +
            stock(p) +
            '<div class="price">' +
            money(p.price_cents) +
            '</div>' +
            (p.discount
              ? '<div class="cash">' +
                money(p.price_cents - Math.round((p.price_cents * p.discount) / 100)) +
                ' à vista (' +
                p.discount +
                '% ' +
                (p.discount_scope === 'cash' ? 'no dinheiro' : 'no Pix ou dinheiro') +
                ')</div>'
              : '') +
            '</div><div class="card-actions"><a class="direct-wa" target="_blank" rel="noopener" href="https://wa.me/5521994310844?text=' +
            encodeURIComponent(
              'Olá, ITJ Perfumaria! Tenho interesse em ' + title(p) + ' — ' + money(p.price_cents),
            ) +
            '"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true"><path d="M20.8 11.5a8.8 8.8 0 0 1-12.7 8L3 21l1.5-5A8.8 8.8 0 1 1 20.8 11.5Z"/><path d="M8 7c-2 3 3 9 6 9l2-2-3-2-1 1-2-2 1-1-2-3z"/></svg><span>Comprar no WhatsApp</span></a><button class="add-bag" data-add="' +
            p.id +
            '" title="Adicionar à sacola" aria-label="Adicionar ' +
            esc(title(p)) +
            ' à sacola" ' +
            (p.stock === 0 || !online ? 'disabled' : '') +
            '><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true"><path d="M5 7h14l2 14H3zM9 9V6a3 3 0 0 1 6 0v3M12 11v6M9 14h6"/></svg></button></div></article>',
        )
        .join('')
    : '<div class="empty">' +
      (online ? 'Nenhum perfume corresponde aos filtros.' : 'Catálogo temporariamente indisponível.') +
      '</div>';
}
function detail(id) {
  const p = products.find((x) => x.id === id);
  if (!p) return;
  $('detail').innerHTML =
    '<div class="detail"><div class="detail-art">' +
    productArt(p) +
    '</div><div><div class="brand">' +
    esc(p.brand) +
    '</div><h2>' +
    esc(p.name) +
    '</h2><p>' +
    esc(p.family) +
    '</p>' +
    stock(p) +
    '<p class="price">' +
    money(p.price_cents) +
    '</p><p>' +
    esc(p.description) +
    '</p><div class="notes"><strong>Notas olfativas</strong><br>' +
    esc(p.notes || 'A confirmar').replace(/;\s*/g, '<br>') +
    '</div>' +
    officialSource(p) +
    '<div class="actions"><button class="btn" data-add="' +
    p.id +
    '" ' +
    (p.stock === 0 || !online ? 'disabled' : '') +
    '>Adicionar à sacola</button><a class="secondary" target="_blank" rel="noopener" href="https://wa.me/5521994310844?text=' +
    encodeURIComponent('Olá! Tenho interesse em ' + title(p)) +
    '">Consultar no WhatsApp</a></div></div></div>';
  $('details').showModal();
}
function qty(id, n) {
  const p = products.find((x) => x.id === id);
  if (n <= 0) {
    delete cart[id];
    save();
    return;
  }
  if (!p || !online || (p.stock !== null && n > p.stock) || n > 99) {
    $('cartMsg').textContent = 'Quantidade indisponível.';
    return;
  }
  cart[id] = n;
  save();
}
function entries() {
  return Object.entries(cart).map(([id, q]) => ({
    p: products.find((x) => x.id === Number(id)),
    q,
    id: Number(id),
  }));
}
function sums() {
  let sub = 0,
    d = 0;
  const cash = $('pay').value !== 'Cartão de crédito';
  for (const { p, q } of entries())
    if (p) {
      sub += p.price_cents * q;
      if (cash && (p.discount_scope !== 'cash' || $('pay').value === 'Dinheiro'))
        d += Math.round((p.price_cents * p.discount) / 100) * q;
    }
  return [sub, d, sub - d];
}
function renderCart() {
  const count = Object.values(cart).reduce((s, q) => s + q, 0);
  $('cartCount').textContent = count;
  $('floatingCount').textContent = count;
  $('floatingCart').hidden = count === 0;
  const rows = entries();
  $('clearCart').disabled = !rows.length;
  $('cartItems').innerHTML = rows.length
    ? rows
        .map(
          ({ p, q, id }) =>
            '<div class="cartrow"><div class="cart-thumb">' +
            (p ? productArt(p) : '') +
            '</div><div class="cart-copy"><strong>' +
            esc(p ? title(p) : 'Produto indisponível') +
            '</strong><br>' +
            (p ? money(p.price_cents) + ' por unidade · ' + stock(p) : 'Retire este item.') +
            '<div class="qty"><button aria-label="Diminuir quantidade" data-minus="' +
            id +
            '">−</button><span>' +
            q +
            '</span><button aria-label="Aumentar quantidade" data-plus="' +
            id +
            '" ' +
            (!p || !online || q >= 99 || (p.stock !== null && q >= p.stock) ? 'disabled' : '') +
            '>+</button><button class="remove-item" data-remove="' +
            id +
            '">Remover</button></div></div><strong class="line-total">' +
            (p ? money(p.price_cents * q) : '—') +
            '</strong></div>',
        )
        .join('')
    : '<p class="empty">Sua sacola está vazia.</p>';
  const [s, d, t] = sums();
  $('subtotal').textContent = money(s);
  $('discount').textContent = money(d);
  $('total').textContent = money(t);
  $('checkout').disabled = !online || !rows.length;
}
let toastTimer;
function showCartToast(message) {
  const el = $('cartToast');
  el.textContent = message;
  el.classList.add('visible');
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => el.classList.remove('visible'), 2200);
}
$('floatingCart').onclick = () => {
  $('cartMsg').textContent = '';
  $('cartDialog').showModal();
};
$('clearCart').onclick = () => {
  cart = {};
  save();
  $('cartMsg').textContent = 'Sacola esvaziada.';
};
$('openCart').onclick = () => {
  $('cartMsg').textContent = '';
  $('cartDialog').showModal();
};
for (const id of ['q', 'brand', 'availability', 'sort']) $(id).addEventListener('input', render);
$('pay').onchange = renderCart;
document.addEventListener('click', (e) => {
  const b = e.target.closest(
    '[data-family],[data-detail],[data-add],[data-minus],[data-plus],[data-remove],[data-close]',
  );
  if (!b) return;
  const d = b.dataset;
  if (d.family !== undefined) {
    family = d.family;
    filterOptions();
    render();
  }
  if (d.detail) detail(Number(d.detail));
  if (d.close) $(d.close).close();
  if (d.add) {
    const before = cart[d.add] || 0;
    qty(Number(d.add), before + 1);
    if ((cart[d.add] || 0) > before) {
      if ($('details').open) $('details').close();
      showCartToast('Adicionado à sacola');
    } else showCartToast('Quantidade indisponível');
  }
  if (d.remove) qty(Number(d.remove), 0);
  if (d.minus) qty(Number(d.minus), (cart[d.minus] || 0) - 1);
  if (d.plus) qty(Number(d.plus), (cart[d.plus] || 0) + 1);
});
$('checkout').onclick = async () => {
  if (!(await load())) {
    $('cartMsg').textContent = 'Não foi possível verificar a disponibilidade. Tente novamente.';
    return;
  }
  const rows = entries();
  if (!rows.length || rows.some(({ p, q }) => !p || (p.stock !== null && q > p.stock))) {
    $('cartMsg').textContent = 'Revise a sacola: há itens indisponíveis.';
    return;
  }
  const [s, d, t] = sums();
  const msg = [
    'Olá, ITJ Perfumaria! Gostaria de confirmar este pedido:',
    ...rows.map(
      ({ p, q }) =>
        q +
        ' × ' +
        title(p) +
        ' | Unitário: ' +
        money(p.price_cents) +
        ' | Total: ' +
        money(p.price_cents * q),
    ),
    'Pagamento: ' + $('pay').value,
    'Subtotal: ' + money(s),
    'Desconto: ' + money(d),
    'Total estimado: ' + money(t),
    'Por favor, confirmem disponibilidade, entrega e forma de pagamento. Obrigado!',
  ].join('\n');
  location.href = 'https://wa.me/5521994310844?text=' + encodeURIComponent(msg);
};
const topSearch = $('topSearch');
topSearch.addEventListener('input', () => {
  $('q').value = topSearch.value;
  promotions = false;
  render();
});
topSearch.addEventListener('keydown', (e) => {
  if (e.key === 'Enter') {
    location.hash = 'catalogo';
    topSearch.blur();
  }
});
$('q').addEventListener('input', () => {
  topSearch.value = $('q').value;
});
document.querySelectorAll('[data-menu]').forEach((a) =>
  a.addEventListener('click', () => {
    const mode = a.dataset.menu;
    if (['all', 'promo', 'new'].includes(mode)) {
      promotions = mode === 'promo';
      family = '';
      $('q').value = '';
      topSearch.value = '';
      $('brand').value = '';
      $('availability').value = '';
      $('sort').value = mode === 'new' ? 'new' : '';
      filterOptions();
      render();
    }
    if (mode !== 'contact')
      document.querySelectorAll('[data-menu]').forEach((x) => x.classList.toggle('selected', x === a));
  }),
);
load();
setInterval(load, 60000);
