# H02 · TS2-80 bileği, erişim ve yük kontrolü

27 Aralık 2026 · [Bağımsız betik](axes.py) · [H02 ayarları](../../alternatives/hibrit/hibrit/h02.py) · [Kayıt biçimi](../../alternatives/hibrit/hibrit/export.py)

**Sonuç.** Yeniden zamanlanan dört H02 kaydındaki 5.155 poz, örneklenmiş eksen konumu ve hızı ile iç tork kontrolünü geçti. En yakın sınırlar, 21,28 mm dış erişim payı ve %90 hız bütçesine göre J1'de kalan 6,76°/s. Tahmini yük 2,90 kg iken azaltılmış tork bütçesinin en çok %94,17'si kullanılıyor. Gerçek motor torku, bağlantı geometrisi ve yük doğrulaması açık.

## Katalog karşılaştırması

[Stäubli TS2-80 teknik föyü, V17, s. 2](https://www.staubli.com/content/dam/robotics/products/robots/ts2/TS2-80-4-axis-product-data-sheet-EN.pdf) zemin montajında 178–800 mm erişim, J1'de 360°, J2'de 310° açıklık ve 200 veya 400 mm Z seçeneği bildiriyor. J4 için 1.000° açıklık özel koşullara bağlı. Bu denetim J4 için daha dar ±180° pencere kullanıyor. Üreticinin hızları sırasıyla 550°/s, 700°/s, 2.100 mm/s, 2.500°/s. Azami yük 8,4 kg ve J4 ataleti 0,10 kg·m². 0,30 s katalog çevrimi 2 kg ve 25–300–25 mm içindir.

Dünya çerçevesinde omuz (0, −130) mm, kollar 380 ve 420 mm, J1 montaj sıfırı +X ekseninden saat yönünün tersine 155°. Kayıtta başlığın dünya açısı saat yönünde artıyor. Bilek için **J4 = −başlık açısı − mutlak birinci kol açısı − dirsek açısı** kullanıldı. [Oynatıcı](../../alternatives/hibrit/viewer/src/main.js) ile aynı işaret kullanılarak her kayıtta açı sürekliliği korundu. 200 Hz pozlarda eksen atlaması görülmedi.

| H02 kaydı | Poz | Erişim mm | J1 ° | J2 ° | J4 ° |
|---|---:|---:|---:|---:|---:|
| 19 kartlık tur | 3.067 | 430,31…778,72 | −116,15…64,37 | −115,15…−26,53 | −75,10…−19,34 |
| 33 kart toplama | 694 | 459,02…653,02 | −116,16…39,99 | −110,18…−70,67 | −61,89…−24,81 |
| Hazne değişimi | 654 | 337,45…727,51 | −60,53…150,70 | −130,41…−49,22 | −58,82…−18,05 |
| El bölme | 740 | 417,17…778,72 | −71,73…14,92 | −117,38…−26,53 | −73,50…−28,46 |

Hazne değişimi J1 ve J2 için en dar açısal payları veriyor. J1'de 29,30°, J2'de 24,59° kalıyor. J3 göreli hareket aralığı −0,040…35,293 mm. Mutlak montaj yüksekliği bu strokun tamamı sınırlar içinde kalacak şekilde ayarlanmalı. Normal turun sonunda bilek başlangıç açısına dönüyor. Ayrı kayıtların arasındaki bağlama hareketleri test edilmedi.

| H02 kaydı | J1 °/s | J2 °/s | J3 mm/s | J4 °/s | J1 / J2 tahmini tork bütçesi, 2,90 kg |
|---|---:|---:|---:|---:|---:|
| Tur | 488,24 | 577,97 | 494,83 | 308,33 | %94,17 / %92,80 |
| Toplama | 102,32 | 324,94 | 493,52 | 171,95 | %24,31 / %90,90 |
| Değişim | 486,18 | 360,46 | 0,09 | 238,59 | %92,84 / %90,64 |
| Bölme | 486,65 | 555,70 | 1,37 | 256,68 | %92,92 / %84,74 |

**Yerleşim.** [Eski görseldeki](../../alternatives/hibrit/viewer/src/scene.js) 190 mm kare kaideyi çevreleyen daire ile [halkanın](../../alternatives/hibrit/hibrit/cell.py) en uç kutu köşesini çevreleyen daire arasında örneklerde en az 13,80 mm yatay aralık var. En yakın an hazne değişiminde. Bu alt sınır yalnız belirtilen iki geometrinin yatay izdüşümü için geçerli. Gerçek TS2 tabanı, tutucular, kablolar, kol gövdeleri ve ara hareketlerde mekanik çarpışma kontrolü ayrıca gerekli.

## Yük ve atalet

[MuJoCo bileşenlerinden](../../alternatives/hibrit/orbit/model.py) her gövdenin asal ataletini düşey eksene döndürdüm ve mil merkezine paralel eksen teoremiyle taşıdım. Aynı anda tek dolu hazne bağlı. Hazneye atanmış 1 kg, [modeldeki](../../alternatives/hibrit/orbit/params.py) kartları içeriyor. Yedek hazne ve masa üstündeki açıcı hesaba eklenmedi. Bölme parmağı dahil.

| Dönen gövde | Kütle kg | J4 atalet katkısı kg·m² |
|---|---:|---:|
| Başlık ve kılavuzlar | 1,066 | 0,001839 |
| Merdaneler | 0,036 | 0,000060 |
| Bölme parmağı | 0,020 | 0,000231 |
| Yarım halka ve çatı | 0,440 | 0,014246 |
| Dolu hazne, 30 mm kaçıklık | 1,000 | 0,003076 |
| **Toplam** | **2,562** | **0,019452** |
| 600 g taşıyıcı da kullanıcı yüküyse toplam | **3,162** | **0,020452** |

Kütle merkezi modelin başlık orijinine göre yaklaşık (−7,06, 0, 90,57) mm. Taşıyıcı üst sınır hesabında (−5,72, 0, 107,54) mm. Sabit 2,9 kg varsayımı ilk yorumda 338 g ilave kütleye izin verirken ikinci yorumda yükü 262 g eksik sayıyor. 3,162 kg ile aynı H02 turunda en yüksek tork oranları %96,50 ve %95,98. MuJoCo geometrilerinin kütleleri tasarım varsayımıdır. Bağlantılar, hareketli kablolar, aktüatörler ve gerçek hazneyle tartım ve atalet ölçümü gerekiyor. Örneğin 416 kartın her biri 0,30 mm ise istif 124,8 mm tutar. Görsel haznedeki 119 mm istif modelini kapasite kanıtı saymayın.

## Denetim döngüsü ve sınırlar

1. [Orijinal dört kayıt](../../alternatives/hibrit/out) 450/400 mm kol geometrisiyle XY'ye çevrildi. Aynı dünya yolları TS2-80 için yeniden çözüldü. 5.205 pozda erişim 337,44…778,72 mm, en yüksek J1/J2 hızları 482,39/607,56°/s. Eski açılar yeni kol uzunluklarına doğrudan uygulanmamalı. 2,90 kg ile eski yolların tur torku %99,32 / %98,89, 3,162 kg ile %100,55 / %102,24 çıktı.
2. İlk H02 denemesinde planlayıcı tork için %80, hız için %90 kullandı. Turda ölçülen J1 498,67°/s ile 495°/s iç eşiğini geçti. 2,9 kg için tork oranları %104,56 ve %103,55 oldu. Toplama, değişim ve bölme kayıtlarında da en az bir eksende tork oranı %100'ü aştı.
3. Yeni H02 planında tork %72, J1/J2 hız komutları %88 olarak ayarlandı. Karşılaştırma bütçesi sabit kaldı. Yukarıdaki tabloda bu son ayarın **kaydedilen pozları** denetlendi. J1'in 488,24°/s değeri, 484°/s planlama hedefinden yüksek ve 495°/s denetim sınırından düşük.

Tork hesabı [iki kollu tahmini modeldeki](../../alternatives/hibrit/tambur/robot.py) kütle ve atalet varsayımlarını bağımsız formülle kullanıyor. 1 kg mil ayrıca ekleniyor. J1/J2 için 442,98 / 202,88 N·m değerleri, örnek katalog çevriminden türetilen referansın %80'i. Bunlar üretici tork verisi değildir. [Dışa aktarıcı](../../alternatives/hibrit/hibrit/export.py) komut yükünü %100'de kırptığından betik bu alanı kullanmıyor. Pozların ikinci farkı 200 Hz'de hesaplandı. 100 Hz'e seyreltilince tur oranları %92,25 / %91,60 oldu. Kare arası tepe değerleri, tam dinamik bağlaşım, sürücü akımı, sıcaklık ve sürekli çalışma için yüklü kontrolcü deneyi gerekli.

## Tekrar

Depo kökünden, H02 kayıtları üretildikten sonra çalıştırın. [Betik](axes.py) salt okunurdur. İlk komut son durumu denetler. Önceki deneme arşivi mevcutsa ikinci komutun iç eşiklerde kalması beklenir.

```sh
.venv/bin/python engineering/review/axes.py --strict
.venv/bin/python engineering/review/axes.py --folder out/h02/beta --strict
```

H02 SHA-256 başlangıçları tur için `4acee4932288`, toplama için `d54ad2a598d6`, değişim için `d965ab0f50bb` ve bölme için `c191fd47deae`. Denetim yalnızca bu dört senaryoyu kapsıyor.
