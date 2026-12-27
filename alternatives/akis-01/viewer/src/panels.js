// Turkish result panels. All numbers come from the embedded result files.
const f = (x, d = 2) => x == null ? '–' : x.toFixed(d).replace('.', ','), ms = x => x == null ? '–' : Math.round(x * 1000);
const ok = (v, t) => `<span class="ok ${v ? '' : 'no'}"><i>${v ? '✓' : '✕'}</i> ${t}</span>`;
export function panels(D) {
  const R = D.rec.round, m = R.metrics, L = R.lays, X = D.results, K = X.robust, all = [...K.cases, ...K.random], full = D.rec.full.metrics, sh = D.rec.shoe.metrics;
  const iv = L.map((l, i) => l.kind === 'initial' ? l.rest - (i ? L[i - 1].rest : R.t_start) : l.rest - l.req), worst = Math.max(...iv);
  const who = l => (l.seat < 7 ? `${l.seat + 1}. oyuncu` : 'Krupiye') + `, ${l.k + 1}. kart`;
  const bars = () => {
    const w = 372, rh = 19, x0 = 118, sc = (w - x0 - 12) / .65; let s = '';
    L.forEach((l, i) => { const y = 20 + i * rh, b = Math.max(9, iv[i] * sc); s += `<g data-t="${(l.rest - iv[i]).toFixed(3)}" data-tip="${who(l)}: ${ms(iv[i])} ms, sapma ${f(Math.hypot(l.dx, l.dy), 1)} mm. Tıklayınca o ana gider." style="cursor:pointer"><rect x="0" y="${y - 3}" width="${w}" height="${rh}" fill="transparent"/><text x="0" y="${y + 9}" fill="#a7aeb8" font-size="12">${who(l)}</text><path d="M${x0} ${y}h${b - 4}a4 4 0 0 1 4 4v3a4 4 0 0 1-4 4h${-(b - 4)}z" fill="#338ced"/><text x="${x0 + b + 5}" y="${y + 9.5}" fill="#efefef" font-size="12">${ms(iv[i])}</text></g>`; });
    const xl = x0 + .65 * sc; return `<svg viewBox="0 0 ${w} ${26 + L.length * rh}" width="100%" role="img" aria-label="Kart başına süre, milisaniye">${s}<line x1="${xl}" x2="${xl}" y1="16" y2="${20 + L.length * rh}" stroke="#efefef" stroke-width="1" /><text x="${xl}" y="11" fill="#efefef" font-size="12" text-anchor="end">Sınır 650 ms</text></svg>`;
  };
  const sonuc = `<h2>Yarışma şartları</h2>
  <div class="kpi"><span>Kart dağıtma, en yavaş kart</span><b>${ms(worst)} ms</b><small>19 kartın hepsi, masada durana kadar</small>${ok(worst < .65, 'sınır 650 ms')}</div>
  <div class="kpi"><span>Deste değişimi</span><b>${f(sh.total)} s</b><small>Son karttan, yeni desteden ilk kart masada durana kadar</small>${ok(sh.total < 30, 'sınır 30 s')}</div>
  <div class="kpi"><span>Masa temizliği, 19 kart</span><b>${f(m.box)} s</b><small>Bütün kartlar sırasıyla kutuda olana kadar</small>${ok(m.box < 5, 'sınır 5 s')}</div>
  <div class="kpi"><span>Masa temizliği, 33 kart</span><b>${f(full.box)} s</b><small>7 oyuncuda 4’er, krupiyede 5 kart</small>${ok(full.box < 5, 'sınır 5 s')}</div>
  <div class="kpi"><span>İlk 16 kart</span><b>${f(m.deal16)} s</b><small>7 oyuncu ve krupiye, ikişer kart</small><span></span></div>
  <h2>Kart başına süre (ms)</h2>${bars()}
  <p class="note">İlk 16 kartta süre, bir önceki kartın durmasından bu kartın durmasına kadardır. Yolda aynı anda birkaç kart olduğu için çoğu aralık çok kısadır. Sonradan istenen kartlarda istek anından ölçülür. Resmi ölçüm tanımı yayımlanmadığı için bu tanım bir varsayımdır.</p>
  <h2>Önceki tasarımlarla karşılaştırma</h2>
  <div class="wrap"><table><tr><th></th><th>AKIŞ 01</th><th>ORBIT 01</th><th>ASTRA 04-S</th></tr><tr><td>En yavaş kart</td><td>${ms(worst)} ms</td><td>524 ms</td><td>530 ms</td></tr><tr><td>İlk 16 kart</td><td>${f(m.deal16)} s</td><td>4,93 s</td><td>7,43 s</td></tr><tr><td>Masa temizliği, 19 kart</td><td>${f(m.box)} s</td><td>2,58 s</td><td>4,74 s</td></tr><tr><td>Masa temizliği, 33 kart</td><td>${f(full.box)} s</td><td>4,27 s</td><td>–</td></tr><tr><td>Deste değişimi</td><td>${f(sh.total)} s</td><td>2,32 s</td><td>ölçülmedi</td></tr></table></div>
  <p class="note">Diğer iki tasarımın değerleri kendi raporlarındandır. Üç modelin fizik ayrıntısı farklıdır.</p>`;
  const row = r => { const v = r[1]; return v.error ? `<tr><td>${r[0]}</td><td colspan="5">hata</td></tr>` : `<tr><td>${r[0]}</td><td>${ms(v.gap)}</td><td>${ms(v.demand)}</td><td>${f(v.err, 1)}</td><td>${v.left ? '–' : f(v.clear)}</td><td>${v.ok ? '<span class="ok"><i>✓</i></span>' : '<span class="ok no"><i>✕</i></span>'}</td></tr>`; };
  const head = '<tr><th>Koşul</th><th>Dağıtım ms</th><th>İstek ms</th><th>Sapma mm</th><th>Temizlik s</th><th></th></tr>', good = r => r[1].ok;
  const test = `<h2>Tam el, zorlanmış koşullar</h2><p>${all.filter(good).length} / ${all.length} koşu bütün şartları sağladı. Her satır, baştan sona kesintisiz bir fizik koşusudur.</p>${X.failtext ? `<p>${X.failtext}</p>` : ''}
  <div class="wrap"><table>${head}${K.cases.map(row).join('')}</table></div>
  <details><summary>Rastgele malzeme ve sürtünmeyle ${K.random.length} koşu</summary><div class="wrap"><table>${head}${K.random.map(row).join('')}</table></div></details>
  <h2>Rastgele eller</h2><p>${X.pace.text}</p><h2>Tek kart ayırma</h2><p>${X.singulate.text}</p><h2>Deste değişimi</h2><p>${X.shoetext}</p>
  <h2>Diğer kontroller</h2><table class="l">${X.checks.map(c => `<tr><td>${c[0]}</td><td>${c[1]}</td></tr>`).join('')}</table>`;
  const li = a => '<ul>' + a.map(x => `<li>${x}</li>`).join('') + '</ul>';
  const tasarim = `<h2>Nasıl çalışır</h2>${li(X.how)}<h2>Tasarım değerleri</h2><table class="l">${X.design.map(c => `<tr><td>${c[0]}</td><td>${c[1]}</td></tr>`).join('')}</table>`;
  const sinir = `<h2>Bu kayıt neyi kanıtlamıyor</h2>${li(X.limits)}<h2>İlk yapılacak deneyler</h2>${li(X.next)}`;
  return { sonuc: ['Sonuç', sonuc], test: ['Testler', test], tasarim: ['Tasarım', tasarim], sinir: ['Sınırlar', sinir] };
}
