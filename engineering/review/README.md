# Hibrit 02 · Masayı kesmeden hızlı dağıtım

**İlk prototip önerim Hibrit 02.** Bunun iki koşulu var. Mekân, özgün keçenin üzerinde 16 mm kalınlığında sökülebilir bir oyun yüzeyine ve masanın arkasında en az 470 mm boşluğa izin vermeli. Bakım ve koruma alanı bu ölçüye eklenir. Özgün keçe oyun boyunca görünmek zorundaysa kesimsiz ve süreleri karşılayan bir çözüm henüz doğrulanmadı.

[24 saniyelik video](../../out/exports/Hibrit-02.mp4) · [Dört senaryolu 3D oynatıcı](../../out/exports/Hibrit-02.html) · [Sekiz önceki tasarım](../caner-review.md) · [Şartlar](requirements.md)

HTML dosyasını indirip tarayıcıda açın. Masa sekmesinden kapalı kartın açılmasına ve toplamaya atlayın. Kanat ve Arka kutu kameraları mekanizmayı yakından gösterir. ASTRA 04-S ve orijinal Hibrit kayıtları korundu.

## Neden bu düzen?

Başlık sekiz desteyi taşır. Robot her kart için sabit besleyiciye geri dönmeden kartı merdanelerle hareket sırasında serer. Bunun bedeli uçta değişen yük, hassas hız eşlemesi ve hatalı beslemeyi kart çıkmadan algılama gereksinimidir. Kapalı kart oyun sonunda vakumlu kanatla açılır. Yarım halka kartları arka kenardan dışarı süpürür. Robot, hazne istasyonu ve kutu bağımsız bir konsolda taşınır. Bu model henüz karıştırıcıya otomatik iade veya kapalı devre kart sayımı içermiyor.

| Öncelik | Tercih | Kararı değiştiren unsur |
|---|---|---|
| Kalıcı kesim yok, 16 kart 6 s altında | Hibrit 02 | Üst panel ve dış kutu kabul edilmeli. Kartın düz ve tutarlı serilmesi henüz açık risk. |
| Özgün keçe büyük ölçüde görünür kalsın, bir kesim mümkün | ASTRA 04-L | 92 × 68 mm ağız, altta 316 × 104 mm plaka. İlk kart dahil 560 ms, açılış 7,39 s. Hazne değişimi ölçülmedi. |
| Hazır kasetle kısa kart süresi | ASTRA 04-S | 530 ms, boş başlangıçta 680 ms. Açılış 7,43 s. 68 × 278,5 mm açıklık ve yatak payı sorunu. |
| En kısa örnek açılış | AKIŞ 01 | 2,97 s. Çoklu açıklıklar ve dağıtım altyapısı masayı önemli ölçüde değiştiriyor. |

ORBIT ve TAMBUR özel taşıyıcılar gerektiriyor. İlk Hibrit de gömülü alıcı ve açma kanadı istiyor. ASTRA 02 arka beslemesi yüzeyi koruyor, ancak 14,64 s ve gizlilik sorunu nedeniyle elendi. Bu tarihsel sonuçların test protokolleri farklı. [Sekiz mekanizmanın yer ihtiyacı](table.md) ile [kart ve toplama sürelerini](../caner-review.md) birlikte değerlendirdik.

### Masada ne değişiyor?

Sadece yeni panelde 74 × 96 mm yuva ve 63 × 84 × 2 mm açma kanadı öngörüldü. Keçe sonundan 80 mm gerideki etek dış kenarı yeni Y=0. Panelin bu aralığı köprülemesi ve 3 mm kot farkını karşılaması gerekiyor. Oyun alanı, kamera ve kart okuyucu yeniden hizalanacak. Şeffaf kutu 740 × 490 × 220 mm, açık ağız 700 × 450 mm. Masa arkası ve kutu fizik hesabında basitleştirildi. Konsol rijitliği, sabitleme, ayağın geçişi, menteşe, vakum hattı ve koruyucu kapak üretim çizimine bağlanmadı. Açık hareket bölgesiyle saha kullanımı önerilmiyor.

## Süreleri nasıl okuyoruz?

