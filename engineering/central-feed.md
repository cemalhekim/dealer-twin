# ASTRA 03 · Merkezî besleme ve süre doğrulaması

Önceki sürüm. Güncel tasarım [ASTRA 04](astra-04.md). Buradaki süreler Epson için 100 m/s² uç ivmesi varsayar. Katalog çevriminden çıkan 52 m/s² ile en uzun aralık 710 ms olur.

26 Aralık 2026 · Epson GX10-C854S · 7 oyuncu · 19 kart

**Nominal simülasyonda 19 kartın tamamı 650 ms altında kaldı.** İlk kartın beslemesi dahil 16 kartın dağıtımı 14,91 saniyeden 9,78 saniyeye indi. Kazanç 5,13 saniye (%34,4). En uzun aralık 630 ms. Bu deney, planlanan hareketlerle elde edilen süreyi gösterir. Gerçek motor, valf ve kartlarla çevrim ölçümü yapılmadı.

[Oynatıcı](../out/exports/ASTRA-Blackjack.html) · [Tüm kartlar ve duyarlılık sonuçları](deal-sweep.csv) · [Yerleşim araştırması](plan-650ms.md)

Oynatıcıda **Kesit** düğmesi tablanın altını gösterir. **15 → 16** bölümünde kartın dönüşü 8,92–9,12 s arasında gerçekleşir. **Oyuncu** görünümünde tabla kapalıdır. **Deney raporu** her kartın süresini ve kontrol sonuçlarını içerir.

## Aynı turdaki fark

| Ölçüm | Önceki sürgü | Merkezî besleme |
|---|---:|---:|
| İlk kart, boş teslim yeri | 1.080 ms | 630 ms |
| 2–14, ardışık bırakma ortalaması | 849 ms | 610 ms |
| 15. kart | 1.890 ms | 610 ms |
| 16. kart | 900 ms | 610 ms |
| Ek kart, talep sonrası | 510–540 ms önceden hazır | 630 ms boş teslim yeri |
| 16 kart, ilk kart hazır | 14,33 s | 9,53 s |
| 16 kart, ilk besleme dahil | 14,91 s | 9,78 s |

Başlangıçtan ilk bırakmaya ve ek kart talebinden bırakmaya 250 ms besleme, 60 ms iniş, 20 ms vakum, 60 ms kaldırma, 230 ms taşıma ve 10 ms bırakma girer. Krupiyenin son talebi masada açma tamamlandığında başlar. İlk besleme bu sırada kolun geri dönüşüyle örtüşür.

2–16 için ölçüm iki bırakma arasındadır. Boş dönüş 230 ms, alış 140 ms, taşıma 230 ms, bırakma 10 ms. Sonraki kart hazırlanırken kol hareket eder. Karar süreleri kart çevrimine dahil değildir. Açma sırasında 8. kartın tekrar bırakılması yeni kart sayılmaz.

## Tasarım

- Aynı Epson kolu, tek vantuz, süpürge ve kutu korunur. Alış merkezi X = 0, Y = 150 mm. Vantuz 30 mm dikey hareket eder. Süpürgenin kutuya yaklaşmasını önlemek için bilek alışta −60° yönlenir. Toplama öncesinde eski yönüne döner.
- Sıralı tek hazne, karşılıklı rulolu kaset ve vakumlu asansör tabla altındadır. Boş başlangıçta kart 150 ms içinde 200 mm yatay ilerler, 100 ms içinde 82 mm yükselir. Asansörün yavaşlarken kartı tutması gerekir. Yerçekimi tek başına yeterli değildir.
- Devam eden dağıtımda kart 120 ms içinde kasete girer. 16. kart 200 ms'de 180° döner. 15. kart kalkıp asansör alt konuma dönmeden sonraki kart ileri gidemez. 120 ms çıkış ve 100 ms yükselişten sonra kartı kol alır. 16. kart 9,51 s'de hazırdır. 15. kart 9,47 s'de bırakılır, kol 9,70 s'de geri gelir. 190 ms hazırlık payı vardır.
- Açılıştan sonra boş teslim yeri yeni talebi bekler. İlave kart talebi gelmeden desteden kart ayrılmaz. 8. kartın 16. kartı açması MuJoCo temas deneyiyle modellenir. Temizlik önceki MuJoCo kaydından gelir. 19 kartın tüm köşeleri boşaltma anında ve tur sonunda kutunun içinde kaldı. 4,981 s temizlik süresi bu kayda aittir.

## Sınırlar ve hassasiyet

| Deneme | En uzun aralık | İlk 16 | 650 ms altı |
|---|---:|---:|---:|
| Temel, vakum 20 ms ve tahliye 10 ms | 630 ms | 9,78 s | 19/19 |
| Kol aktarım ivmeleri %70 | 640 ms | 9,90 s | 19/19 |
| Kol aktarım ivmeleri %60 | 670 ms | 10,22 s | 12/19 |
| Vakum 30 ms, tahliye 10 ms | 640 ms | 9,94 s | 19/19 |
| Vakum 30 ms, tahliye 20 ms | 650 ms | 10,10 s | 15/19 |

650 ms eşitlik halinde başarısız sayılır. Örnekleme 10 ms. Nominal en uzun aralığa yalnızca bir ek örnek sığar. İlk prototipte kart ayırma, vakum eşiği, asansör duruşu ve kartın keçe üstünde durma anı ayrı ölçülmeli.

[Üretici hızları](https://www.epson.eu/en_EU/products/robots/scara-robots/epson-gx10-c854s%2Crc800-b%2Cno-cable%2Crc%2B/p/61372) birleşik XY 11 m/s, J3 2,35 m/s ve J4 2.400°/s. Dağıtım kaydında sırasıyla 5,01 m/s, 0,802 m/s ve 1.174°/s görüldü. İvme varsayımları 100 m/s², 30 m/s² ve 22.000°/s². J1/J2 ayrı motor torkları, yük ataleti ve kontrolcünün yolu takip edebilmesi doğrulanmadı.

[H2W aktüatör](https://www.h2wtech.com/product/voice-coil-actuators/NCC20-15-027-1RC) için katalog stroku 50,8 mm. Tüm turda göreli hareket 43,91 mm. 1,8 g rijit kart için MuJoCo ters dinamik hesabında en yüksek yatay talep 0,147 N. 25 mm vantuz, 20 kPa basınç farkı, %25 etkin alan ve 0,4 sürtünme varsayımıyla en yüksek birleşik kullanım %24,8. Bu hesap kartın öngörülen yörüngesini girdi alır. Vakum kaçağını, esnemeyi, çift kartı veya gerçek sürücü tepkisini ölçmez.

Dört oyuncu kamera konumunda kapalı kartın dönüşü için köşe ışınları kontrol edildi. Oynatıcı ayrıca kart yüzünü yazılımla gizler. Gerçek kamera, yansımalar ve yayın güvenliği doğrulanmadı. 2.580 karede bağlantı ve erişim kontrolü yapıldı. Çakışma kontrolleri örneklenmiş yüzey, parça sınırları ve kart köşeleriyle sınırlıdır. Yeni besleme mekanizması kinematik bir tasarımdır. Üretim CAD'i veya kesintisiz tüm mekanizma temas çözümü yoktur.

## Tekrarlama

Depo kökünden mevcut Python ve Node bağımlılıklarıyla çalıştırın.

```sh
.venv/bin/python -m physics.deal_sweep
.venv/bin/python -m unittest discover -s tests
(cd gripper3d && npm run build && npm test)
```
