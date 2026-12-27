# ORBIT 01: sıfırdan robot krupiye

ORBIT 01, yarışmanın üç süre şartını da fizik benzetiminde sağlıyor. Hiçbir parça henüz gerçekte denenmedi.

| Şart | Sınır | ORBIT 01 | ASTRA 04-S (önceki tasarım) |
|---|---|---|---|
| Kart dağıtma, en yavaş kart | 650 ms | **524 ms** | 530 ms |
| Deste değişimi | 30 s | **2,32 s** | ölçülmedi |
| Masa temizliği, 19 kart | 5 s | **2,58 s** | 4,74 s |
| Masa temizliği, 33 kart, iki geçiş | 5 s | **4,27 s** | ölçülmedi |
| İlk 16 kart | – | 4,93 s | 7,43 s |

ASTRA 04-S değerleri kendi raporundan alındı. İki modelin fizik ayrıntısı farklı olduğu için karşılaştırma yaklaşıktır.

**Süre nasıl ölçüldü.** İlk 16 kartta, bir önceki kartın durmasından bu kartın durmasına kadar. Sonradan istenen kartlarda, istekten kartın durmasına kadar. Yarışmanın resmi ölçüm tanımı herkese açık sayfada yazmıyor; bu tanım bir varsayımdır.

## Nasıl çalışıyor

Destenin tamamı kolun ucunda taşınır, bu yüzden kol her kart için hazneye geri dönmez. Kol oyuncunun önünden 1 m/s ile geçerken merdaneler kartı aynı hızla geriye bırakır. Kartın masaya göre hızı sıfır olur ve kart serilir.

- **Kapalı kart:** Kanalın iki çıkışı vardır. Arka çıkış kartı açık, ön çıkış kapalı serer. Kapalı kart, masaya gömülü vakumlu plakayla 0,28 s içinde açılır.
- **Temizlik:** Koldaki kavisli süpürge iner ve bütün kartları tek geçişte 7. oyuncunun yanındaki yarığa götürür.
- **Deste değişimi:** Kol boş hazneyi bir yuvaya bırakır, yandaki yuvadan dolusunu alır.
- **Split:** Başlıktaki silikon parmak üst kartı yana çeker; eller 0,67 s içinde ayrılır.
- **Takip:** Her kart kanalda kamerayla okunur. Çift kartı ultrasonik sensör, kaymayı çıkıştaki ışık bariyeri yakalar.

## Testler

**Tam el.** 19 kartlık el, baştan sona kesintisiz tek bir fizik koşusudur: torku sınırlı motorlar, esneyen kol, bükülen kartlar ve gerçek temas. En büyük yerleşim sapması 2,6 mm. Başlık masadaki hiçbir karta değmedi.

**Zorlanmış koşullar.** 43 / 46 tam el koşusu bütün şartları sağladı. Kart sertliği, sürtünme, merdane aşınması, kol esnekliği ve ağırlık hesabı değiştirildi. Sağlamayanlar tasarımın sınırlarını gösterir: ana motorun yaklaşık 105 N·m vermesi ve süpürge dudağının keçeye değmesi şart.

- Süpürge ile keçe arasında 0,15 mm boşluk: 14 kart masada kaldı.
- Tork sınırı 80 N·m, ivme %70: en yavaş kart 704 ms.
- Kol ivmesi %50: en yavaş kart 854 ms.

**Kapalı kart.** Kartın yüzü, hazneden çıkışından açılana kadar 37 kameranın hiçbirine görünmedi. Gövde ve örtü kaldırılınca aynı kontrol 510 ms görünürlük buldu, yani kontrol çalışıyor.

**Rastgele eller.** 400 rastgele el, oyuncu sayısı 1 ile 7 arasında, temel strateji ve split ile. Bu test yalnızca hareketi hesaplar; kartın durması için her karta 120 ms eklenir. Dağıtımda kart arası en çok 561 ms, istenen kartta en çok 419 ms, krupiyenin kartında en çok 456 ms. Bir elde en çok 29 kart kullanıldı. Oyuncu, kart durur durmaz yeniden isterse sonraki kart 277 ms sonra masadadır.

