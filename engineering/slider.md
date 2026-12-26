# ASTRA 02 · Önceki sürgü tasarımı

Güncel [ASTRA 03 raporu](central-feed.md) ve [oynatıcı](../out/exports/ASTRA-Blackjack.html) artık merkezî beslemeyi kullanıyor. Aşağıdaki süreler önceki modeli anlatır.

[Eski 19 kartlık tur](https://github.com/cemalhekim/dealer-twin/blob/431dbf9/out/exports/ASTRA-Blackjack.html) aynı mühendislik ve oyuncu arayüzünde açılır. 15 → 16 için ikinci, masada açma için dördüncü bölümü seç. Ana sayfa, gripper ve player çıktılarının üçü de aynı kayıttan üretilir.

```sh
.venv/bin/python -m unittest discover -s tests
(cd gripper3d && npm ci && npm run build && npm test)
```

- Ana akış `physics/integrated.py`. Sürgü kayıtları ve keçe üstü açma deneyi ortak zaman çizelgesinde. Önceki F3 kaydından yalnızca taşıyıcının kapalı süpürge yerleşimi, masa geometrisi, hedef pozlar ve temizleme bölümü kullanılır. Eski çevirme bileşenleri aktif gövde listesinde yer almaz.
- Sabit istasyon arka kenara kelepçelenir. Vantuz erişimi için teleskopik mil varsayıldı. Gerçek parça, rijitlik ve çarpışmalar doğrulanmadı. 16. kart kapalı olarak 8'in üstüne 30 mm bindirilir. Keçe deneyinde 8'in açık bölümünden 95 mm kaldırma ve 45 mm yatay hareketle kart açılır. Bu tek koşunun sonucu, farklı kartlar ve sürtünmelerde tekrarlanabilirlik kanıtı değildir.
- Kart aktarımı ve boş dönüş `physics/joint_path.py` içinde tek eklem rotası izler. J1, J2 ve J4 aynı fazda ilerler. Z ve vantuz hareketleri yatay taşımayla örtüşür. Vantuz kalkarken 30 ms sonra sürgü dönebilir. Beslemenin son 80 ms'si vantuz yaklaşmasıyla örtüşür. Bırakma sinyalini izleyen örnekte boş dönüş başlar. 15. kart için 16. kartın beslemesi önceki taşıma ile örtüşür.
- Hazırlama ve taşıma ilk dağıtımda örtüşür. İki tur, hit, double, açma, krupiye çekişi ve temizlik oynatılır. Programlanan en uzun aralık 1,89 s. 650 ms hedefi sağlanmadı. 4,98 s temizlik eski ölçümdür. Yeni tasarımla kesintisiz bir fizik koşusu gerçekleştirilmedi.
- 3.070 karede kol, mil, vantuz ve süpürge bağlantı kontrolleri geçti. Temizlik sonrasında bilek bir tur geri sarılır. Çıktılar tek dosyadır. Eski F3 modeli için `node build.mjs --passive` ayrı bir referans üretir.

## GX10-C854S hareket süreleri

[Üretici verileri](https://www.epson.eu/en_EU/products/robots/scara-robots/epson-gx10-c854s%2Crc800-b%2Cno-cable%2Crc%2B/p/61372) ve [GX Rev.11](https://files.support.epson.com/far/docs/e_gx_robot_r11.pdf) s.476, 479 ve *3 dipnotu kullanıldı. PTP hızları birleşik XY 11 m/s, J3 2,35 m/s, J4 2400°/s. CP hareketinde yatay sınır 2 m/s. CP AccelS değeri PTP'ye uygulanmadı. PTP Accel 1–120 aralığında bir kontrolcü ayarıdır. Yük, mil yüksekliği ve atalet düzeltmeleri bulunur.

Her eklem rotasında sekiz kosinüs profili ve on altı S eğrisi için 1001 noktada hız ve ivme hesaplandı. Merkezcil ivme hesaba katıldı. 10 ms çözünürlükte kısa uygun profil seçildi. Alt süre 230 ms, son 140 ms'de kart alçalıyor. Dağıtımın son boş dönüşüne kadar 100 Hz örneklerde XY 7,40 m/s, J3 1,08 m/s, J4 2032°/s tepe hızları ölçüldü. J1 ve J2 ayrı tepe talepleri 617 ve 454°/s. Ayrı motor sınırları bilinmiyor. Teleskopik mil, kart tutuşu, tekilleştirme, tork, yük ataleti, gerçek kontrolcü yol üretimi ve oturma süresi doğrulanmadı. Bu çalışma donanım minimumunu belirlemez.

`.venv/bin/python -m physics.deal_sweep` ile [kart sürelerini](deal-sweep.csv) üret. Varsayılan ivmeler XY 100 m/s², J3 30 m/s², J4 22000°/s² olarak seçildi. Çarpan sadece aktarım profiline uygulanır. MuJoCo temas kayıtları ve sürgü programı sabittir.

| İvme çarpanı | Hazır ilk kartla 16 kart | Başlangıç beslemesi dahil |
|---|---:|---:|
| 0,5 | 17,64 s | 18,22 s |
| 1 | 14,33 s | 14,91 s |
| 1,5 | 13,36 s | 13,94 s |
| İvme kısıtı kaldırılmış | 12,84 s | 13,42 s |

İlk kartta 580 ms ön hazırlık, ek kartlarda talep öncesinde hazırlık var. Kart 2–16 için ardışık bırakmalar ölçülür. İvme kısıtı kalksa bile tekrarlayan beslemede iki alış arası en az 30 + 660 + 140 − 80 = 750 ms. Bu süre aynı mesafeye dağıtılan kartlar için bırakma aralığına da yansır. Ardı ardına farklı mesafelerde bırakma aralığı değişebilir. 650 ms için sürgü zamanlaması ve özel yarım besleme ayrıca kısalmalı.

## 649 ms kaydıyla karşılaştırma

Aynı 2–14. kartlarda ardışık vakum bırakmalarını karşılaştırdık. Eski kamlı kayıtta (`gripper3d/data/scenario.json`) her aralık 649 ms. Flip taşımayla örtüşüyordu. 4,40–4,41 s arasında bilek Z konumu 155,81 mm'den 228,97 mm'ye yükseliyor. 73,16 mm / 10 ms = 7,316 m/s. Bu değer üreticinin yayımladığı 2,35 m/s değerini aşıyor. Eski kayıtta yatay tepe 11,64 m/s.

| Ortalama bileşen, ms | Kamlı | İlk sürgü profili | S eğrisi seçeneği eklenince |
|---|---:|---:|---:|
| Dönüş | 155 | 298 | 282 |
| Hazırlık için ek bekleme | 0 | 0 | 6 |
| Alış ve kaldırma | 212 | 260 | 260 |
| Taşıma | 260 | 305 | 292 |
| Bırakma ve diğer | 22 | 10 | 10 |
| Toplam, yuvarlamadan önceki değerlerden | 649 | 873 | 849 |

Önceki profili `compose(optimize=False)` ile yeniden üretmek mümkün. Sürgü süresi taşıma ve dönüşle örtüşüyor. Önceki profilde normal kartlarda ek bekleme yoktu. Yeni profilde ortalama 6 ms. Hedefe ulaşmak için gidiş ve dönüş toplamı, 260 ms alış ve 10 ms bırakma sabitken ortalama 380 ms'nin altına inmeli. Besleme aralığının da ayrıca kısalması gerekiyor. Kontrolcüde izin verilen ivme değişim hızı bilinmiyor.

## İzole yarım besleme deneyi

Depo kökünden mevcut MuJoCo 4.1.0 ortamıyla çalıştır.

```sh
.venv/bin/python -m physics.slider
.venv/bin/python -m unittest tests.test_slider
(cd gripper3d && npm ci && npm run bench)
```

Oynatıcı `out/exports/ASTRA-Slider.html`, ham sonuçlar `out/slider/slider.json`. Kesit ve Yan görünümlerinde yakın duvar inceleme için kaldırılır. Oyuncu görünümü iki duvarı da gösterir. İlk 14 kart ana senaryonun planından alınan sabit referanslardır. MuJoCo kaydı iki hazır kartla başlar, 16. kart hücredeyken biter.

- Yüzü açık kartlar 88 mm boyunca ilerler. Hücre 90 × 65 × 3 mm. İlk kart tam beslenir. Yedi oyunculu elde 16. kartın ön kenarı hücreye 44 mm girer. Başka doluluklarda hedef sıra 2 × (oyuncu + 1). Otomatik tam tur yönlendirmesi henüz bağlanmadı.
- Vantuz 15. kartın açık yarısına iner. Dikey 95 mm hareketin ilk 3,2 mm'sinde yatay ilerleme yoktur. Ardından 26 mm ileri hareket eklenir. Son 40 mm dikey hareketle kart 135 mm yükselmiş olur. Diğer kartlar önce dikey olarak 110 mm kaldırılır. Duvar geçişinden önce başlayan son yükseliş yatay hareketle örtüşür. 16. karta poz komutu, kaynak veya dönüş motoru uygulanmaz.
- 1595 ms anında 15. kart merkezi 110 mm üzerindeyse ve 16. kartın yüz normali aşağı bakıyorsa son itiş başlar. Basamağa yaslanan kartın kalkık kenarının altına girilmemesi için sürgünün dönüşte kullandığı kaldırma ekseni 5 ms aralıkla arka kenar yüksekliğini takip eder. İdeal konum bilgisi gerçek sensör gerektirir. 3 mm'lik basamakta tutunma değişkendir.
- Nominal konum hatası 0,99 mm. 18 ana koşul ve 16 ara değer koşulunda tüm kartlar kapalı bitti. 32/34 koşul mekanik eşikleri geçti. İki koşulda sayısal temas gömülmesi 0,15 mm sınırını aştı (0,154 ve 0,153 mm). Deneyler ayar geliştirmede kullanıldı, bağımsız güvenilirlik ölçümü sayılmaz.
- Ön siper hücre tabanından 95 mm, karşı duvar 76 mm yükselir. Nominal dönüşte 16. kartın köşesi 126,5 mm yüksekliğe çıkar. Siper tek başına yeterli değildir. Ana oynatıcı oyuncu modunda 16. kartı alınana kadar gizler. Bu maske gerçek kamera görüntüsünü korumaz. Dört kamera mesafesinde 16. kartın sekiz köşesine uzanan ışınların ön siperi kesmesi kontrol edildi. Yansıma, başka kamera açıları ve canlı yayın güvenliği doğrulanmadı.
- Kartlar rijit, hareket eksenleri konum kontrollü ve vakum idealdir. Magazin yayı, kart tekilleştirme, motor ve kol dinamiği, duvar ile tüm takımın çarpışması ve kart esnemesi kapsam dışı. İlk kartı hazırlama, sonraki kartı yarıda durdurma ve dönüş dahil deney 2,1 s. Kart başına 650 ms şartını ölçmez.
