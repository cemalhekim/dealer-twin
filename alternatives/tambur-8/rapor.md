# TAMBUR 8: sekiz kart taşıyan SCARA krupiye

TAMBUR 8, yarışmanın üç süre şartını fizik benzetiminde sağlıyor. İlk 16 kartı önceki tasarımlardan belirgin biçimde hızlı dağıtıyor. Hiçbir parça henüz gerçekte denenmedi.

| Şart | Sınır | TAMBUR 8 | ORBIT 01 | ASTRA 04-S |
|---|---|---|---|---|
| Kart dağıtma, en yavaş kart | 650 ms | **551 ms** | 524 ms | 530 ms |
| Deste değişimi | 30 s | **6,65 s** | 2,32 s | ölçülmedi |
| Masa temizliği, 19 kart | 5 s | **2,40 s** | 2,58 s | 4,74 s |
| Masa temizliği, 33 kart | 5 s | **2,46 s** | 4,27 s | ölçülmedi |
| İlk 16 kart | – | **3,15 s** | 4,93 s | 7,43 s |

Diğer iki tasarımın değerleri kendi raporlarındandır. Modellerin fizik ayrıntısı farklı olduğu için karşılaştırma yaklaşıktır. TAMBUR 8’in deste değişimi süresine masadaki kartların toplanması, 0,50 s kontrol ve ilk kartın konması da dahildir.

**Süre nasıl ölçüldü.** İlk 16 kartta, bir önceki kartın durmasından bu kartın durmasına ve pedin bırakmasına kadar. Sonradan istenen kartlarda, istekten kartın durmasına kadar. Yarışmanın resmi ölçüm tanımı herkese açık sayfada yazmıyor; bu tanım bir varsayımdır.

## Önceki çözümden farkı

ASTRA 04’te SCARA robot her kart için besleyiciye geri döner. TAMBUR 8’de aynı sınıf robotun ucunda sekiz vakum pedli bir tambur vardır. Robot sekiz kartı bir seferde alır, sonra oyuncudan oyuncuya kısa adımlarla ilerler. Bu yüzden kartlar arası sürenin çoğu 161–245 ms olur; yalnızca besleyiciye uğranan tek aralık 551 ms sürer.

## Nasıl çalışıyor

- SCARA’nın ucunda tek vakum yerine sekiz vakumlu bir tambur vardır. Kol besleyiciye her kart için değil, sekiz kartta bir uğrar.
- Oyuncunun önünde robotun kendi dikey ekseni beklemez: tambur 45° ilerler, sıradaki ped yaklaşık 24 mm iner, kartı durur hâlde bırakır.
- Besleyici masanın altındadır. Sekiz yuvalı döner tabla, robot kart dağıtırken arkada dolar. Tambur üstüne gelince sekiz pedin hepsi aynı anda kart alır.
- Kapalı kart, masanın altındaki kapalı döner kasette önceden çevrilir. Kaset dönerken alçalır, böylece masanın üstüne çıkmaz. Tamburun kendisi ışık geçirmez bir örtüdür.
- Açılma sırası gelince keçeye gömülü vakumlu plaka kapalı kartı çevirir.
- Temizlikte tamburun çevresindeki yarım halka iner ve 1. oyuncudan başlayıp bütün kartları tek geçişte sağdaki açıklığa götürür.
- Yedek deste yan yuvada hazır bekler. Değişimde kızak 110 mm kayar; robotun desteyi taşıması gerekmez.
- Split’te ve hatalı kartta boş bir ped üstteki kartı vakumla alıp yerine koyar.

## Testler

**Tam el.** 19 kartlık el, baştan sona kesintisiz tek bir fizik koşusudur: torku sınırlı eklemler, esneyen kol, bükülen kartlar ve gerçek temas. En büyük yerleşim sapması 0,5 mm. Tambur masadaki hiçbir karta değmedi.

**Zorlanmış koşullar.** 42 / 49 tam el koşusu bütün şartları sağladı. Robot torku, kol esnekliği, kart sertliği ve kıvrıklığı, sürtünme, keçe yüksekliği ve vakum gecikmesi değiştirildi. Sağlamayanlar:

