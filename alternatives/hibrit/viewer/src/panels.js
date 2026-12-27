// Turkish result panels. All numbers come from the embedded result files.
const f = (x, d = 2) => x == null ? '–' : x.toFixed(d).replace('.', ','), ms = x => x == null ? '–' : Math.round(x * 1000);
const ok = (v, t) => `<span class="ok ${v ? '' : 'no'}"><i>${v ? '✓' : '✕'}</i> ${t}</span>`;
export function panels(D) {
  const R = D.rec.round, m = R.metrics, L = R.lays, X = D.results, rest = L.map(l => l.rest);
  const iv = L.map((l, i) => l.kind === 'initial' ? l.rest - (i ? rest[i - 1] : R.t_start) : l.rest - l.req);
  const who = l => (l.seat < 7 ? `${l.seat + 1}. oyuncu` : 'Krupiye') + `, ${l.k + 1}. kart`, worst = Math.max(...iv), K = X.robust, all = K, cases = K.filter(r => !r[0].startsWith('Rastgele')), random = K.filter(r => r[0].startsWith('Rastgele'));
  const max = (a, k) => Math.max(...a.map(r => r[1][k] ?? 0)), good = r => !r[1].error && !r[1].left && r[1].err < 10 && r[1].gap < .65 && r[1].demand < .65 && r[1].clear && r[1].clear < 5 && r[1].face_ok && !r[1].touched.length && !r[1].hole_seen;
  const bars = () => {
    const w = 372, rh = 19, x0 = 118, sc = (w - x0 - 12) / .65; let s = '';
    L.forEach((l, i) => { const y = 20 + i * rh, b = iv[i] * sc; s += `<g data-t="${(l.rest - iv[i]).toFixed(3)}" data-tip="${who(l)}: ${ms(iv[i])} ms, sapma ${f(Math.hypot(l.err_t, l.err_r), 1)} mm. Tıklayınca o ana gider." style="cursor:pointer"><rect x="0" y="${y - 3}" width="${w}" height="${rh}" fill="transparent"/><text x="0" y="${y + 9}" fill="#a7aeb8" font-size="12">${who(l)}</text><path d="M${x0} ${y}h${b - 4}a4 4 0 0 1 4 4v3a4 4 0 0 1-4 4h${-(b - 4)}z" fill="#338ced"/><text x="${x0 + b + 5}" y="${y + 9.5}" fill="#efefef" font-size="12">${ms(iv[i])}</text></g>`; });
    const xl = x0 + .65 * sc; return `<svg viewBox="0 0 ${w} ${26 + L.length * rh}" width="100%" role="img" aria-label="Kart başına süre, milisaniye">${s}<line x1="${xl}" x2="${xl}" y1="16" y2="${20 + L.length * rh}" stroke="#efefef" stroke-width="1" /><text x="${xl}" y="11" fill="#efefef" font-size="12" text-anchor="end">Sınır 650 ms</text></svg>`;
  };
  const sonuc = `<h2>Yarışma şartları</h2>
  <div class="kpi"><span>Kart dağıtma, en yavaş kart</span><b>${ms(worst)} ms</b><small>19 kartın hepsi, masada durana kadar</small>${ok(worst < .65, 'sınır 650 ms')}</div>
  <div class="kpi"><span>Deste değişimi</span><b>${f(X.shoe.total)} s</b><small>Boş hazneyi asar, dolusunu alır</small>${ok(X.shoe.total < 30, 'sınır 30 s')}</div>
  <div class="kpi"><span>Masa temizliği, 19 kart</span><b>${f(m.clear)} s</b><small>Son kart açıklığın altına inene kadar</small>${ok(m.clear < 5, 'sınır 5 s')}</div>
  <div class="kpi"><span>Masa temizliği, 33 kart, tek geçiş</span><b>${f(D.rec.full.metrics.time)} s</b><small>7 oyuncuda 4’er, krupiyede 5 kart</small>${ok(D.rec.full.metrics.time < 5, 'sınır 5 s')}</div>
  <div class="kpi"><span>İlk 16 kart</span><b>${f(m.deal16)} s</b><small>7 oyuncu ve krupiye, ikişer kart</small><span></span></div>
  <h2>Kart başına süre (ms)</h2>${bars()}
  <p class="note">İlk 16 kartta süre, bir önceki kartın durmasından bu kartın durmasına kadardır. Sonradan istenen kartlarda istek anından ölçülür. Resmi ölçüm tanımı yayımlanmadığı için bu tanım bir varsayımdır.</p>
  <h2>Üç kaynağıyla karşılaştırma</h2>
  <div class="wrap"><table><tr><th></th><th>Hibrit</th><th>ORBIT 01</th><th>TAMBUR 8</th><th>ASTRA 04-S</th></tr><tr><td>En yavaş kart, ms</td><td>${ms(worst)}</td><td>524</td><td>551</td><td>530</td></tr><tr><td>İlk 16 kart, s</td><td>${f(m.deal16)}</td><td>4,93</td><td>3,15</td><td>7,43</td></tr><tr><td>Temizlik 19 kart, s</td><td>${f(m.clear)}</td><td>2,58</td><td>2,40</td><td>4,74</td></tr><tr><td>Temizlik 33 kart, s</td><td>${f(D.rec.full.metrics.time)}</td><td>4,27</td><td>2,46</td><td>–</td></tr><tr><td>Deste değişimi, s</td><td>${f(X.shoe.total)}</td><td>2,32</td><td>6,65*</td><td>–</td></tr></table></div>
  <p class="note">* Eski kartların toplanmasını ve ilk yeni kartı da içerir. ASTRA 04-S’nin fizik ayrıntısı diğerlerinden farklıdır.</p>`;
  const row = r => { const v = r[1]; return v.error ? `<tr><td>${r[0]}</td><td colspan="5">hata</td></tr>` : `<tr><td>${r[0]}</td><td>${ms(v.gap)}</td><td>${ms(v.demand)}</td><td>${f(v.err, 1)}</td><td>${v.left ? '–' : f(v.clear)}</td><td>${good(r) ? '<span class="ok"><i>✓</i></span>' : '<span class="ok no"><i>✕</i></span>'}</td></tr>`; };
  const head = '<tr><th>Koşul</th><th>Dağıtım ms</th><th>İstek ms</th><th>Sapma mm</th><th>Temizlik s</th><th></th></tr>';
    const test = `<h2>Tam el, zorlanmış koşullar</h2><p>${all.filter(good).length} / ${all.length} koşu bütün şartları sağladı. Her satır, baştan sona kesintisiz bir fizik koşusudur.</p>${all.every(good) ? '' : `<p>Sağlamayanlar: ${all.filter(r => !good(r)).map(r => r[0]).join('; ')}.</p>`}
  <div class="wrap"><table>${head}${cases.map(row).join('')}</table></div>
  <details><summary>Rastgele malzeme ve sürtünmeyle ${random.length} koşu</summary><div class="wrap"><table>${head}${random.map(row).join('')}</table></div></details>
  <h2>Rastgele eller</h2><p>${X.pace}</p>
  <h2>Farklı masalarda temizlik</h2><div class="wrap"><table><tr><th>Masadaki kart</th><th>Süre s</th><th>Kalan</th></tr>${X.table.map(s => `<tr><td>${s.n}</td><td>${f(s.time)}</td><td>${s.left}</td></tr>`).join('')}</table></div>
  <h2>Diğer kontroller</h2><table class="l">${X.checks.map(c => `<tr><td>${c[0]}</td><td>${c[1]}</td></tr>`).join('')}</table>`;
  const li = a => '<ul>' + a.map(x => `<li>${x}</li>`).join('') + '</ul>';
  const tasarim = `<h2>Nasıl çalışır</h2>${li(X.how)}<h2>Tasarım değerleri</h2><table class="l">${X.design.map(c => `<tr><td>${c[0]}</td><td>${c[1]}</td></tr>`).join('')}</table>`;
  const sinir = `<h2>Bu kayıt neyi kanıtlamıyor</h2>${li(X.limits)}<h2>İlk yapılacak deneyler</h2>${li(X.next)}`;
  return { sonuc: ['Sonuç', sonuc], test: ['Testler', test], tasarim: ['Tasarım', tasarim], sinir: ['Sınırlar', sinir] };
}
