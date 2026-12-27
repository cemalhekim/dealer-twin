# Geniş bant ve tek çıkış merdanesi

**Karar** — Serbest düşüşü kesmek için sığ bir alıcı mantıklı. Dağınık kartları tek çıkışa akıtmak içinse yalnız bir bant ve daralan iki duvar yeterli görünmüyor. Önce yarım halkanın getirdiği yığından tek kartı güvenle ayırabildiğimizi deneyle gösterelim. İki elde de üst yüzler masa kenarında doğruydu. Tek kart yanlışlığı düşme sırasında oluştu.

## Kenarda durum

[Betik](belt.py) [Hibrit 03](../../out/exports/Hibrit-03.html) kaydındaki her esnek kartı yedi yüzey parçasından yeniden kurar. Süpürme emrini sıfır alır, kartın ilk köşesinin Y ≤ 0 olduğu ilk kayıt karesini seçer. Açı, uzun eksenin ilerleme doğrultusundan sapmasının dar açısıdır. Giriş zamanı ilk köşe içindir, tüm kart henüz teslim alınmış sayılmaz. Veriler 200 Hz oynatma kaydından gelir ve her kart her karede saklanmayabilir.

| Hesap | 19 kart | 33 kart |
|---|---:|---:|
| İlk ve son giriş | 1,982–2,187 s | 1,985–2,230 s |
| En yoğun 50 ms'de gelen | 10 | 15 |
| Köşelerin X aralığı | 365,65–703,93 mm | 369,42–700,51 mm |
| Yüzü yukarı | 19 | 33 |
| En düşük merkez normalinin Z bileşeni | 0,9997 | 0,9984 |
| Düzlem içi sapma | 22,28°–89,33° | 4,74°–89,37° |
| Mevcut açıyla 67 mm ağza sığan | 0 | 0 |
| Mevcut açıyla 92 mm ağza sığan | 3 | 4 |

Son iki satır yalnız enine izdüşüm kontrolü. Kartı merkezlemeyi ve yan duvar sürtünmesini ihmal ediyor. 92 mm açıklıkta uzun ekseni kanala paralel çıkan bir kart da geçebilir, ardından enlemesine yatan kartlara takılır. Genişliği denetlemek tek başına aynı yönü garanti etmez.

## Masaya dokunmadan denenebilecek düzen

- Alıcıyı masa arkasında X=330…730 mm boyunca kur. 400 mm net bant genişliği iki örnekte en az 26 mm yan pay bırakır. Bu değer farklı elleri garanti etmez.
- İlk prototipte bant üst yüzeyi masadan 20 mm aşağıda olsun. Başlangıçta yaklaşık 120 mm açık giriş bırak. Sonrasında üst kılavuzu Z=−7…−5 mm'ye al. 13 mm boşluğa ideal düz 33 kartın 9,9 mm kalınlığı sığar. Toleranslar, dalgalanma, üst üste kıvrılan kartlar ve açık girişte takla henüz ölçülmedi. Kılavuzun altına tamamen girmiş rijit bir kart 63 mm kısa kenarını dik konuma getiremez. Basit düşme mesafesi tek başına devrilmeyi engellemez.
- [Halka merkezi](../../alternatives/hibrit/hibrit/cell.py) Y=−245 mm'ye kadar gelir. Keçe seviyesine çıkan sabit karşı merdane veya üst kapak süpürgeye çarpabilir. Tüm park ve geri dönüş boyunca açıklığı denetle.
- Bant hızlı boşaltma öncesi yığını bekletsin. En alttan alma merdanesi ve fren rulosu kartları tekilleştirsin. Geçen kartın iki köşesini izleyen sensörlerle hizayı kontrol et. Pasif yan dayama yeterli olmazsa iki ayrı tahrikli yarım merdane gerekir. Bu durumda basitlik avantajı azalır. Yaklaşık 90° düzeltmenin sıradan küçük açı düzeltimiyle yapılabileceğini varsaymıyoruz.
- Uzun kenarı önde girecek şekilde 92 mm ağız ve 63 mm ilerleme kullan. Mevcut kaseti düzlemde 90° çevir. Sabit dayama ve yaylı taban son kartı kısa düşüşle karşılasın. Çift kart, ters yüz, sıkışma ve beklenen adetle farkta dur. Ters kartın otomatik düzeltilmesi gerekiyorsa bu sade çözüm tek başına yetmez.

