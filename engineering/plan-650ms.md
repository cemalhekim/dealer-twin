# ASTRA · Her kartı 650 ms altında dağıtma planı

Mevcut Dealer Twin simülasyonunda en yavaş kartın dağıtımını 650 ms altına indir. Robotu ve çalışan süpürgeyi koruyarak mümkün olan en küçük mekanik değişikliği seç.

## Kapsam

- Yedi oyunculu elde iki dağıtım turunu, krupiyenin kapalı kartını, sonradan kart taleplerini ve kart açma sırasını koru.
- Besleme noktası, kart hazırlama sırası, vantuz stroku ve eşzamanlı hareket seçeneklerini aynı elde karşılaştır.
- İlk kartı hazırlık dahil ve hazır başlangıçla ayrı ölç. 2–16 için ardışık bırakmaları, ek kartlar için talepten bırakmaya geçen süreyi denetle.
- Kart sırasını, gizliliği, erişimi, çarpışmaları ve temizlik akışını kontrol et. Simülasyonda varsayılan ivmeleri ve gerçek donanımda doğrulanmamış koşulları belirt.

## Başlangıç

Değişiklikten önceki ölçümde ilk 16 kart hazırlık dahil 14,91 saniye sürüyor. 15. kartın bırakılması 1.890 ms alıyor. [Hareket dökümünde](slider.md) normal kartlarda gidiş ve dönüş ortalama 573 ms, alış ve bırakma 270 ms, ek bekleme 6 ms. Yalnızca beklemeyi kaldırmak yeterli olmayacak.

## Yerleşim araştırması

[Mevcut profil hesaplayıcısıyla](../physics/joint_path.py) yedi aday alış noktası ve kayıtlı 19 bırakma hedefi karşılaştırıldı. Aşağıdaki süreler ilk 16 kartta bir önceki hedeften dönüş ile sonraki hedefe gidiş toplamının en yüksek değeridir. Vantuz ve besleme hariçtir. Yatay koordinatlar metre cinsinden simülasyon dünyasındadır.

| Alış noktası X, Y | En uzun dönüş + gidiş |
|---|---:|
| −0,44 / −0,26 | 740 ms |
| −0,21 / 0,17 | 500 ms |
| −0,11 / 0,20 | 470 ms |
| 0 / 0,15 | 460 ms |
| 0 / 0,20 | 460 ms |
| 0,10 / 0,18 | 460 ms |
| 0,16 / 0,18 | 470 ms |

Merkezdeki üç aday modeldeki tek yön 230 ms alt sınırına ulaştı. Son seçimi gövde, süpürge ve kamera açıklığı belirlemeli. Bu tarama gerçek robotta doğrulanmış çevrim süresi vermez.

## Önerilen uygulama

1. Mevcut Epson kolu, tek vantuzu, süpürgeyi ve kutuyu koru. Masanın merkezine yakın sığ bir teslim cebi kullan. Ana hazneyi ve besleme kanalını tabla altında tut. Süpürme sırasında açıklığın üzerinden kart geçebilmeli.
2. Vantuzun dikey yolunu 30–40 mm aralığında dene. Alış, vakum oluşumu ve kaldırmaya toplam 140 ms, bırakmaya 10 ms ayır. 460 + 140 + 10 = 610 ms tasarım bütçesidir. Vakum gecikmesini, kartın oturmasını ve ek beklemeleri ayrıca ölç.
3. Tek desteden sırayla beslenen iki konumu karşılaştır. Ön cepte 15. kart alınırken arkadaki kapalı kanalda 16. kart bağımsız çevrilsin. 16 yalnızca 15 alındıktan sonra öne geçsin. Normal kartlar düz ilerlesin. 8. kartla masada açma korunsun. Bekleyen kart talep gelmezse tüketilmesin.
4. İlk kart sıfırdan beslenirken taşıma ve alış öncesi toplam en fazla 260 ms hazırlık hedefle. Aynı deneyi hazır olmayan ek kart için tekrarla. 15–16 geçişinde sonraki kartın hazır olma anını robotun dönüşüyle karşılaştır.
5. Uygun düzeni mevcut tek dosyalı oynatıcıya ve deney raporuna işle. 19 bırakmayı vakum çıkışı ve kart pozlarıyla karşılaştır. Eklem, hız, çarpışma, oyuncu görüşü, masa üstü açma ve tüm kartların kutuya girişi için test çalıştır. Hedef her aralıkta 650 ms altında kalmak ve ilk besleme dahil 16 kartı 10,40 saniyeden önce tamamlamak. Fiziksel kontrolcü doğrulamasını simülasyon sonuçlarından ayrı belirt.

