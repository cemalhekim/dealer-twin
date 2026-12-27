import { schedule } from "./stack03.js";
export function panels({ rec }) {
  const fmt = (n) => n.toFixed(2).replace(".", ",") + " sn";
  const jump = (k, t, cam, text) =>
    `<button style="text-align:left;color:#5ed7cb;padding:7px 0;display:block" data-t="${t}" data-scene="${k}" data-cam="${cam}">▶  ${text}</button>`;
  const stat = (key, v, note) =>
    `<div class="kpi"><span>${key}</span><b>${v}</b><small>${note}</small></div>`;
  const data = (k) => {
    const r = rec[k],
      start = (r.n - 1) / r.fps,
      j = schedule(r.plan, start);
    return {
      start,
      j,
      end: j.at(-1).stacked,
      t0: r.t_clear ?? r.metrics.t0,
      clear: r.metrics.clear ?? r.metrics.time,
    };
  };
  const a = data("round"),
    b = data("full"),
    f = b.j.find((j) => j.flip);
  const report = (q) =>
    stat("Masa boş", fmt(q.clear), "Toplama komutundan yüzeyin boşalmasına") +
    stat(
      "Tek sütun hazır",
      fmt(q.end - q.t0),
      "Aynı komuttan son kartın yerleşmesine",
    ) +
    stat("İstifleme", fmt(q.end - q.start), "Sıralı eksen hareketi tahmini");
  return {
    sonuc: [
      "İstif",
      `<h2>Kartların yolunu izle</h2>
${jump("full", 0.15, "kutu", "33 kartı süpür")}
${jump("full", b.start, "istif", "Vakumla tek tek al")}
${f ? jump("full", f.transfer, "kaset", "Ters kartı çevir") : ""}
${jump("full", b.end + 0.6, "kaset", "33 kartlık sütunu incele")}
${jump("round", a.end + 0.6, "kaset", "19 kartlık sütunu incele")}
<h2>33 kart · ${b.j.filter((q) => q.flip).length} ters</h2>${report(b)}
<h2>19 kart · ${a.j.filter((q) => q.flip).length} ters</h2>${report(a)}
<p class="note">Süpürme MuJoCo kaydıdır. İstifleme hareket planıdır. Vakum, kavrama, algılama ve mekanik toleranslar henüz doğrulanmadı.</p>`,
    ],
    sistem: [
      "Mekanizma",
      `<h2>01 · Geçici tepsi</h2><p>Kartlar geniş tepsiye iner. Kol durunca yüzeylerin örtüşmesine göre üstte kalan kart seçilir.</p><h2>02 · İki vakum ucu</h2><p>Başlık kartı kaldırır ve uzun kenarını kasetle hizalar. Gerçekte kamera ve çift kart kontrolü gerekir.</p><h2>03 · Yön kontrolü</h2><p>Ters kartın iki kısa kenarı tutulur. Tabla 39 mm iner, vakum başlığı çekilir ve çeneler 180° döner.</p><h2>04 · Tek kaset</h2><p>Tüm kartların baskılı yüzü yukarı bakar. Taban her kartta 0,30 mm iner. Kaset 48 kartla sınırlı. Sonraki süpürme öncesi boşaltılmalı.</p><p class="note">Kartların oyun sırası korunmaz. Karıştırma ve dağıtıcıya geri yükleme kapsam dışı.</p>`,
    ],
    kart: [
      "Sıra",
      `<h2>33 kart · alma sırası</h2><p>Kartı izlemek için satıra tıkla.</p>${b.j.map((j) => jump("full", j.begin, "istif", j.n + 1 + "  /  " + rec.full.cards[j.i].id + "  ·  " + (j.flip ? "Çevir" : "Doğrudan"))).join("")}`,
    ],
  };
}
