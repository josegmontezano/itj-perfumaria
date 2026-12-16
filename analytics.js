(() => {
  const el = (id) => document.getElementById(id),
    num = (n) => Number(n || 0).toLocaleString('pt-BR'),
    escape = (s) =>
      String(s ?? '').replace(
        /[&<>"']/g,
        (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c],
      );
  let data = null,
    seq = 0;
  const date = el('trafficDate');
  date.value = new Intl.DateTimeFormat('sv-SE', {
    timeZone: 'America/Sao_Paulo',
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
  }).format(new Date());
  const card = (label, n, detail = '') =>
    '<div class="stat"><span class="muted">' +
    escape(label) +
    '</span><strong>' +
    num(n) +
    '</strong><small>' +
    escape(detail) +
    '</small></div>';
  const bars = (id, rows) => {
    const max = Math.max(1, ...rows.map((x) => Number(x.views)));
    el(id).innerHTML = rows.length
      ? rows
          .map(
            (r) =>
              '<div class="traffic-bar-row"><span>' +
              escape(r.label) +
              '</span><div class="traffic-track"><i style="width:' +
              Math.round((100 * Number(r.views)) / max) +
              '%"></i></div><b>' +
              num(r.views) +
              '</b></div>',
          )
          .join('')
      : '<p class="muted">Sem acessos registrados no período.</p>';
  };
  const table = (id, kind) => {
    const rows = data.geo.filter((x) => x.kind === kind);
    el(id).innerHTML = rows.length
      ? '<div class="history"><table><thead><tr><th>Local</th><th>Visitantes</th><th>Acessos</th></tr></thead><tbody>' +
        rows
          .map(
            (r) =>
              '<tr><td>' +
              escape(r.label) +
              '</td><td>' +
              num(r.visitors) +
              '</td><td>' +
              num(r.views) +
              '</td></tr>',
          )
          .join('') +
        '</tbody></table></div>'
      : '<p class="muted">Sem dados disponíveis.</p>';
  };
  const br = (s) => s.split('-').reverse().join('/');
  function render() {
    el('installGeo').hidden = !!data.geoReady;
    el('geoStatus').textContent = data.geoReady
      ? ''
      : 'A base local de geolocalização não está instalada. Novos acessos sem localização serão contados como não informados.';
    const t = data.total;
    el('trafficQuick').innerHTML = ['Hoje', 'Quinzena atual', 'Mês atual', 'Ano atual']
      .map((k) => {
        const r = data.quick.find((x) => x.label === k) || {};
        return card(k, r.visitors, num(r.views) + (r.views === 1 ? ' acesso' : ' acessos'));
      })
      .join('');
    el('trafficTotals').innerHTML =
      card('Visitantes únicos estimados', t.visitors) +
      card('Visitas / sessões', t.sessions) +
      card('Acessos à página', t.views);
    const end = new Date(data.endExclusive + 'T00:00:00Z');
    end.setUTCDate(end.getUTCDate() - 1);
    el('trafficRange').textContent = br(data.start) + ' a ' + br(end.toISOString().slice(0, 10));
    bars(
      'trafficTrend',
      data.trend.map((r) => ({ ...r, label: r.label.length === 10 ? br(r.label) : r.label })),
    );
    const hours = Array.from({ length: 24 }, (_, i) => ({
      label: String(i).padStart(2, '0') + 'h',
      views: data.hours.find((r) => r.hour === i)?.views || 0,
    }));
    const peak = Math.max(0, ...hours.map((h) => h.views));
    el('trafficPeak').textContent = peak
      ? 'Pico: ' +
        hours
          .filter((h) => h.views === peak)
          .map((h) => h.label)
          .join(', ') +
        ' — ' +
        num(peak) +
        (peak === 1 ? ' acesso por horário.' : ' acessos por horário.')
      : 'Nenhum pico registrado ainda.';
    bars('trafficHours', hours);
    bars(
      'trafficWeek',
      ['Segunda', 'Terça', 'Quarta', 'Quinta', 'Sexta', 'Sábado', 'Domingo'].map((label, i) => ({
        label,
        views: data.week.find((r) => r.day === i + 1)?.views || 0,
      })),
    );
    bars(
      'trafficDevices',
      data.devices.map((r) => ({
        ...r,
        label: { mobile: 'Celular', desktop: 'Computador', tablet: 'Tablet' }[r.label] || r.label,
      })),
    );
    for (const [id, kind] of [
      ['trafficCountries', 'country'],
      ['trafficRegions', 'region'],
      ['trafficCities', 'city'],
    ])
      table(id, kind);
    el('trafficExport').disabled = false;
  }
  async function load() {
    const n = ++seq;
    el('trafficMsg').textContent = 'Consultando estatísticas…';
    el('trafficExport').disabled = true;
    try {
      const r = await fetch(
        '/api/analytics.php?period=' +
          encodeURIComponent(el('trafficPeriod').value) +
          '&date=' +
          encodeURIComponent(date.value),
        { credentials: 'same-origin', cache: 'no-store' },
      );
      if (r.status === 401) {
        lockAdmin();
        throw Error('Sessão expirada. Entre novamente.');
      }
      const d = await r.json();
      if (!r.ok) throw Error(d.error || 'Falha na consulta');
      if (n !== seq || !token) return;
      data = d;
      render();
      el('trafficMsg').textContent = d.total.views
        ? 'Dados atualizados.'
        : 'Nenhum acesso autorizado registrado neste período.';
    } catch (e) {
      if (n === seq) el('trafficMsg').textContent = e.message;
    }
  }
  el('trafficTab').onclick = () => {
    el('stockPane').hidden = true;
    el('financePane').hidden = true;
    el('trafficPane').hidden = false;
    for (const id of ['stockTab', 'financeTab', 'trafficTab']) {
      const on = id === 'trafficTab';
      el(id).classList.toggle('active', on);
      if (on) el(id).setAttribute('aria-current', 'page');
      else el(id).removeAttribute('aria-current');
    }
    load();
  };
  for (const id of ['trafficPeriod', 'trafficDate']) el(id).onchange = load;
  el('trafficRefresh').onclick = load;
  el('installGeo').onclick = async () => {
    const button = el('installGeo');
    const msg = el('geoStatus');
    button.disabled = true;
    msg.textContent = 'Instalando a base local. Isso pode levar até dois minutos.';
    try {
      const r = await fetch('/api/geo.php', {
        method: 'POST',
        credentials: 'same-origin',
        headers: { 'Content-Type': 'application/json' },
        body: '{}',
      });
      if (r.status === 401) {
        lockAdmin();
        return;
      }
      const result = await r.json();
      if (!r.ok) throw Error(result.error || 'Falha na instalação.');
      await load();
      msg.textContent = 'Base de cidades instalada.';
    } catch (e) {
      msg.textContent = e.message;
    } finally {
      button.disabled = false;
    }
  };
  document.addEventListener('itj:locked', () => {
    seq++;
    data = null;
    el('trafficPane').hidden = true;
    el('trafficExport').disabled = true;
    for (const id of [
      'trafficQuick',
      'trafficTotals',
      'trafficTrend',
      'trafficHours',
      'trafficWeek',
      'trafficDevices',
      'trafficCountries',
      'trafficRegions',
      'trafficCities',
      'trafficPeak',
      'trafficRange',
    ])
      el(id).replaceChildren();
  });
  el('trafficExport').onclick = () => {
    if (!data) return;
    const rows = [
      ['Grupo', 'Descrição', 'Visitantes únicos', 'Visitas', 'Acessos'],
      [
        'Total',
        data.start +
          ' a ' +
          new Date(Date.parse(data.endExclusive + 'T00:00:00Z') - 86400000).toISOString().slice(0, 10),
        data.total.visitors,
        data.total.sessions,
        data.total.views,
      ],
      ...data.quick.map((r) => ['Resumo atual', r.label, r.visitors, r.sessions, r.views]),
      ...data.trend.map((r) => ['Evolução', r.label, r.visitors, '', r.views]),
      ...data.hours.map((r) => ['Horário', r.hour, r.visitors, '', r.views]),
      ...data.week.map((r) => ['Dia da semana', r.day, '', '', r.views]),
      ...data.devices.map((r) => ['Dispositivo', r.label, '', '', r.views]),
      ...data.geo.map((r) => [r.kind, r.label, r.visitors, '', r.views]),
    ];
    const csv = rows
      .map((row) =>
        row
          .map(
            (v) =>
              '"' +
              String(v ?? '')
                .replace(/^[=+@-]/, "'$&")
                .replace(/"/g, '""') +
              '"',
          )
          .join(';'),
      )
      .join('\r\n');
    const url = URL.createObjectURL(new Blob(['\ufeff' + csv], { type: 'text/csv;charset=utf-8' }));
    const a = document.createElement('a');
    a.href = url;
    a.download = 'itj-estatisticas-' + data.start + '.csv';
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  };
})();