## Uygulama öncesi mekanik kontrol

**Önerilen cep merkezi X = 0, Y = 150 mm.** Bu noktada modelin dirsek açısı 139,93°. Toplama sırasında Z değeri 80 mm altına inen süpürge, kapak ve merdane referans noktalarının en yakını 241 mm uzakta kalıyor. Diğer eşit hızlı konumlar için bu mesafe 200 ve 177 mm. Bu ölçüm, tüm parçaların yüzeyleri arasındaki mesafe için garanti vermez. Tabla 30 mm kalınlığında modellenmiş. Teslim cebi gerçek bir açıklığa, hazırlık bölümü tabla altına yerleştirilmeli.

**Vantuz strokunu sınırla.** Mevcut açılış kaydında takım ile vantuz arası mesafe 69,175–294,700 mm. Fark 225,525 mm. [H2W NCC20-15-027-1RC](https://www.h2wtech.com/product/voice-coil-actuators/NCC20-15-027-1RC) 50,8 mm strok sunuyor. Vantuzun yalnızca alıştaki düşey hareketini kısaltmak yeterli olmaz. Taşıma boyunca kolun J3 ekseni uzun hareketi üstlenmeli. Vantuzun göreli stroku, sabit bir bağlantı boyuna göre her karede kontrol edilmeli. Aktüatör kılavuzu, süpürge ve masada açma için de aynı kontrol yapılmalı.

**Ön kuvvet hesabı.** 30 mm yol, 60 ms tek yönlü kübik hareket ve toplam 150 g hareketli kütle varsayımıyla en yüksek ivme 50 m/s² ve yerçekimi dahil kaldırma kuvveti yaklaşık 8,97 N. 40 mm için 11,47 N. Üretici sürekli kuvveti 12 N, hareketli bobin kütlesini 39 g veriyor. 150 g toplam kütle ölçülmedi. Hesapta sürtünme, hortum yükü, kolun eşzamanlı ivmesi ve uçlardaki kuvvet değişimi yok. 30 mm bu nedenle ilk deneye daha uygun.

| İşlem | Planlanan süre |
|---|---:|
| Dönüş ve gidiş | 460 ms |
| Vantuz inişi ve kaldırma | 60 + 60 ms |
| Vakum oluşumu | 20 ms |
| Bırakma | 10 ms |
| Toplam | 610 ms |

100 Hz ölçümde 650 ms sınırı kesin olduğundan bütçeye eklenebilecek en büyük tam süre 30 ms. Örneğin 20 ms daha geç vakum ve 20 ms ek oturma aynı çevrimde birleşirse hedef kaçırılır. Kol dönmeden önce hücre hazır olmalı. İlk kart ve boş hücreye gelen istek için 260 ms hazırlık + 140 ms alış + 230 ms taşıma + 10 ms bırakma = 640 ms. Bu durumda 10 ms daha beklemek bile ihlaldir. Zamanlar deney hedefidir.

## Onaylanan değişiklik

Kullanıcı aynı gövde içinde iki hazırlık konumunu ve kapalı kartın robottan bağımsız çevrilmesini onayladı. [Uygulama ve deney sonuçları](central-feed.md). Bu düzen tek desteyi korur. Ek besleme parçaları ve sıralama kontrolü gerektirir. Eski 15–16 temas sırası 1.100 ms ön besleme ve 470 ms temas kaydına bağlı olduğu için tek başına yerleşim değişikliği yeterli görünmüyor.
