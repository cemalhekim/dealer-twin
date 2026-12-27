# Masaya müdahale ve kapalı kartın açılması

**Özgün sekiz tasarım arasında en az yüzey müdahalesi ASTRA 02'nin arka beslemesinde.** Bunun hız ve gizlilik sorunları var. En küçük tek besleme ağzını ASTRA 03 ile 04-L paylaşıyor. Hibrit 01'de iki ayrı masa işlemi gerekiyor. **Hibrit 02 ancak çıkarılabilir üst yüzey ve bağımsız arka konsol kabul edilirse kesimsiz aday.** Özgün keçe oyun sırasında da görünür kalacaksa önerilen üst yüzey bu isteği karşılamaz.

## Sekiz tasarımı aynı ölçütle inceleme

Değerler projedeki nominal ölçülerdir. Açıklık, kapak, tabla altı donanım ve yüzeydeki taşıyıcı ayaklar ayrı tutuldu. Örneğin 92 × 68 mm ağız, sadece 92 × 68 mm yer gerektirdiği anlamına gelmiyor. Çizimlerdeki kesit kamerasının sanal pencere boyutları hesaba katılmadı.

| Tasarım | Keçe ve tabla | Gerekli ek hacim veya sorun |
|---|---|---|
| [ASTRA 02 kanat](https://github.com/caner1396/dealer-twin-astra-04/blob/cd67ddf/gripper3d/src/station.js) | Keçe üzerinde besleme kesimi görünmüyor. Besleyici merkezi Y=−260 mm, keçe arkası −120 mm. | Arkada 324 × 103 mm alt plaka ve yükselen kanat. Plakanın ön kenarı Y=−208,5 mm. Arka eteğe 8,5 mm pay. Bağımsız taşıyıcı çözülmeli. İlk 16 kart 14,64 s, kapalı kart görüş sorunu var. |
| [ASTRA 03](https://github.com/cemalhekim/dealer-twin/blob/2fda132/gripper3d/src/table.js#L138) | 92 × 68 mm besleme ağzı, 62,56 cm². | [Alt plaka](https://github.com/cemalhekim/dealer-twin/blob/2fda132/gripper3d/src/station.js#L62) 316 × 104 mm. En alt kot −254 mm. |
| [ASTRA 04-S](../../gripper3d/src/table.js#L140) | 68 × 278,5 mm boyuna açıklık, 189,38 cm². Üstte 38 mm çıkıntılı kapak. | [Döner kaset](../../gripper3d/src/station.js#L57) yarı gömülü. Alt plaka −182 mm'ye kadar iniyor. 35 mm yarıçap ve 1,6 mm kesit yarıçaplı yatak halkası 73,2 mm çap yapıyor. 68 mm ağızda her yanda 2,6 mm yerel çakışma riski var. |
| [ASTRA 04-L](../../gripper3d/src/station.js#L121) | 92 × 68 mm, 62,56 cm². | 316 × 104 mm alt plaka, alt kot −254 mm, asansör stroku 82 mm. 96 × 71 mm dış çerçeve için yüzeyde ek oturma alanı gerekir. |
| [ORBIT 01](../../alternatives/orbit-01/viewer/src/scene.js#L68) | 135 × 465 mm atık ağzı, 627,75 cm². Ek olarak 63 × 84 mm açma kanadı. | Gövde açıklığı 147 × 485 mm. [Fizik modeli](../../alternatives/orbit-01/orbit/model.py#L113) 135 mm geniş yarığı uzun iki şerit arasında kuruyor. Görseldeki sınırlı uzunluğun iki ucunda aynı destek modellenmiyor. |
| [TAMBUR 8](../../alternatives/tambur-8/viewer/src/scene.js#L66) | Ø360 mm yükleme ağzı ve 380 × 150 mm atık ağzı birlikte yaklaşık 1.588 cm². Ek olarak açma kanadı. | Masa altında döner besleme ve atık kutusu. [Fizikte](../../alternatives/tambur-8/tambur/model.py#L39) keçe dikdörtgen şeritlerden oluşuyor. Bu değer dairesel görsel geometriden hesaplandı. |
| [AKIŞ 01](../../alternatives/akis-01/docs/parca-listesi.csv) | Masa yüzeyi 14 oyuncu bandı ve 1 krupiye bandı içeriyor. Yalnız bantların nominal yüzeyi 14 × 190 × 95 + 290 × 95 = 2.802,5 cm². | 38 merdane bölgesi, 15 çıkış, 118 sensör ve iki atık kutusu. Mevcut masanın yerine özel tabla gerektiriyor. |
| [Hibrit 01](../../alternatives/hibrit/viewer/src/scene.js#L68) | 380 × 150 mm atık ağzı, 570 cm². Ayrı 67 × 88 mm kanat cebi görseli. | Alt gövdede 392 × 162 mm delik. [Fizikte](../../alternatives/hibrit/hibrit/cell.py#L27) kutu tabanı yaklaşık −215 mm. Menteşe, vakum hattı ve servo yuvası bu delik ölçülerine dahil değil. |

ASTRA'nın dört sürümünde 120 × 150 mm iç ölçülü atık kutusu masa üstünde. Oyun sonunda kapalı kartı [kart bindirmesiyle](../../physics/reveal.py) açmak ayrı masa içi servo gerektirmiyor. Bu davranışın sürtünme ve esnek karta duyarlılığı, entegre başlıkla tekrar sınanmalı.

## Hibrit 02 için sökülebilir modül

Bu bölüm bir yerleşim önerisi. Kalınlık, hava kanalı ve mekanik bağlantılar henüz üretilmiş parçalarla doğrulanmadı.

1. **Yeni referans yüzeyi.** Yapıştırıcı veya vida ile özgün masaya müdahale etmeden, bağımsız taşıyıcıya konumlanan düz ve tek parça bir üst panel öneriyorum. Keçe dahil 16 mm toplam kalınlık bir paketleme varsayımı. Yeni oyun düzlemi Z=0, özgün keçe Z=−16 mm. Bütün robot, hazne yuvaları, toplama kenarı ve kameranın kalibrasyonu bu düzleme göre ayarlanmalı. Yalnız krupiye alanında yükselen küçük yama, süpürgeye basamak oluşturur.
2. **Kartı açma.** [Taşınan kanat](../../alternatives/hibrit/orbit/model.py#L165) 63 × 84 × 2 mm. Merkez X=−36,5 ve Y=400 mm. Dönme doğrusu X=0, Y yönünde. Yeni panelde X=−72…+2, Y=352…448 mm arasında 74 × 96 mm değişebilir kaset için yer ayır. Bu 71,04 cm² alanın çevresi keçe ile eş düzey olmalı. Açık bir çukur bırakma. Kanat kapalıyken sadece çalışması için gereken kenar boşluğu kalmalı. Kanat hareket ederken üstte yaklaşık 68,1 mm hacim gerekiyor.
3. **Tahrik.** Arka konsoldaki aktüatörden kapalı bir kanal içinde çift yönlü gergi teli, vakum borusu ve kapalı konum anahtarı bağlantısı geçirilebilir. Önerilen kesit merkezi Z=−8 mm. Örneğin Ø4 mm hat üstte ve altta altışar mm bırakır. Bu ölçü milin doğrudan menteşeye bağlanabileceğini göstermiyor. Dönme ekseni keçe yüksekliğinde olduğu için yüzeye çıkmayan ince yaprak menteşe ve uzaktan tahrikli bağlantı prototipi gerekiyor. Kanat geri oturmadan başlık krupiye alanına girmemeli. Vakum bırakma ve kapalı konum zaman aşımında hareket durmalı.
4. **Kartları toplama.** [Arka konsol deneyinde](collection.md) kutu ağzı masanın arkasında, X=220…920 ve Y=−450…0 mm. Bu düzen ek arka alan gerektiriyor. Robot ekseni Y=−130 mm. 200 × 200 mm örnek kaide önde Y=−30 mm'ye ulaşır, özgün keçeye girmez. [Eski görüntüleyicideki](../../alternatives/hibrit/viewer/src/scene.js#L85) hazne direği tabanı X=−161…−91 ve Y=−206…−130 mm. 200 mm robot kaidesi ile aynı düzlemde 9 mm üst üste gelir. İki bağımsız ayak yerine tek taşıyıcı plaka kullan veya direk ayağını dışarı al.

**Arka etek düzeltmesi.** [ASTRA çiziminde](../../gripper3d/src/table.js#L177) keçe Y=−120 mm'de biter. 80 mm etek Y=−200 mm'ye uzanır. Kutuyu doğrudan keçe bitişinde açmak eteğe çarpar. [Hibrit 02 son geometrisinde](../../alternatives/hibrit/hibrit/h02.py) yerel Y=0, ASTRA'daki Y=−200 mm'dir. Yerel koordinattan ASTRA'ya geçerken Y'den 200 mm çıkarılır. 80 mm alan, yüzey kotunu koruyan rijit bir köprüyle geçilir. Etek özgün keçeden 3 mm alçak, gerekirse bu fark için mesnet eklenir. Eteğin tabanı yeni yüzeyden 79 mm aşağıdadır. Bu yüzden kutunun masa tarafı duvarı −79 mm'de başlıyor. Sıfır nominal montaj boşluğu üretim için ayrıca toleranslandırılmalı. Simülasyonda panel, tabla ve eteğin üst kısmı eşdeğer dolu hacimle temsil edildi.

## Çakışma denetimi

[Kontrol betiği](clearance.py) 200 Hz kaydın eklem açılarını kullanarak bileği tekrar kurar. Kanatla taşıyıcıya bağlı 83 şekil arasındaki işaretli mesafeyi MuJoCo geometrisinden doğrudan hesaplar. İki yönlendirme kılavuzu birlikte kontrol edilir. Test penceresi açış komutundan 50 ms önce başlar ve 900 ms sonra biter. Negatif mesafe geometrik iç içe geçmedir.

| Koşul | Kayıt veya ara değer | Çakışan örnek | En küçük mesafe |
|---|---|---:|---:|
| Hibrit 01, 300 ms bekleme | 5 ms kayıt | 15 / 190 | −8,258 mm |
| Hibrit 01, 300 ms bekleme | 1 ms doğrusal ara değer | 77 / 951 | −10,383 mm |
| Hibrit 01, sadece taşıyıcıyı 250 ms geciktirme | 1 ms doğrusal ara değer | 0 / 951 | +4,415 mm |
| Hibrit 02, 550 ms bekleme | 5 ms kayıt | 0 / 190 | +4,416 mm |
| Hibrit 02, 550 ms bekleme | 1 ms doğrusal ara değer | 0 / 951 | +4,415 mm |

**Neden önceki testten geçti?** [Temas maskelerinde](../../alternatives/hibrit/orbit/model.py#L128) kılavuzun tipi 4, kanadın tipi 8 ve her ikisinin kabul maskesi 1. Kartlarla temas hesaplanırken bu iki gövde birbirini görmüyor. [Açış komutunda](../../alternatives/hibrit/orbit/round.py#L134) dönüş hareketi 315–495 ms aralığında sürüyor. Eski başlık bu sırada yeni kart için geri geliyor. Eski kayıtta 422–492 ms arasında örtüşme var. 442 ms anında sabit baskı plakası ile kanat 8,26 mm iç içe. Sadece taşıyıcı yoluna 250 ms eklenen karşı deney örtüşmeyi gideriyor. Bu karşı deney kinematik ve kart hareketlerini yeniden çözmüyor.

**Son modelde** ilk 495 ms boyunca en küçük mesafe yaklaşık 138 mm. Başlık geri geldikten sonra en yakın nokta kapalı kanadın üzerinden geçen merdane. 1 ms ara değerleri gerçek 1 kHz ölçüm değildir. Gecikme, hatalı limit anahtarı veya eksik kapanma yine çarpışma yaratabilir. Kayıt 5,596 s açılışlı sürüm için incelendi.

**Ek boyut kontrolü.** Son kayıtta kapalı kartın açıştan 50 ms önceki yaklaşık izi X=−69,75…−6,75 mm ve Y=358,55…446,55 mm. Önerilen modül içinde uçta 1,45 mm kalıyor. Açıştan 500 ms sonra çevrilen kartın sağ sınırı X=69,90 mm, açık kartın sol sınırı X=74,67 mm. Nominal ayırma 4,77 mm. Saha sapması bu boşlukları tüketebilir. [Görselde](../../alternatives/hibrit/viewer/src/console02.js) modül tabanı keçe seviyesinin 3 mm altında. Çalışan örnekte boşlukları eş düzey bir kapakla tamamlamak gerekir. MuJoCo modeli kanadın altında kesintisiz bir düzlem kullanıyor. Kart ucunun gerçek menteşe dikişine takılma olasılığı henüz modellenmedi.

**Montaj ve bordür.** Görselde direk ayağı 15 mm sola taşındı. Bu değişiklikle 200 mm örnek kaide için nominal yatay pay 6 mm. Dört kayıt boyunca oyuncu tarafındaki en uzak başlık merkezi yaklaşık 651 mm. 190 mm yarıçaplı toplama halkası zarfıyla radyal sınır 841 mm olur. 970 mm iç bordürün içinde kalır. Bu sadece yatay yerleşim kontrolü. Gerçek kaide, tam kol, bağlantılar, kablo demetleri, oyuncular, fişler ve yüzeyin esnemesi için çarpışmasız çalışma kanıtı değildir.

## Tekrarlama

Hibrit 02 kaydını önce üret. Her sürümü ayrı Python sürecinde çalıştır. İlk komut listesinde sonuçlar ekrana yazılır. Son komutta çakışma varsa program başarısız olur.

```sh
(cd alternatives/hibrit && python -m hibrit.h02 round)
python engineering/review/clearance.py
python engineering/review/clearance.py --subdivisions 5
python engineering/review/clearance.py --delay-control --subdivisions 5
python engineering/review/clearance.py --h02
python engineering/review/clearance.py --h02 --subdivisions 5 --check
```

**Sıradaki deney** orijinal masaya dokunmadan yapılabilir. Keçe, bağlantı dikişi, gergi hattı, kapalı konum sensörü ve gerçek kanadı içeren sökülebilir kupon üret. Önce kapalı kart dönüşünü ve ek kartın takılmadan serilmesini, ardından süpürge dudağının aynı bölgeden kart biriktirmeden geçmesini dene. Son olarak konsolu söküp yeniden tak ve aynı açıklıkları yeniden ölç.
