import { schedule } from "./stack.js";
export function panels({ rec, results }) {
  const n = (x, d = 2) => x.toFixed(d).replace(".", ","), s = (x) => n(x) + " s", ms = (x) => Math.round(x) + " ms";
  const kpi = (a, b, c) => `<div class="kpi"><span>${a}</span><b>${b}</b><small>${c}</small></div>`;
  const jump = (k, t, cam, text) => `<button style="text-align:left;color:#5ed7cb;padding:7px 0;display:block" data-t="${t}" data-scene="${k}" data-cam="${cam}">▶  ${text}</button>`;
  const st = (k) => { const r = rec[k], a = (r.n - 1) / r.fps, j = schedule(r.plan, a); return { a, j, end: j.at(-1).stacked, t0: r.t_clear ?? r.metrics.t0 }; };
  const R = rec.round, F = rec.full, a = st("round"), b = st("full"), m = R.metrics, q = results.scan, w = q.kutle.find((x) => x.m === 1.6 && x.scale === 0.72);
  const lim = Math.max(...q.makine.filter((x) => x.over === 0).map((x) => x.T)), bad = q.makine.find((x) => x.T > lim);
  const tum = (k) => { const v = results.tumble.filter((x) => x.kind === k); return `${v.filter((x) => x.deck).length} / ${v.length}`; };
  const names = (l) => (l.seat === 7 ? "Krupiye" : l.seat + 1 + ". oyuncu");
  return {
    sonuc: ["Sonuç", `<h2>Tam el, 7 oyuncu, 19 kart</h2>
${kpi("En yavaş kart", ms(m.worst), "Hedef 650 ms altı")}
${kpi("127 oturma düzeninde en yavaş", ms(w.worst), "Yalnız 1 ve 7 doluyken")}
${kpi("İlk 16 kart", s(m.deal16), "Komuttan son bırakmaya")}
${kpi("Masa boş", s(m.clear), "Hedef 5 s altı, 33 kartta " + s(F.metrics.time))}
${kpi("19 kart tek deste", s(a.end - a.t0), "Toplama komutundan, yeni el sürerken")}
${kpi("33 kart tek deste", s(b.end - b.t0), "Hibrit 03'te 56,76 s")}
<h2>İzle</h2>${jump("round", R.t_start, "genel", "Dağıtım")}${jump("round", R.t_start + 2, "besleme", "Makineden kart alışı")}${jump("round", R.t_reveal, "krupiye", "Kapalı kartın açılması")}${jump("round", R.t_clear, "ust", "Süpürme")}${jump("round", a.a + 3, "istif", "İstifleme")}${jump("full", 0.15, "kutu", "33 kartı topla")}
<p class="note">Süpürme, düşüş ve kapalı kartın açılması MuJoCo fizik kaydıdır. Dağıtım, kart besleme ve istifleme hareket hesabıdır. Donanım denenmedi.</p>`],
    makine: ["Kart makinesi", `<h2>ARRISE makinesinden istenenler</h2><ul>
<li>Kart çekildikten sonra sıradaki kart en geç <b>${lim} ms</b> içinde ağızda olmalı. ${bad.T} ms olursa en yavaş kart ${ms(bad.worst)} olur.</li>
<li>Kart kısa kenarı önde ve hep aynı yüzle çıkmalı. Hangi yüz olduğu fark etmez, kaset gerektiğinde çevirir.</li>
<li>Ağız, masanın ortasındaki yuvaya 273 mm uzakta. Kanal 91 mm adımlarla uzatılabilir.</li>
<li>Makine bu yerleşimde en çok 200 mm yüksek olabilir.</li></ul>
<h2>Makine yavaşsa</h2><div class="wrap"><table><tr><th>Sıradaki kart</th><th>En yavaş kart</th><th>16 kart</th><th>650 ms aşan düzen</th></tr>${q.makine.filter((x) => [0, 300, 400, 450, 500, 600].includes(x.T)).map((x) => `<tr><td>${x.T} ms</td><td>${ms(x.worst)}</td><td>${s(x.deal16 / 1e3)}</td><td>${x.over} / 127</td></tr>`).join("")}</table></div>
<p class="note">Makinenin modeli, ölçüsü ve hızı bilinmiyor. Görüntüdeki beyaz kutu yalnız yer tutar.</p>`],
    toplama: ["Toplama", `<h2>Nasıl toplanıyor?</h2><p>Yarım halka bütün kartları tek geçişte 16 mm derin tepsiye iter. Tepsi sığ olduğu için kart takla atmaz. 19 ve 33 kartlık beş koşuda kartların hepsi yüzü yukarı kaldı. Hibrit 03'ün ters kart çeviricisi bu yüzden kalktı.</p><p>Ardından küçük XY taşıyıcı kartları tek tek desteye koyar. Robot bu sırada yeni eli dağıtabilir.</p>
<h2>Tambur ya da eğik oluk olur mu?</h2><div class="wrap"><table><tr><th>Denenen</th><th>Düzgün deste çıkan koşu</th></tr><tr><td>Dönen tambur, 4 tur</td><td>${tum("drum")}</td></tr><tr><td>Titreşimli eğik oluk, 95 mm ağız</td><td>${tum("chute")}</td></tr><tr><td>Titreşimli eğik oluk, 68 mm ağız</td><td>${tum("chute68")}</td></tr></table></div><p>Tambur kartların bir kısmını ters çevirir. Olukta kartlar ağızda birbirini kilitler.</p><p class="note">Bu deneme sert kart modeliyle yapıldı. Oluk koşularında birkaç kart sayısal hatayla modelin dışına çıktı, yine de kalanlar da dizilmedi.</p>`],
    kart: ["Kartlar", `<h2>Kart süreleri</h2><div class="wrap"><table><tr><th>Kart</th><th>Yer</th><th>Süre</th></tr>${R.lays.map((l, i) => `<tr><td>${i + 1}</td><td><button data-t="${Math.max(0, l.rest - 0.4)}" data-scene="round" data-cam="genel" style="color:#5ed7cb">${names(l)}</button></td><td>${ms(m.times[i])}</td></tr>`).join("")}</table></div><p class="note">İlk kart komuttan, 2–16 önceki bırakmadan, ek kartlar istekten sayılır.</p>`],
  };
}