- Robot torku ve ivmesi %50: en yavaş kart 691 ms.
- Robot torku ve ivmesi %40: en yavaş kart 747 ms.
- Vakum 35 ms geç bırakır: en yavaş kart 3732 ms, bir kart yerinden 111 mm saptı, ped masadaki bir karta değdi, bir kartın yüzü yanlış kaldı, kapalı bir kart 1076 ms göründü.
- Kıvrık kartlar, yaklaşık 0,8 mm: kapalı bir kart 4 ms göründü.
- Pürüzlü keçe, μ = 0,75: 3 kart masada kaldı.
- Rastgele 1: en yavaş kart 660 ms.
- Rastgele 16: en yavaş kart 838 ms, 2 kart masada kaldı, bir kart yerinden 32 mm saptı, ped masadaki bir karta değdi, bir kartın yüzü yanlış kaldı.

Kıvrık kart (kenarda yaklaşık 0,8 mm) en zayıf noktadır: Rastgele 16’da ped kalkarken kart yaylanıp yerinden fırladı. Pedin yeni kartı bastırırken alttaki karta kuvvet iletmesi değme sayılmadı; kart yine de ölçülen örneklerde en çok 1,7 mm kaydı. Çok pürüzlü keçede süpürge 1,2 yerine 1,0 m/s ile çalıştırılınca kart kalmadı ve toplama 2,82 s sürdü.

**Kart toplama.** 17, 33 ve 40 kart tek geçişte, 2,47 s içinde toplandı. Süpürgenin dudağı keçeden 0,15, 0,25, 0,35 mm yukarıda kalınca 25 karttan 16, 23, 22 tanesi masada kaldı. Dudağın keçeye değmesi şarttır.

**Rastgele eller.** 300 rastgele el: 1 ile 7 arasında oyuncu, temel strateji, split ve ikiye katlama. Bu test yalnızca hareketi hesaplar, temas fiziği içermez. Dağıtımda kart arası en çok 614 ms, istenen kartta 690 ms, krupiyenin kartında 353 ms. 650 ms'yi aşan: dağıtımda 4142 kartın 0 tanesi, istekte 1226 kartın 3 tanesi. Oyuncular ortalama 0,8 s düşünür. Oyuncular hiç düşünmeden, kart durduğu anda yeniden isterse en uzun bekleme 791 ms olur ve istenen 1226 kartın 79 tanesi 650 ms'yi aşar. Bunun nedeni, tamburun o anda boşalmış olması ve besleyiciye uğramasıdır. Robot ivmesinin yalnızca %60'ı kullanılabilirse dağıtımda en uzun aralık 658 ms olur ve 4142 kartın 1 tanesi sınırı aşar. Yedi oyunculu ilk dağıtım ortalama 3,24 s sürer. Bir elde en çok 30 kart kullanıldı. Dağıtım, 1 ile 6 oyuncu için tam temas fiziğiyle de koşuldu: en yavaş kart 551 ms, en büyük sapma 0,4 mm, bütün yüzler doğru: evet.

**Kapalı kartlar.** Dağıtılmamış ve kapalı kartların yüzü 37 oyuncu ve stüdyo kamerasına toplam 0 ms göründü. Tambur, kapak ve masa sayılmadan aynı kontrol kartları görüyor, yani kontrol çalışıyor.

**Split.** Eller 0,33 s içinde ayrıldı, iki yeni kart 0,66 s sonunda masadaydı.

**Tek kart ayırma.** Desteden kart alma ayrı bir tezgâhta denendi: kart–kart sürtünmesi 0,20–0,45, merdane sürtünmesi 0,6–0,9, yarık 0,36–0,48 mm. 40 / 40 denemede tek kart çıktı. Tezgâhta kartların birbirine yapışması yok ve hiçbir koşulda hata üretilemedi; bu yüzden sonuç gerçek kartla doğrulanmadan kesin sayılmamalı. Tasarımda ayrıca çift kart sensörü var.

**Eklemler.** Tork, katalogdaki 0,30 s çevrimin gerektirdiği tepe değerin en çok %99’u; etkin tork %31. Eklem hızları katalog sınırının en çok %90’ı.

## Testler sırasında çıkan sorunlar

Bunlar tasarım değiştirilerek giderildi:

