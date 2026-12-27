export function panels({ rec, results }) {
  const r = rec.round,
    m = r.metrics,
    shoe = rec.shoe.metrics,
    full = rec.full.metrics;
  const f = (v) => (v == null ? "—" : v.toFixed(3).replace(".", ",") + " sn");
  const intervals = r.lays.map((l, i) =>
    Math.round(
      1000 *
        (l.rest -
          (l.kind === "initial"
            ? i
              ? r.lays[i - 1].rest
              : r.t_start
            : l.req)),
    ),
  );
  const item = (name, value, note) =>
    `<div class="kpi"><span>${name}</span><b>${value}</b><small>${note}</small></div>`;
  const resultsPane = `<h2>Yedi oyuncu · 19 kart</h2>
${item("İlk 16 kart", f(m.deal16), "Hazne dolu ve ilk kart hazır")}
${item("En uzun kart aralığı", Math.max(...intervals) + " ms", "Açılışta ardışık duruşlar, sonrasında istekten duruşa")}
${item("Masa boşaldı", f(m.clear), "Toplama komutundan itibaren")}
${item("Sonraki ele hazır", f(m.cycle_ready), "Kolun geri dönüşü dahil")}
${item("Hazne değişimi", f(shoe.total), "İlk kartla birlikte " + f(shoe.first_card))}
${item("33 kart toplama", f(full.time), "Örnek koşuda yüzeyde kalan kart sayısı " + full.left)}
<h2>127 farklı oturma düzeni</h2>
${item("En uzun açılış aralığı", results.slow + " ms", "650 ms sınırına ulaşan veya aşan düzen sayısı " + results.failed)}
<h2>Deney sınırları</h2><p>0,15 mm dudak boşluğunda 16 kart masada kaldı. Çok sert kartta 19,56 mm sapma görüldü.</p><p class="note">Oturma düzenleri hareket hesabıdır. Dört sahne MuJoCo kayıtlarıdır. Robot torku tahmini bir modelden gelir. Donanımda doğrulanmadı.</p>`;
  const jump = (t, txt) =>
    `<button style="text-align:left;color:#5ed7cb;padding:6px 0" data-t="${t}">▶ ${txt}</button>`;
  return {
    sonuc: ["Sonuç", resultsPane],
    masa: [
      "Masa",
      `<h2>Orijinal tabla korunur</h2><p>Turkuaz kenar, 16 mm kalınlığındaki sökülebilir üst katmanı gösterir. Kart çevirme kanadı bu katmanda döner.</p>
${jump(r.t_reveal - 0.1, "Kapalı kartın açılması")}
<p>Kanat kamerasını seç. Kolun yeni karta başlaması için 550 ms beklenir. Açma başlangıcından yeni kartın durmasına kadar toplam ${Math.round(1000 * (r.lays.at(-1).rest - r.t_reveal))} ms geçer.</p><h2>Bağımsız arka konsol</h2><p>Robot, iki hazne yuvası ve alıcı kutu kendi ayakları üzerinde durur. Masanın arkasında en az 470 mm gerekir. Bakım alanı ayrıca bırakılmalıdır.</p>
${jump(r.t_clear - 0.2, "Yarım halkayla toplama")}
<p>Arka kutu kamerasından kartların düz kenarı geçip kutuya inişini izle. Açık kutu ve hareketli parçalar için saha koruması henüz tasarlanmadı.</p><p class="note">Üst katman bağlantıları, vakum hattı ve tahrik şematik. Kol geometrisi üretici CAD modeli değildir.</p>`,
    ],
    kart: [
      "Kartlar",
      `<h2>Bir karta tıklayarak izle</h2><table><tr><th>Sıra</th><th>Konum</th><th>Süre</th></tr>${r.lays.map((l, i) => `<tr data-t="${l.rest - intervals[i] / 1000}"><td>${i + 1}</td><td>${l.seat === 7 ? "Krupiye" : l.seat + 1 + ". oyuncu"}${!l.up ? " · kapalı" : ""}</td><td>${intervals[i]} ms</td></tr>`).join("")}</table>`,
    ],
  };
}
