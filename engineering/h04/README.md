# Hibrit 04 · İkinci robot olmadan kart toplama

[Üç mekanizmayı izle · 31 sn](../../out/exports/Hibrit-04.mp4) · [Çevrimdışı 3D karşılaştırma](../../out/exports/Hibrit-04.html) · [Hibrit 03](../h03/README.md)

**Önce C'nin tek duraklı prototipini yapardım.** Kartlar oyuncuların önünde zaten küçük gruplar hâlinde ve yüzleri yukarı. Gruplar karışmadan aynı SCARA ile alınıp biriktirilebilirse ayrı bir XY robot, vakum başlığı, geniş kutu ve ters kart çeviricisi kalkıyor. Karmaşıklık uçtaki toplama diline ve tutuculara taşınıyor. C yalnızca kartların tamamı açıldıktan sonra çalışabilir. Hiçbir seçenek için donanımda beş saniyede bitirme kanıtı yok.

| Seçenek | Masaya eklenen | 33 kartta bulgu | Karar |
|---|---|---|---|
| [A · Çeneler](jog.md) | 16 mm derinlikte tepsi, ön iticiler ve kamlı çene | Yüzey 2,385 s'de boş, hizalama bu süreye dahil değil. Etkin μ=0,05'te 33 karttan yalnız 1'i kaset açısına sığıyor. | Bağımsız çözüm olarak ele. Küçük son düzeltmelere uygun olabilir. |
| [B · Bant](belt.md) | Sığ tepsi, tekilleştirici, bant ve baskı merdanesi | İdeal eşzamanlı akış 4,901 s. Giriş 200 ms daha gecikirse 5,101 s. | Mevcut başlık korunacaksa yedek deney. |
| [C · Paket](packet.md) | Küçük arka kaset ve başlık altında 140 × 170 mm toplama ağzı | XY hareketi 1,644 s. Durak başına 300 ms ve son boşaltmaya 200 ms ayrılırsa 4,544 s. | Keçe üzerinde alma ve hasar deneyiyle başla. |
| [Hibrit 03](../h03/README.md) | Geniş kutu, ilave portal ve çevirici | 2,349 s'de masa boş, kinematik planda 56,762 s'de tek sütun hazır. | Ters kartı bağımsız düzeltebilen referans. |

**Oynatıcı** C ile açılır. Üstten A, B, C veya A'nın sıkışma koşulunu seçin. Sağdaki bağlantılar yakın çekimlere gider. Aynı 33 kart kullanılıyor. Simülasyon toplama anına odaklanıyor. Önceki dağıtım, el bölme ve hazne değişimi [Hibrit 03'te](../../out/exports/Hibrit-03.html) duruyor. Bu çalışma, karıştırıcıya otomatik iade veya birden fazla el için boşaltma çözümü içermiyor.

## Serbest düşüş gerçekten gerekli mi?