## Zaman taraması

[Sonuçlar](belt.json) her el için 324 ayar içerir. İlerleme boyu 63 veya 88 mm, açıklık 10/20/30 mm, hat hızı 0,6–1,6 m/s arasında 0,2 m/s artışlarla, giriş gecikmesi 0/200/400 ms, kart başına ilave süre 0/20/40 ms. Son yerleşme 100 ms varsayıldı. Her kartın çıkışı önceki çıkış ile kendi girişinin gecikmeli zamanından büyük olanına bir hat adımı eklenerek hesaplanır. Adım, ilerleme boyu ve açıklığın toplamının hat hızına bölümü ile kart başı ek sürenin toplamıdır. Aynı hesap bağımsız kapalı formülle kontrol edildi.

| İlerleme | Hız | Giriş gecikmesi | 19 kart | 33 kart |
|---|---:|---:|---:|---:|
| 88 mm | 1,2 m/s | 200 ms | 4,372 s | 5,915 s |
| 88 mm | 1,6 m/s | 200 ms | 3,945 s | 5,173 s |
| 63 mm | 1,2 m/s | 200 ms | 3,976 s | 5,228 s |
| 63 mm | 1,4 m/s | 200 ms | 3,788 s | 4,901 s |
| 63 mm | 1,4 m/s | 400 ms | 3,988 s | 5,101 s |

Bu beş satırda açıklık 20 mm ve ek süre 20 ms. **4,901 s ideal bir kuyruk hesabı.** Ayırma ve hizalama başarılı, istasyonlar gecikmesiz hazır ve çıkış kesintisiz kabul edildi. Bu ayarda 33. kartın önü geldiğinde ilk kart henüz çıkmamış olur. Tampon bütün eli almalı. 99 ms toplam pay tek sıkışmada tükenebilir. Bu hesapta yaklaşık 757 kart/dakika eşdeğer hizmet hızı gerekir. 19 kart için 243, 33 kart için 67 ayar 5 saniyenin altında. Bunlar başarı olasılığı değildir.

## Dayanak ve deney sırası

[US10926164B2](https://patents.google.com/patent/US10926164B2/en) düzenli iskambil destesinden en alttaki kartın sürtünme tekeriyle alınmasını ve kartların tek tek toplanmasını açıklıyor. Bizim girişimiz çok açılı, örtüşen bir yığın. [WO2010089766A1](https://patents.google.com/patent/WO2010089766A1/en) ayrık merdaneler ve iki algılayıcıyla eğik kâğıt düzeltmesini örnekliyor. [MFT AccuTipping](https://mftautomation.com/high-speed-tipping/) başka bir uygulamada sürekli 500 ürün/dakikaya kadar hız bildiriyor. [Kern 972](https://www.kernworld.com/en/systems-solutions/kern-3600) hazır sayfalarda saatte 45.000 adet, yani dakikada 750 adet bildiriyor. Bu örnekler giriş sorununu çözmüyor ve kartlarla aynı hız için güvence vermiyor.

1. Tekilleştirici eklemeden önce alçak girişin farklı kartlarda takla ve sıkışmayı önleyip önlemediğini yandan ve üstten kaydet.
2. En yoğun iki giriş kaydını fiziksel tezgâhta tekrarla. 33 kartın tamamının sayıldığını, tek yönünü, yüzünü, kenar hasarını ve kılavuzdaki son açı farkını ölç. Sıkışmaları süre hesabına kat.
3. Alttan alma, düzeltme ve kasete bırakma zamanı sınırda kalıyorsa girişte yığını hiç oluşturmayan paketli çözümü seç. Bu aşamada ikinci bir hizalama robotuna yatırım önermiyorum.

Tekrar için depo kökünde NumPy ve Shapely bulunan ortamla `python engineering/h04/belt.py` çalıştırılır.
