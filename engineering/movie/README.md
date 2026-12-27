# Dealer Twin · Sekiz mekanizmayı izle

[48 saniyelik MP4](../../out/exports/Dealer-Twin-8-Tasarim.mp4) · [Etkileşimli 3D oynatıcı](../../alternatives/hibrit/ana-goruntuleyici/ROBOT-KRUPIYE.html) · [Performans incelemesi](../caner-review.md)

İlk üç saniyede genel görünümü, sonraki üç saniyede seçilen mekanizmayı görürsün. Hareketleri takip etmek için görüntüleri farklı hızlarda oynattık. Çevrim sürelerini karşılaştırmak için performans raporunu kullan. Görüntüler simülasyondan alınmıştır.

| Başlangıç | Tasarım | Yakından izle |
|---|---|---|
| 00:00 | ASTRA 02 | Kanadın kartı kaldırıp ters çevirmesi |
| 00:06 | ASTRA 03 | Masa altındaki döner kaset ve asansör |
| 00:12 | ASTRA 04-S | Mekik ile vakumlu başlığın sıralaması |
| 00:18 | ASTRA 04-L | Robot dönüşüyle örtüşen asansör hareketi |
| 00:24 | ORBIT 01 | Hareketli hazne ve çıkış merdaneleri |
| 00:30 | TAMBUR 8 | Dönen vakum pedlerinin sırayla kart bırakması |
| 00:36 | AKIŞ 01 | Yüzey kaldırıldığında görünen kart yolları |
| 00:42 | HİBRİT | SCARA ile kart dağıtımı ve yarım halkayla toplama |

## Etkileşimli izleme

HTML dosyasını indirip güncel bir tarayıcıda aç. Karşılaştırma ekranında bir model seç. Zaman çizgisinden ileri veya geri gidebilir, hareketi durdurabilir ve kamerayı değiştirebilirsin. ASTRA için 15 → 16 geçişi ve kesit görünümü kartın nasıl çevrildiğini gösterir. Hibritin hazne değişimini görmek için Hibrit oynatıcısında deste değişimi kaydını seç.

## MP4 üretimi

Depo kökünden Node, Chrome ve FFmpeg ile çalıştır. macOS dışındaki sistemlerde CHROME ortam değişkenini Chrome çalıştırılabilir dosyasına ayarla. İşlem, sekiz yerel 3D sahneyi örnekleyip geçici JPEG karelerini out/movie içinde tutar. Sonuç 1280 × 720, 24 kare/s, sessiz H.264 videodur.

```sh
npm ci --prefix engineering/movie --ignore-scripts
node engineering/movie/render.mjs
```
