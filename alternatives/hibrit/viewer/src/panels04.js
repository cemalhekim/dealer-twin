export function panels({ data, rec }) {
  const start = (rec.full.n - 1) / rec.full.fps;
  const go = (s, t, cam, label) =>
    `<button style="text-align:left;color:#5ed7cb;padding:7px 0;display:block" data-t="${t}" data-scene="${s}" data-cam="${cam}">▶  ${label}</button>`;
  const stat = (key, v, note) =>
    `<div class="kpi"><span>${key}</span><b>${v}</b><small>${note}</small></div>`;
  const common =
    '<p class="note">33 kart · 63 × 88 mm. A ve B aynı MuJoCo süpürme kaydı ile başlıyor. Tepsideki hareketler ve paket kavrama şematiktir.</p>';
  return {
    cam: [
      "Çeneler",
      `<h2>A · Tek kamla hizalama</h2><p>Alçak tepsi kartların dönmesini önler. Yan iticiler kartları ortalar. Bir çift çene üç farklı açıyla kapanır.</p>
 ${go("cam", start + 0.15, "tepsi", "Ön merkezlemeyi incele")}
 ${go("cam", start + 1.93, "agiz", "Son sıkıştırma")}
 ${go("jam", start + 2.25, "tepsi", "Sürtünme artınca ne oluyor?")}
 ${stat("Tepsiye toplama", "2,385 s", "Örnek koşu · 7 farklı yerleşimde ters kart yok")}
 ${stat("İdeal açı hesabı", "33 / 33", "Sıfır sürtünme ve bağımsız katman varsayımı")}
 <h2>Başlıca risk</h2><p>Bir kart çapraz sıkışınca diğerlerinin hizalanması da duruyor. Bu düzen tek başına güvenilir görünmüyor.</p>${common}`,
    ],
    belt: [
      "Bant",
      `<h2>B · Bant ve merdane</h2><p>Kartlar geniş tepside birikir. Yan kılavuzlar ve baskı merdanesi kartları 92 mm ağızdan kısa kenar doğrultusunda kasete aktarır.</p>
 ${go("belt", start + 0.3, "agiz", "Merdaneyi incele")}
 ${go("belt", start + 3, "tepsi", "Tek sütunu gör")}
 ${stat("İdeal eşzamanlı hesap", "4,901 s", "1,4 m/s · 33 kart · güven payı 99 ms")}
 ${stat("200 ms ek gecikme", "5,101 s", "Hedef aşılır")}
 <h2>Önemli fark</h2><p>Görüntüde besleme kol park edince başlar. Hesapta ilk kart gelir gelmez işleme başlanır. Tekilleştirme ve hizalama için gerekli gerçek süre bilinmiyor.</p>${common}`,
    ],
    packet: [
      "Paket",
      `<h2>C · Tek SCARA ile paket alma</h2><p>Süpürge yerine başlık altında biriken kartları tutan iki dil kullanılır. Her el bir paket olarak alınır. Krupiye iki durak, oyuncular yedi durak. Tek seferde kasete boşaltılır.</p>
 ${go("packet", 0.32, "yakin", "İlk paket")}
 ${go("packet", data.motion.steps[3].at + 0.1, "ust", "Krupiye bölgesi")}
 ${go("packet", 4.99, "el", "Kasete bırakma")}
 ${stat("Yatay hareket", "1,644 s", "Hesaplanmış SCARA rotası")}
 ${stat("300 ms / durak", "4,544 s", "200 ms boşaltma dahil")}
 ${stat("400 ms / durak", "5,444 s", "Hedef aşılır")}
 <h2>İlk prototip adayım</h2><p>Kartlar masada zaten gruplanmış durumda. Kritik test, ince dilin alttaki kartı kaçırmadan ve keçeyi zedelemeden girmesi.</p>${common}`,
    ],
    jam: [
      "Sıkışma",
      `<h2>A · Sürtünme deneyi</h2><p>Aynı 33 kart ve aynı üç çene açısı kullanıldı. Etkin sürtünme katsayısı 0,05 olunca çapraz kartlar çene aralığını açık tutuyor.</p>
 ${stat("Son açıklık", "108,2 mm", "Hedef 64 mm")}
 ${stat("Açı bakımından sığan", "1 / 33", "67 × 91 mm kaset")}
 ${go("jam", start + 2.2, "tepsi", "Sıkışmayı incele")}
 ${go("cam", start + 2.2, "tepsi", "İdeal sonuçla karşılaştır")}
 <p>Bu bir geometrik sürtünme hesabıdır. Gerçek kartların esnemesi, kilitlenmesi ve üst üste kayması ölçülmedi.</p>${common}`,
    ],
  };
}