Üç araştırma kolunda önce eski kaydı inceledik. [İlk kenar geçişinde](belt.json) 19 ve 33 kartlık iki koşudaki 52 kartın hepsi baskılı yüzü yukarı geçti. 210 mm derinliğe düşen 33 karttan biri döndü. Bu sonuç hazır hizalanmış kartın yönünü korumaya öncelik vermemizin nedeni. [Oyun sırasında kartları toplama sırası](https://www.vegas-aces.com/learn/deal-blackjack-06-taking-paying-bets/) sonradan elin incelenmesini etkileyebilir. Önerilen sıra ve karıştırma öncesi kayıtlar ayrıca stüdyoyla netleştirilmeli.

[H04 fizik modeli](../../alternatives/hibrit/hibrit/h04.py) süpürge ve SCARA yolunu koruyup alıcı tabanı yükseltiyor. Aynı başlangıçla MuJoCo'da ölçülen son kareler aşağıda. A ve B için bu aşamaya kadar ortak tepsi kullanıldı. Kart yönünü korumak için bu koşularda ek bir tavan kullanılmadı.

| Düşüş | Masayı boşaltma | Ters kart | Yataydan belirgin sapmış kart |
|---|---:|---:|---:|
| 16 mm | 2,385 s | 0 | 0 |
| 32 mm | 2,376 s | 0 | 0 |
| 55 mm | 2,401 s | 0 | 1 |

Belirgin sapma için merkez parçasının düşey normal bileşeninin mutlak değeri 0,98 altı kullanıldı. 16 mm seçimi düşüşü en aza indiriyor. 33 kartın nominal 9,9 mm yığınına 6,1 mm pay kalıyor. [Altı ek yerleşimde](repeat.json) masa 2,391–2,407 s'de boşaldı. Her birinde 33 kart da yüzü yukarı kaldı. Katı sınırların sayısal aşılması en çok 0,088 mm. Bunlar aynı kart malzemesi ve aynı simülasyondaki yedi koşudur. 33 kartlık yerleşim dağıtımdan gelmiyor. Kartlar hedef noktalarına 1 mm ve 0,01 rad standart sapmayla yerleştiriliyor. Farklı sürtünme ve kıvrımlarda garanti sağlamaz.

## Süreleri ve görüntüyü ayırmak

- **A** · Çene açıları 45°, 135°, 90°. İlk merkezleme ve katmanların birbirinin üzerine çıkması varsayılıyor. [Geometrik model](prepare.py) 16 mm tepside ölçülen açılarla sıfır sürtünmede 33/33, etkin μ=0,05'te 1/33 uygun yön buluyor. Geçiş keskin. Aynı açılarda μ=0,026'ya kadar 33/33, μ=0,027'den itibaren 1/33 çıkıyor. μ ölçülmedi. [Diğer deney](jog.md) kenara ilk geliş açılarını kullandığından aynı katsayıda 2/33 veriyor. İki durumda da tam el başarısız. Sahnede çene ve itici hareket süreleri gösterim amaçlı.
- **B** · 33 kartın 15'i 50 ms içinde geliyor. [648 kuyruk hesabı](belt.py) hazır tekilleştirme varsayıyor. Hızlı örnekte 63 mm ilerleme, 20 mm boşluk, 1,4 m/s ve 20 ms ek süreyle her 79,3 ms'de bir kart gerekiyor. 92 mm ağız 52 karttan sadece 7'sini giriş açısında kabul ediyor. Oynatıcıda güvenli sıralamayı anlatmak için bant kol park ettikten sonra gösteriliyor. Videodaki ideal merkezleme ve hizalama mekanik olarak çözülmedi. 4,901 s için süpürme sürerken çalışmak gerekir.
- **C** · [Yatay hareket](packet.json) mevcut modelden 1 ms örnekleniyor. İlk taslakta krupiye elinin 247,9 mm genişliği tek ağza sığmadı. Krupiyeyi iki durakta toplamak çözümü daralttı. Dikey hareket, dilin kartın altına girişi, paket tutucular ve son bırakma kinematik gösterimdir. Paketler üst üste yerleştirilirken kavrama ve kart deformasyonu çözülmüyor. Dağıtım sırasında açılıp kapanma, çarpışmalar, yay kuvveti, uç ağırlığı ve güvenlik açık konular. İstif sonunda kolun uzaklaşması 200 ms boşaltma bütçesine dahil değil. Yeni çevrim için park zamanını da ölçmek gerekiyor.

## C için karar deneyi

[Konum hassasiyeti betiği](tolerance.py) aynı iki kart yerleşiminde durak başına bağımsız, eşit dağılımlı X, Y ve açı hataları üretti. Dört köşe iç ağza sığmalı. 3 mm dış duvar, masada kalan diğer kartlarla kesişmemeli. Önceden alınan paketler sonraki denetimden çıkarılır. Her satırda ve her el büyüklüğünde 5.000 adet dokuz duraklı rota var. [Ham sayımlar](tolerance.json) fiziksel başarı olasılığı olarak kullanılamaz.

| X ve Y sapması / açı | 19 kartta tüm duraklar uygun | 33 kartta tüm duraklar uygun |
|---|---:|---:|
| ±1 mm / ±1° | 5.000 | 5.000 |
| ±2 mm / ±2° | 4.966 | 4.990 |
| ±3 mm / ±3° | 4.014 | 4.500 |
| ±5 mm / ±5° | 1.152 | 887 |

19 kartta daha uzun yol nedeniyle **durak başına 344 ms'nin altında kalmak** iki el için ortak ilk bütçe. H02'nin 130 ms kalkışı ve 150 ms inişi aynen uygulanırsa kalan süre yaklaşık 64 ms. Oyuncu önünde güvenle kısaltılabilen bir strok bulunamazsa bunu proje takviminde doğrulanmış süre gibi kullanmayın.

1. Önce masaüstünde tek ince dil ve yaylı mandal üretin. Tek kart, yan yana iki krupiye kartı, dört örtüşen kart ve eskitilmiş kartları keçe üzerinde deneyin. Her seferinde altta kalan kart, köşe izi, yön, çift alma ve süreyi kaydedin.
2. Paketleri düşürmeden dokuz çevrimde biriktirmeyi ve tek seferde bırakmayı deneyin. İlk hedef 33 giriş, 33 çıkış, sıfır ters kart, kenar hasarı olmaması. Yön veya sayım belirsizse devri durdurun.
3. Ardından gerçek eksen yükleriyle hareket, durma, algılama ve güvenli park sürelerini ölçün. C başarısız olursa B'de önce 50 ms'de 15 kart girişini tekrarlayın. Tekilleştirme çalışmadan tam sistemi üretmeyin.

## Tekrar çalıştırma

Python ortamında MuJoCo 4.1.0, NumPy 2.5.5 ve Shapely gerekir. Kart kayıtları depodaki `out/exports/Hibrit-03.html` içinden okunur. Bu dosyayı yeniden üretirseniz aşağıdaki karşılaştırma değişebilir. Video için FFmpeg ve Chrome kullanılır. macOS dışındaysanız CHROME değişkenini ayarlayın.

```sh
export PYTHONPATH="$PWD/alternatives/hibrit"
for depth in 16 32 55; do python -m hibrit.h04 full "$depth"; done
python engineering/h04/depth.py
python engineering/h04/repeat.py
python engineering/h04/belt.py
python engineering/h04/jog.py
python engineering/h04/packet.py > out/h04/packet.json
cmp out/h04/packet.json engineering/h04/packet.json
python engineering/h04/tolerance.py
python engineering/h04/prepare.py
(cd alternatives/hibrit/viewer && npm ci && node build04.mjs)
(cd engineering/movie && npm ci)
node engineering/movie/check04.mjs
node engineering/movie/h04.mjs
```

[Tarayıcı testi](../movie/check04.mjs) dört görünümü, ileri geri sarmayı, görünür kart sayısını, son yönü, katman aralığını ve menü geçişlerini kontrol eder. Bir görselleştirme doğru çizilmiş olsa bile fiziksel kavrama bundan çıkarsanamaz.