- Vakum 10 ms geç bıraktığında tambur kartı sürüklüyor ve kart 23 mm kayıyordu. Ped artık kartın üstünde 15 ms daha bekliyor. En yavaş kart bu yüzden 536 ms’den 551 ms’ye çıktı.
- Kapalı kartı çeviren kaset dönerken masanın üstüne çıkıyor ve tambura çarpabilirdi. Kaset artık dönerken 26 mm alçalıyor.
- Dört oyunculu ellerde besleyiciye kötü bir anda uğranıyor ve bir kart 704 ms sürüyordu. Tambur artık her zaman krupiyenin ilk kartından hemen sonra doluyor.
- Bekleyen kartlar kapak açılırken kameralara görünüyordu. Açıklık küçültüldü, tamburun kenarı büyütüldü.

## Gerçekte bu hızlara çıkabilir mi?

Hesaba göre evet, ama robot satıcısından doğrulanması gerekir. Robotun sınırları katalogdaki 2 kg’lık 0,30 s çevrimden hesaplandı ve planlayıcı bunun üstüne çıkmıyor. Tambur, 1,95 kg ile bu yükün içinde kalacak şekilde varsayıldı; J4 ataleti 0,028 kg·m² ile katalog sınırı olan 0,1’in altındadır. Kol torkun ve ivmenin yalnızca %60’ını verebilse en yavaş kart 649 ms, %50’sini verebilse 691 ms olur. Pedlerin hızı (0,5 m/s) seçilen silindirin katalogdaki en yüksek hızıdır. Tambur 4 m/s’nin üstüne çıktığı için oyuncularla arasında koruma gerekir.

**Bu çalışmanın kanıtlamadıkları**

- Hiçbir parça gerçekte üretilip denenmedi. Süreler fizik benzetiminden, rastgele eller ise yalnızca hareket hesabından gelir.
- Tamburun kütlesi (1,95 kg), kolun iç kütleleri, J3 ve J4 ivmeleri katalogda yok; varsayıldı. Robot, katalog çevriminden çıkan torkun %60’ını veremezse 650 ms aşılıyor.
- Çok hızlı oyunda sınır aşılabilir: tambur boşaldığı anda oyuncu hemen kart isterse bekleme 650 ms’yi geçebiliyor.
- Süpürgenin dudağı keçeye değmek zorunda. Keçeden 0,15 mm yukarıda kalırsa kartların çoğu masada kalıyor.
- Belirgin kıvrık kartlar (kenarda yaklaşık 0,8 mm) bazen yaylanıp yerinden oynuyor. Kıvrık kart desteye girmemeli; ped çekilişi de yumuşatılmalı.
- Vakumun kartı tutması, kopmayan bir bağ olarak modellendi; hesaplanan yanal kuvvet, sürtünmenin taşıyabileceğinin yaklaşık yirmide biridir. Hava akışı, valf süreleri (6 + 12 ms) ve gerçek kart yüzeyi denenmedi.
- Kapak, kızak (0,60 s) ve deste kontrolü (0,50 s) süreleri varsayımdır.
- J4 ekseninin toplam dönüşü katalogdaki 1000° sınırına yakındır; hortum ve kablo geçişi ayrıca tasarlanmalıdır.
- Kart okuyan kamera ve çift kart sensörü benzetilmedi. Çevirme plakasının keçedeki yuvası modelde yoktur.
- Ayrıntılı CAD çizimi ve fiyat yoktur.
- Yarışmanın süreyi tam olarak nasıl ölçtüğü herkese açık sayfada yazmıyor.

**İlk yapılacak deneyler**

- Tek ped ve gerçek kartla bırakma deneyi: 24 mm inme, bırakma ve kalkma 100 ms içinde temiz oluyor mu?
- Robot satıcısından, 2 kg ve 0,028 kg·m² yükle kısa hareketlerin (150–400 mm) süresini istemek.
- Yarım halkayı gerçek keçede 33 kartla denemek.
- 10.000 kartlık tek kart ayırma deneyi.

## Dosyalar

- `TAMBUR-8.html`: 3B görüntüleyici. Dört kayıt içerir: tam el, deste değişimi, split ve 33 kart toplama.
- `parca-listesi.csv`: parçalar, katalogdan okunan değerler ve varsayımlar. Fiyat araştırılmadı.
- `kart-sureleri.csv`, `dayaniklilik.csv`: ölçümlerin tamamı.
- `tambur-8-kaynak.zip`: benzetim ve görüntüleyici kodu.