[ARRISE hedefleri](https://challenge.arriselive.com/) kart başına 650 ms, temizlikte 5 s ve hazne değişiminde 30 s altı. 16 kart için 6 s ek proje hedefi. Başlangıç ve bitiş sinyallerini [açık belgeler](requirements.md) kesinleştirmiyor. Hazır başlıkla ilk kart başlangıçtan duruşa, sonraki açılış kartları ardışık duruşlar arasında, ek kartlar ise istekten duruşa ölçüldü.

| MuJoCo ve kart temas modeli | Sonuç |
|---|---|
| Yedi oyuncu, 19 kartlık örnek tur | İlk 16 kart 5,596 s. En uzun kart süresi 506 ms. En büyük konum hatası 3,45 mm. |
| Kapalı 16. kart | Modelin görüş kontrolünde açılmadan önce sızıntı yok. Gerçek kamera ve yansımalar test edilmedi. |
| Açma ve krupiye ek kartı | Açma 9,656 s'de başlıyor. İstek 10,206 s, duruş 10,574 s. İstekten 368 ms, açma başlangıcından **918 ms**. |
| Toplama | 19 kartta yüzey 2,320 s, yeniden hazır 3,616 s. Önceden yerleştirilmiş 33 kartta örnek süre 2,349 s. |
| Hazne ve bölme | Hazne 2,202 s, ilk kart dahil 2,729 s. El ayırma 0,676 s, iki dağıtımla 1,489 s. |

**650 ms açılış komutuyla birlikte krupiye ek kartını da kapsıyorsa bu tasarım o senaryoda kalıyor.** Daha kısa beklemeye dönmek, kanatla çarpışmayı geri getirebilir. Donanımda kanadın kapandığını doğrulayan kilitleme ve ayrı istek zaman damgası gerekiyor.

### Hareket taraması

[762 satır](occupancy.csv) altı ayarın her birinde 127 doluluk düzenini kapsıyor. Her açılış aynı iki turu kullanıyor. Geçişler önbelleğe alınıp her ayar için üç tam yolla karşılaştırıldı. Bırakma sonrası sabit 120 ms kullanıldığı için süreler fizik kaydından farklı. Bütün seçeneklerde aynı omuz konumu kullanıldı. En zor düzen yalnızca 1 ve 7 doluyken ortaya çıktı.

| Model | 7 oyuncu, ms | 127 düzende en uzun, ms | 650 ms veya üzeri düzen |
|---|---:|---:|---:|
| İlk Hibrit ayarı, GX10-B | 5752,5 | 686 | 1 |
| GX10-B, düzeltilmiş yük | 6243,5 | 686 | 1 |
| TS2-100 | 5985,5 | 633 | 0 |
| **TS2-80** | **5655,5** | **587** | **0** |
| TS2-80, yük +1 kg | 5773,5 | 590 | 0 |
| TS2-80, tahmini tork oranı %65 | 5778,5 | 592 | 0 |

TS2-80 için en kötü hesapta 63 ms pay kaldı. Kamera, yazılım ve kontrol gecikmelerinin toplamı bu payı tüketebilir. [300 rastgele el](h02-stress.json) aynı hareket modelinde 4.142 açılış kartı verdi. P99 514 ms, en yüksek 587 ms. 1.177 oyuncu isteğinde en yüksek 469,5 ms, 269 krupiye isteğinde 426,5 ms. Açma ve karar beklemeleri istek öncesinde. Bu sonuçlar temas güvenilirliği ölçmüyor.

### Denetim, düzeltme ve tekrar

1. **Kol.** İlk plan iç tork bütçesinin %104,56'sına çıktı. Mil için 1 kg ve uç için 2,9 kg ayrı sayıldı. Planlamada tahmini torkun %72'si ve TS2 eksen hızlarının %88'i kullanıldı. [5.155 poz](axes.md) tekrar kontrol edildi. En büyük tahmini kullanım %80'lik iç tork bütçesinin %94,17'si. Dış erişim payı 21,28 mm. Taşıyıcı yoluna sonradan SCARA ters kinematiği uygulanıyor. [Üretici verisi](https://www.staubli.com/content/dam/robotics/products/robots/ts2/TS2-80-4-axis-product-data-sheet-EN.pdf) gerçek kontrolcü çevrimini veya torkunu burada kanıtlamıyor.
2. **Kanat.** Temas filtresinin kaçırdığı çakışmayı [bağımsız geometri testi](table.md) buldu. Bekleme 300 ms iken 951 örnekte 77 çakışma vardı. 550 ms ile sıfıra indi. En küçük açıklık 4,415 mm. Ara pozlar doğrusal örnekleniyor.
3. **Kart.** [Sekiz koşuldan altısı](h02-stress.json) kart süresi, temas, yön, görünürlük, 10 mm iç konum eşiği ve temizlik kontrolünü geçti. Bu sayım 6 s ek hedefini içermiyor. +1 kg ve %65 tork koşulları yalnız hareket planını yavaşlatır, fizik modelindeki uç kütlesini değiştirmez. Düşük ivme koşulunda açılış 7 s'yi aştı. Sert kartta hata 19,56 mm. [Hız değiştirildiğinde](retest.json) 0,75 m/s'de 9,23 mm bulundu. Aynı dosyada 0,65 m/s 177,97 mm, 0,70 m/s 1.503,79 mm hata ve başlık teması verdi. [Komşu hızların tekrarında](window.json) 0,74 m/s'de 437,06 mm ve görünürlük hatası, 0,76 m/s'de 22,10 mm çıktı. Tek başarılı ayarı kabul etmedik. Büyük sıçramalarda temas çözücüsü ve gerçek kart davranışı ayrıştırılmalı.
4. **Süpürge.** +0,15 mm açıklıkta 19 karttan 16'sı kaldı. −0,15, 0 ve +0,10 mm tekrarlarında yüzey temizlendi. Sabit kot yerine esnek, ön yüklü bir dudak denenmeli. [Altı farklı 33 kart yerleşiminde](collection.md) yüzey 2,341–2,356 s içinde boşaldı. Dördünde tüm kartlar kutu içinde kaldı. İki koşulda duvar veya tabanla sayısal iç içe geçme oldu. Yarım zaman adımında ikisi de geçti. Bu küçük örneklemden saha hata oranı çıkarılamaz.

## Satın almadan önce karar deneyleri

1. Gerçek masa ve kamera yerleşiminde karton panel ve kutu maketiyle görüşü, servis alanını ve taşıyıcı bağlantısını sınayın. Panel reddedilirse 04-L için kesim iznini değerlendirin.
2. Önce tek merdane ve süpürge dudağı tezgâhı kurun. Yeni ve aşınmış kartlarla farklı nem ve hızlarda çıkış hızı, tek kart doğrulaması, kenar izi, yön, konum ve geride kalan kartları kaydedin. Her kusurda duruşu ve kart sırasını doğrulayın. Çözücü zaman adımını küçültüp videoyla karşılaştırın.
3. Başlığı tartın, kütle merkezini ölçün. TS2-80 kontrolcüsünde özellikle 1–7 geçişini ve kanat kilidini gerçek yükle deneyin. Aynı saatle komut, algılama, duruş ve onay zamanlarını ölçün. İlk karta ve krupiye açılışına hangi sinyalin esas olduğunu organizatörle netleştirin.
4. Hazne doluluğu, çift besleme, ters kart, oyun yazılımı, güvenli duruş ve müdahale sonrasında geri dönüş testleri tamamlanmadan başvuruya tam uyum iddiasında bulunmayın.

## Tekrar çalıştırma

Depo kökünden Python ortamında NumPy, MuJoCo, Shapely ve Numba ile çalıştırın. Kayıtları yeniden hesaplamak için aşağıdaki komutları kullanın. Sadece oynatıcıdaki veriyi incelemek için ilk döngü yerine `python engineering/review/check.py --extract` eksik kayıtları yazar. Bu durumda HTML ile aynı kaydı karşılaştırmak bağımsız tekrar sayılmaz.

```sh
export PYTHONPATH="$PWD/alternatives/hibrit"
for scene in round full shoe split; do python -m hibrit.h02 "$scene"; done
python -m hibrit.screen02
python -m hibrit.stress02
python -m hibrit.retest02
python -m hibrit.window02
(cd alternatives/hibrit/viewer && npm ci && node build02.mjs)
python engineering/review/check.py
python engineering/review/axes.py --strict
python engineering/review/clearance.py --h02 --subdivisions 5 --check
(cd engineering/movie && npm ci)
node engineering/movie/h02.mjs
```

Video için FFmpeg ve Chrome gerekir. macOS dışında CHROME ortam değişkenini tarayıcı yürütülebilir dosyasına ayarlayın.