**Tek kart ayırma.** Haznenin önünden kart alma ayrı bir tezgâhta denendi: kart–kart sürtünmesi 0,20–0,45, merdane sürtünmesi 0,6–0,9, yarık 0,36–0,55 mm. 37 / 37 denemede tek kart çıktı. İtici baskısı bilerek gevşetilmediğinde ikinci kart sürüklendi; bu yüzden kart kanala girince baskı %20’ye iner.

**Ana motor.** Tepe tork 105 N·m, etkin tork 30 N·m. Seçilen motorun katalog değerleri 180 ve 60 N·m. Kol varsayılandan 4 kg ağır çıkarsa tepe tork 151 N·m olur ve şartlar yine sağlanır.

## Testler sırasında çıkan sorunlar

Bunlar tasarım değiştirilerek giderildi:

- Süpürgenin yan duvarları kısayken bir kart dışarı kaçıyordu. Duvarlar 260 mm’den 340 mm’ye uzatıldı.
- Çok sert kart kanalda sıkışıyordu. Merdane baskısı 12 N’a çıkarıldı ve boğaz merdanesi, kart gerçekten geçene kadar itmeye devam ediyor.
- Sert kapalı kart serildikten sonra yaylanıp yüzünü gösterebiliyordu. Ön çıkışa eğik bir baskı plakası eklendi.
- Okuyucunun önü açıktı ve bekleyen kart görülebiliyordu. Işık geçirmeyen bir örtü eklendi.

## Gerçekte yapılabilir mi?

Hızlar ve ivmeler hazır endüstriyel parçaların sınırları içinde. Kol ucu 7,2 m/s’ye ulaştığı için oyuncularla arasında şeffaf bir koruma gerekir.

Belirsiz olan, hareket hâlinde kart sermenin doğruluğu. Bunun için yayımlanmış bir ölçüm bulunamadı; tasarımın en büyük riski budur. İvme yarıya indirildiğinde en yavaş kart 854 ms oluyor.

**Bu çalışmanın kanıtlamadıkları**

- Hiçbir parça gerçekte üretilip denenmedi. Süreler fizik benzetiminden, rastgele eller ise yalnızca hareket hesabından gelir.
- Deste değişimindeki kilit (iki kez 0,20 s) ve kontrol (0,25 s) süreleri varsayımdır. Haznenin yuvaya girişi kusursuz kabul edilir.
- Hareket hâlinde, eşit hızla kart sermenin doğruluğu için yayımlanmış bir ölçüm bulunamadı. Tasarımın en büyük riski budur.
- Kart sertliği ve sürtünme değerleri varsayımdır. Bu yüzden geniş bir aralıkta denendi.
- Tam el koşusunda kartın hazneden kanala geçişi benzetilmez; kart kanalda hazır başlar. Bu geçiş ayrı tezgâhta denendi.
- Başlık, araba ve kol kütleleri tahmindir; tartılmadı. Kolun kendi ağırlığıyla sarkması ve motorun devrilme momenti hesaplanmadı. Ayrıntılı CAD çizimi yoktur.
- Çevirme plakasının keçedeki yuvası modelde yoktur. Süpürgenin silikon dudağı keçeye 0,3 mm bastırır kabul edildi; keçeyle arasında 0,15 mm boşluk kalırsa kartların çoğu masada kalıyor.
- Kamera okuması ve çift kart sensörü yalnızca katalog değerleriyle seçildi, benzetilmedi.
- Yarışmanın süreyi tam olarak nasıl ölçtüğü herkese açık sayfada yazmıyor.

**İlk yapılacak deneyler**

- Tek başlık ve düz bir kızakla, 1 m/s’de gerçek kart serme deneyi: sapma 6 mm’nin altında kalıyor mu?
- Gerçek kartların sertlik ve sürtünme ölçümü.
- 10.000 kartlık tek kart ayırma ve kart aşınması deneyi.
- Süpürgenin gerçek keçe üzerinde 33 kartla denenmesi.

## Dosyalar

- `dist/ORBIT-01.html`: 3B görüntüleyici. Dört kayıt içerir: tam el, deste değişimi, split ve 33 kart toplama.
- `docs/parca-listesi.csv`: parçalar, katalogdan okunan değerler ve varsayımlar. Fiyat araştırılmadı.
- `out/kart-sureleri.csv`, `out/dayaniklilik.csv`: ölçümlerin tamamı.
- `orbit/`, `viewer/`, `tests/`: benzetim, görüntüleyici ve test kodu. Komutlar `README.md` içinde.
