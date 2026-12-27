# Hibrit 03 · Dağınık kartlardan tek yönlü deste

[24 saniyelik video](../../out/exports/Hibrit-03.mp4) · [Çevrimdışı 3D oynatıcı](../../out/exports/Hibrit-03.html) · [Hibrit 02](../review/README.md)

**Karar** — Mevcut süpürge ve masa korunuyor. Eski kutu geçici bir toplama tepsisine dönüşüyor. Tepsinin sağında 48 kartlık çıkarılabilir kaset için yer ayrıldı. Nihai durumda her kartın baskılı yüzü yukarıda, uzun kenarları aynı doğrultuda ve merkezleri aynı düşey eksende. Kartların masadaki dağıtılma sırası korunmuyor. Kullanılmış kartlar karıştırılmadan tekrar dağıtıcıya verilmemeli.

Oynatıcı 33 kartla açılır. İstif sekmesinden **Ters kartı çevir** seçilince beşinci alım yakından izlenir. Sıra sekmesinde bu koşunun her kartına atlanabilir. 8× yalnızca izleme hızıdır.

## Sonuçlar ve sınır

| Süpürmeden itibaren | Tam el | Yoğun masa |
|---|---:|---:|
| Kart sayısı | 19 | 33 |
| Yüzey boş, MuJoCo | 2,320 s | 2,349 s |
| Kol park etmiş, istif başlayabilir | 3,812 s | 3,865 s |
| İstifleme hareketlerinin süresi | 30,648 s | 52,897 s |
| Son kart yerinde | **34,460 s** | **56,762 s** |
| Ters kart | 0 | 1 |
| Görüntüleyicide tek sütunda yüzü yukarı | 19 | 33 |
| Tepsi duvarına en yakın yatay mesafe | 2,033 mm | 1,707 mm |

