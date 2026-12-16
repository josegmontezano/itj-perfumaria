const photoKind = {
  1: 'catalogue',
  2: 'catalogue',
  3: 'pair',
  4: 'catalogue',
  5: 'reference',
  6: 'pair',
  7: 'catalogue',
  8: 'catalogue',
  9: 'catalogue',
  10: 'pair',
  11: 'catalogue',
  12: 'composite',
  13: 'catalogue',
  14: 'catalogue',
  15: 'composite',
  16: 'composite',
  17: 'pair',
  18: 'composite',
  19: 'pair',
  20: 'catalogue',
  21: 'catalogue',
  22: 'composite',
  23: 'catalogue',
  24: 'catalogue',
  25: 'catalogue',
  26: 'catalogue',
  27: 'reference',
  28: 'reference',
  29: 'catalogue',
  30: 'reference',
  31: 'reference',
  32: 'catalogue',
  33: 'reference',
};
function productArt(p) {
  const id = Number(p.id);
  if (!Number.isSafeInteger(id) || id < 1) return '';
  return (
    '<img class="product-cutout local-cutout" src="/images/catalogue/' +
    id +
    '.webp" alt="' +
    esc(p.name) +
    '" decoding="async" loading="lazy">'
  );
}
function officialSource(p) {
  const type = photoKind[p.id];
  const link = p.source_url;
  const caption =
    type === 'reference'
      ? 'Fotografia de referência fornecida pela loja.'
      : type === 'composite'
        ? 'Composição de fotografias do frasco e da caixa.'
        : type === 'pair'
          ? 'Fotografia do conjunto.'
          : 'Fotografia de catálogo.';
  const ref = /^https:\/\//i.test(link || '')
    ? '<a target="_blank" rel="noopener noreferrer" href="' + esc(link) + '">Consultar referência ↗</a>'
    : '';
  return '<div class="source-line">' + ref + '<small>' + caption + '</small></div>';
}
