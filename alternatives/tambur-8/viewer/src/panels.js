// Turkish result panels. All numbers come from the embedded result files.
const f = (x, d = 2) => x == null ? '–' : x.toFixed(d).replace('.', ','), ms = x => x == null ? '–' : Math.round(x * 1000);
const ok = (v, t) => `<span class="ok ${v ? '' : 'no'}"><i>${v ? '✓' : '✕'}</i> ${t}</span>`;
export function panels(D) {
  const R = D.rec.round, m = R.metrics, L = R.lays, X = D.results, F = D.rec.full.metrics, rest = L.map(l => l.rest);
  const iv = L.map((l, i) => l.kind === 'initial' ? l.rest - (i ? rest[i - 1] : R.t_start) : l.rest - l.req);
  const who = l => (l.seat < 7 ? `${l.seat + 1}. oyuncu` : 'Krupiye') + `, ${l.k + 1}. kart`, worst = Math.max(...iv), K = X.robust, all = [...K.cases, ...K.random];
  const bars = () => {
    const w = 372, rh = 19, x0 = 118, sc = (w - x0 - 12) / .65; let s = '';
    L.forEach((l, i) => { const y = 20 + i * rh, b = iv[i] * sc; s += `<g data-t="${(l.rest - iv[i]).toFixed(3)}" data-tip="${who(l)}: ${ms(iv[i])} ms, sapma ${f(Math.hypot(l.err_t, l.err_r), 1)} mm. Tıklayınca o ana gider." style="cursor:pointer"><rect x="0" y="${y - 3}" width="${w}" height="${rh}" fill="transparent"/><text x="0" y="${y + 9}" fill="#a7aeb8" font-size="12">${who(l)}</text><path d="M${x0} ${y}h${b - 4}a4 4 0 0 1 4 4v3a4 4 0 0 1-4 4h${-(b - 4)}z" fill="#338ced"/><text x="${x0 + b + 5}" y="${y + 9.5}" fill="#efefef" font-size="12">${ms(iv[i])}</text></g>`; });
    const xl = x0 + .65 * sc; return `<svg viewBox="0 0 ${w} ${26 + L.length * rh}" width="100%" role="img" aria-label="Kart başına süre, milisaniye">${s}<line x1="${xl}" x2="${xl}" y1="16" y2="${20 + L.length * rh}" stroke="#efefef" stroke-width="1" /><text x="${xl}" y="11" fill="#efefef" font-size="12" text-anchor="end">Sınır 650 ms</text></svg>`;
  };
  const kpi = (t, v, s, o = '<span></span>') => `<div class="kpi"><span>${t}</span><b>${v}</b><small>${s}</small>${o}</div>`;
  const sonuc = `<h2>Yarışma şartları</h2>
  ${kpi('Kart dağıtma, en yavaş kart', ms(worst) + ' ms', '19 kartın hepsi, masada durana kadar', ok(worst < .65, 'sınır 650 ms'))}
  ${kpi('Deste değişimi', f(X.shoe.total) + ' s', 'Eski kartlar atılır, yeni desteden ilk kart masaya konur', ok(X.shoe.total < 30, 'sınır 30 s'))}
  ${kpi('Masa temizliği, 19 kart', f(m.clear) + ' s', 'Son kart açıklığın altına inene kadar', ok(m.clear < 5, 'sınır 5 s'))}
  ${kpi('Masa temizliği, 33 kart', f(F.time) + ' s', '7 oyuncuda 4’er, krupiyede 5 kart, tek geçiş', ok(F.time < 5, 'sınır 5 s'))}
  ${kpi('İlk 16 kart', f(m.deal16) + ' s', '7 oyuncu ve krupiye, ikişer kart')}
  <h2>Kart başına süre (ms)</h2>${bars()}
  <p class="note">İlk 16 kartta süre, bir önceki kartın durmasından bu kartın durmasına kadardır. Sonradan istenen kartlarda istek anından ölçülür. Resmi ölçüm tanımı yayımlanmadığı için bu tanım bir varsayımdır. Uzun çubuk, tamburun besleyiciden sekiz yeni kart aldığı tek duruştur.</p>
  <h2>Önceki tasarımlarla karşılaştırma</h2>
  <div class="wrap"><table><tr><th></th><th>TAMBUR 8</th><th>ORBIT 01</th><th>ASTRA 04-S</th></tr><tr><td>En yavaş kart</td><td>${ms(worst)} ms</td><td>524 ms</td><td>530 ms</td></tr><tr><td>İlk 16 kart</td><td>${f(m.deal16)} s</td><td>4,93 s</td><td>7,43 s</td></tr><tr><td>Masa temizliği</td><td>${f(m.clear)} s</td><td>2,58 s</td><td>4,74 s</td></tr><tr><td>Deste değişimi</td><td>${f(X.shoe.total)} s</td><td>2,32 s</td><td>ölçülmedi</td></tr></table></div>
  <p class="note">Diğer iki tasarımın değerleri kendi raporlarındandır. Modellerin fizik ayrıntısı farklıdır. TAMBUR 8’in deste değişimi süresine masadaki kartların toplanması ve ilk kartın konması da dahildir.</p>`;
  const row = r => { const v = r[1]; return v.error ? `<tr><td>${r[0]}</td><td colspan="5">hata</td></tr>` : `<tr><td>${r[0]}</td><td>${ms(v.gap)}</td><td>${ms(v.demand)}</td><td>${f(v.err, 1)}</td><td>${v.left ? `${v.left} kart kaldı` : f(v.clear)}</td><td><span class="ok ${v.ok ? '' : 'no'}"><i>${v.ok ? '✓' : '✕'}</i></span></td></tr>`; };
  const head = '<tr><th>Koşul</th><th>Dağıtım ms</th><th>İstek ms</th><th>Sapma mm</th><th>Temizlik s</th><th></th></tr>';
  const test = `<h2>Tam el, zorlanmış koşullar</h2><p>${all.filter(r => r[1].ok).length} / ${all.length} koşu bütün şartları sağladı. Her satır, baştan sona kesintisiz bir fizik koşusudur.</p>
  <div class="wrap"><table>${head}${K.cases.map(row).join('')}</table></div>
  <details><summary>Rastgele malzeme, sürtünme ve robot değerleriyle ${K.random.length} koşu</summary><div class="wrap"><table>${head}${K.random.map(row).join('')}</table></div></details>
  <h2>Rastgele eller</h2>${X.pace.map(p => `<p>${p}</p>`).join('')}
  <h2>Kart toplama</h2><div class="wrap"><table><tr><th>Masadaki kart</th><th>Koşul</th><th>Süre s</th><th>Kalan</th></tr>${X.clear.map(s => `<tr><td>${s.n}</td><td>${s.note || 'normal'}</td><td>${f(s.time)}</td><td>${s.left}</td></tr>`).join('')}</table></div>
  <p class="note">Son üç satır bilerek bozulmuş koşuldur: dudak keçeye değmezse kartlar altından kayar.</p>
  <h2>Tek kart ayırma</h2><p>${X.singulate}</p>
  <h2>Diğer kontroller</h2><table class="l">${X.checks.map(c => `<tr><td>${c[0]}</td><td>${c[1]}</td></tr>`).join('')}</table>`;
  const li = a => '<ul>' + a.map(x => `<li>${x}</li>`).join('') + '</ul>';
  const tasarim = `<h2>Nasıl çalışır</h2>${li(X.how)}<h2>Tasarım değerleri</h2><table class="l">${X.design.map(c => `<tr><td>${c[0]}</td><td>${c[1]}</td></tr>`).join('')}</table>`;
  const sinir = `<h2>Bu kayıt neyi kanıtlamıyor</h2>${li(X.limits)}<h2>İlk yapılacak deneyler</h2>${li(X.next)}`;
  return { sonuc: ['Sonuç', sonuc], test: ['Testler', test], tasarim: ['Tasarım', tasarim], sinir: ['Sınırlar', sinir] };
}