[ARRISE](https://challenge.arriselive.com/) temizlik için 5 s altında süre istiyor. Yalnız masa yüzeyi esas alınırsa iki örnek de süre içinde. Tek sütun tamamlanana kadar ölçülürse **iki örnek de başarısız**. Yeni bir süpürme için kasetin alınması ve tepsinin boş olduğunun doğrulanması gerekiyor. Algılama, hata giderme ve kaset değişim süreleri dahil edilmedi. Eşzamanlı oyun ve istifleme için güvenli alan ayrımı doğrulanmadı.

**Kanıt kapsamı** — MuJoCo kartları dağıtma, süpürme, düşüş ve kolun park etmesine kadar çalıştı. Sonrasında kayıtlı geometriden üretilen kinematik plan yürütülüyor. Yazılım ilk anda hangi kartın nerede ve hangi yüzde olduğunu biliyor. Kamera sınıflandırması, vakum tutuşu, ayrılma, çene sürtünmesi, esneme ve yerleşim çarpışmaları fiziksel olarak doğrulanmadı. Kart alındıktan sonra alttakilerin pozları sabit kabul ediliyor. İki sonuç, sahadaki güvenilirlik oranını göstermez.

## Hangi yöntemi neden seçtik?

| Seçenek | Güçlü taraf | Bu masada sorun |
|---|---|---|
| Daralan pasif huni ve titreşim | Az hareketli parça | Ters düşmüş kartı ayırt edemez. Çakışan kartlar boğazı köprüleyebilir. |
| Merdaneli ayırıcı, kamera ve çift yönlü kart yolu | İyi hizalanmış girişte sürekli besleme mümkün | Dağınık 700 mm girişin önce tek şeride daralması ve çift beslemenin önlenmesi gerekir. |
| Ana SCARA her kartı ayrı toplar | Ayrı portal ihtiyacını azaltır | Dağıtıcı başlığın vakumla erişimi ve yükü değişir. 33 kartı 5 s içinde toplamak için dönüş dahil kart başına 152 ms'den az kalır. |
| **Tepsi içi XY taşıyıcı, vakum ve çevirme kaseti** | Dağınık giriş ve iki yüzün birlikte gelmesini karşılar. Mevcut süpürge kalır. | Tek tek alma uzun sürer. Kamera, kalibrasyon ve ayrı eksenler gerekir. |
| Süpürme öncesi yönü koruyan paralel bantlar | Hız için araştırmaya değer | Masanın arka kenarında yeni yakalama düzeni, tekilleştirme ve birleştirme kontrolü gerekir. |

Bir ticari sıralayıcının işlem hızını bu tasarıma aktarmadık. Örneğin [TCG Machines](https://www.tcgmachines.com/) kart tanıma ve sıralama sistemleri sunuyor. Bizim sorunumuz geliş açısı ve örtüşmesi belirsiz olan kartların tepsiden tek tek alınması. [US11173383B2](https://patents.google.com/patent/US11173383B2/en) görüntüyle ters kart algılamayı ve yön düzeltmeyi, [WO2003026751A1](https://patents.google.com/patent/WO2003026751A1) hareketli taban ve boyut kalibrasyonunu, [US12551776B2](https://patents.google.com/patent/US12551776B2/en) vakumla kart almayı tarif ediyor. Bunlar mekanizma örnekleri. Performans kanıtı veya ticari kullanım izni sağlamıyor.

## Geometri ve kontrol

1. **Alıcı.** Hibrit 02’nin 740 × 490 × 220 mm alıcı zarfını koruduk. Arka duvar 20 mm'den 14 mm'ye indi. Tepside X=220…780, Y=−456…0 mm. Sağdaki 140 mm alan fizik modelinde dolu bir engel. Kaset merkezi (842, −228) mm. Arka kenardaki taşıyıcı ve bağlantılar için gerçek kurulum payı ayrıca ölçülmeli.
2. **Park.** Yoğun masa kaydında kol daha önce kutunun üzerinde bekliyordu. Artık süpürge kalkıyor, SCARA yana dönüyor, sonra XY taşıyıcı çalışıyor. Donanımda park sinyali ve erişim kilidi zorunlu tasarım girdileri. Çizimde arka raya tek taraftan bağlı köprünün rijitliği henüz hesaplanmadı.
3. **Kart seçimi.** [Planlayıcı](plan.py) son karede her kartı yedi yüzey parçasından yeniden oluşturur. İki kartın izdüşümlerinin kesişim merkezindeki yüksekliği karşılaştırır. Üstü boş kartlardan en yükseğini alır. Dairesel iki vakum alanında merkezden ±12 mm uzaklıkta, 5 mm yarıçap üzerinde 16'şar kontrol yapar. Sıkışık döngü, yüksek eğim, taşma veya kapalı vakum alanında plan durur. Kesişim merkezi yöntemi çok kıvrılmış veya iç içe geçmiş kartlar için yeterli olmayabilir. Gerçekte her alımdan sonra tepsi yeniden görüntülenmeli.
4. **Transfer.** [Hareket planı](../../alternatives/hibrit/viewer/src/stack03.js) kartı Z=−68 mm’ye yükseltip XY hareketiyle birlikte düşey eksen etrafında hizalar. Sıfır başlangıç ve bitiş hız ve ivmeli beşinci derece profil kullanılır. Varsayılan XY sınırları 1,9 m/s ve 16,5 m/s². Dönme için 15 rad/s ve 110 rad/s². Z ekseninde 235 ms kaldırma, 145 ms yerleştirme öngörüldü. Eksenler ve kontrolcü seçimi açık.
5. **Yüz ve istif.** Açık kart doğrudan tabana bırakılır. Ters kart için taban 39 mm alçalır. İki kısa kenar tutulup vakum uçları ayrılır. Y ekseni etrafında 320 ms'de 180° dönüş yapılır. 31,5 mm yarı genişliğe karşı nominal 7,5 mm alt açıklık kalır. Dönüş bittikten sonra yükselen taban kartı destekler, çeneler açılır. Her alımdan sonra taban 0,30 mm iner. Kapasite 48 kart, toplam kalınlık 14,4 mm. Sekiz destelik dağıtıcıdan bağımsızdır.

## Parça araştırması

- [Schmalz SFF 8 EPDM-45 M5-IG, 10.01.01.16328](https://www.schmalz.com/en/products/automation-743270/vacuum-grippers-746238/vacuum-suction-cups-301609/flat-suction-cups-round-301610/flat-suction-cups-sff-746390/10.01.01.16328) iki küçük uç için aday. Dış çap en çok 8,5 mm. Üreticinin −600 mbar ve düz kuru yüzeydeki teorik değeri uç başına 1,5 N. 1,8 g kart için 16,5 m/s² yatay ivmede yaklaşık 0,030 N atalet kuvveti gerekir. Yatay kayma, porozite ve ikinci kartın yapışması doğrudan bu iki kuvveti kıyaslayarak doğrulanamaz. Minimum güvenilir vakum, iz ve kaçak ölçülmeli.
- [Pepperl+Fuchs UDC-18GMA-400-3E1](https://files.pepperl-fuchs.com/webcat/navi/productInfo/doct/tdoct0763__eng.pdf) çift kart kontrolü için teknik referans. Üretici malzemeyle ön deney öneriyor. Verici ve alıcı görüş hattı için transferde sabit bir kontrol noktası tasarlanmalı. Mevcut çizimde bu düzen ve ek süre yok.
- [Festo EXCM](https://www.festo.com/media/catalog/203045_documentation.pdf) düzlemsel taşıyıcı referansı. Örnek kayıtlardaki X mesafesi yaklaşık 426 mm, Y aralığı yaklaşık 363 mm. Strok, arka konsolun zarfı, Z modülü, dönme kablosu ve kütle birlikte kontrol edilmeden standart ürünün uyduğu söylenemez. Görselleştirmede ölçekli kavramsal parçalar kullanıldı.

## Deneyler ve karar eşikleri

**İlk deneme.** Hibrit 02'de bir köşe duvarın içine 1,55 mm giriyordu. Sadece duvarı inceltmek sorunu çözmedi. Yeni sınırda yine 1,16 mm sayısal taşma görüldü. MuJoCo arka duvar temas zaman sabitini 4 ms'den 0,6 ms'ye ve sönüm oranını 1,6'dan 1'e ayarlayıp iki kaydı yeniden ürettik. Bu sayısal değişiklik gerçek malzeme testi gerektiriyor.

**Bağımsız kontroller.** [Kontrol betiği](check.py) HTML içine gömülü veriden sırayı yeniden hesaplar. Her kart bir kez işlenir. Her transferin yatay izdüşümü 1.001 noktada sol, ön ve arka tepsi duvarlarıyla kaset bölmesinin X=920 mm dış kenarına karşı taranır. **X=780 mm'deki iç sınır taranmıyor.** Fizik modelinde bu sınırın sağı masa kotuna kadar dolu, transferler ise Z=−68 mm'de yapılıyor. 52 transferin tamamı bu hacme giriyor. Gerçek tasarımda alçak duvar veya geçiş ağzı gerekir ve süpürme kaydı onunla yenilenmelidir. [Tarayıcı testi](../movie/check03.mjs) her son kartın 32 köşesini, yüz normalini, görünürlüğünü ve 0,30 mm katman aralığını denetler. Tüm montajın üç boyutlu çarpışma kontrolü açık.

**Kılavuz toleransı.** 63 × 88 mm kartın nominal 67 × 91 mm alt kılavuzdan geçebildiğini köşeleri döndürerek sınadık. Her iki eksende 0,5 mm ve 0,5° hatada en küçük pay 0,727 mm. 1 mm ve 1° hatada 0,043 mm girişim var. 1,5 mm ve 2° hatada en büyük girişim 1,073 mm. Yuvarlatılmış giriş, yaylı yan baskı ve bırakmadan önce görüntüyle düzeltme denenmeli. Farklı kart kalınlıklarında taban açık çevrimle sürülmemeli.

**Sonraki prototip sırası**

1. Şeffaf tepsi, ayarlanabilir ışık ve kamera ile 0°, 90°, 180° açılarda örtüşme, ters kart, kenara yaslanma ve iki yapışık kartı sınayın. Belirsiz veya çift kartı bırakmadan durdurun.
2. Tek kart çevirmede farklı baskı, nem, aşınma ve kabarıklıkla yüz doğruluğu, ikinci kartın kalkması, eğilme ve iz ölçün. Ardından 1, 19, 33, 48 ve kapasite üstü kart deneyleri yapın. Giriş ve çıkış sayıları eşleşmeden yeniden süpürmeye izin vermeyin.
3. 33 kartın 5 s içinde istiflenmesi gerekiyorsa aynı tepsiye seri bir başlık eklemek yeterli olmaz. Mevcut park sonrasında 1,135 s kalıyor. Bu yaklaşık 29 kart/s gerektirir. Süpürme ile eşzamanlı çalışan, kartları düşmeden yakalayan çok şeritli bant ve sürekli merdaneli tekilleştirmeyi ayrı test edin. Sadece masa temizliği 5 s ile sınırlıysa gerçek eller arası süre dağılımını ölçüp tampon ve boşaltma kapasitesini boyutlandırın.

## Tekrar çalıştırma

Hibrit 02 tek dosyası, Python ortamında MuJoCo, NumPy, Shapely ve Numba gerekir. Tarayıcı denetimi için Chrome, video için FFmpeg kullanılır. macOS dışında CHROME değişkenini ayarlayın.

```sh
export PYTHONPATH="$PWD/alternatives/hibrit"
python -m hibrit.h03 round
python -m hibrit.h03 full
python engineering/h03/plan.py
(cd alternatives/hibrit/viewer && npm ci && node build03.mjs)
python engineering/h03/check.py
(cd engineering/movie && npm ci)
node engineering/movie/check03.mjs
node engineering/movie/h03.mjs
```

Tam el ve yoğun masa yeniden üretildi. Deste değişimi ve split kayıtları Hibrit 02'den alındı. Bu iki kısa sahnede istifleme çalışmıyor.
