# C · Krupiye ve oyuncu ellerini ayrı ayrı toplamak

**En küçük masa değişikliği için bir başlık deneyi öneriyorum.** Aynı Stäubli TS2-80, yedi oyuncuyu ve krupiyenin iki kart grubunu ziyaret eder. Başlık kartları keçeden yüzleri yukarıdayken alır. Kartlar düşmeden istiflenir. Bu seçenekte yarım halka, geniş toplama tepsisi, ikinci XY taşıyıcı ve ters kartı düzelten çeneler kaldırılır. Uçta kullanılan kartlara ayrılmış bağımsız kaset ve onu dolduran bir mekanizma gerekir. Uç düzeyinde parça sayısı ve yük artabilir.

## Taslak

- Dağıtıcıyı kapatmadan yaklaşabilen, toplamaya geçince aşağı açılan bir çerçeve öngördüm. 140 × 170 mm iç açıklık, 3 mm duvar ve köşeleri yuvarlatılmış alt dudak ilk deneme ölçüleridir. Çerçeve oyuncunun el açısına döner.
- İki kart tam yan yana geldiyse aynı düzlemde birbirlerine bastırmak kartları büker. Bir taraftaki ince ve esnek dil önce bir kenarı kaldırmalı. Karşı baskı yana kaçmayı sınırlamalı. Ardından hareketli kılavuzlar kartları aynı köşeye dayamalı. Keçeye takılma, tek kartı altta bırakma ve kart çizilmesi kritik risklerdir.
- Karelenmiş paketi alttan yukarı itmek için geri dönüşü engelleyen tutucular ve yay baskılı bir üst plaka düşünülüyor. Kamla birbirine bağlanmış bir tahrik denenebilir. Bu, tasarlanıp test edilecek bir mekanizma. 33 kart tek sütunda 9,9 mm ve 59,4 g yapar. Dağıtım haznesinden fiziksel olarak ayrılmalıdır. Son durakta paketin tamamı bir defada sabit kasete aktarılır.
- Tüm kartlar açık olmadan başlama. Masada kalan, sıkışan veya yönü bilinmeyen kart varsa yeni dağıtıma izin verme. Gerçek oyunda krupiye kapalı kartı hiç açmayacaksa yön düzeltme ayrı bir işlemdir. İki örnekte de kartlar süpürme öncesinde açıktı. Değişik kart sayılarında, split sonrasında ve masadan kayan kartlarda sabit duraklar yeterli olmayabilir.

## Ölçü kontrolü ve tasarım değişikliği

[Hibrit 03](../../out/exports/Hibrit-03.html) kayıtlarından temizlik başlangıcındaki her kartın deforme olmuş kenarlarını çıkardım. Dört kartlı en geniş oyuncu grubu 106,50 mm, en uzun grup 158,41 mm çıktı. Krupiyenin beş kartı birlikte 247,90 mm genişliğe ulaşıyor. İlk sekiz duraklı çözümde krupiye kartları çerçeveye sığmadı.

İkinci denemede krupiye elini iki gruba ayırdım. 33 kartlık örnekte D, 30–32 numaralı kartları ve E, 28–29 numaralı kartları alıyor. İndeksler sıfırdan başlar. İlk grubun merkezini 12 mm sola kaydırdım. 19 kartlık elde aynı sol durak ve ikinci grup için ölçülen merkez kullanıldı. Böylece iki örnekte de aynı açıklık yeterli oldu.

| Kayıt | Hedef kart ile iç kenar arasındaki en az pay | Dış duvardan komşu karta en az pay |
|---|---:|---:|
| 19 kart | 3,18 mm | 3,28 mm |
| 33 kart | 4,34 mm | 2,62 mm |

İkinci sütun fiziksel iniş anındaki çevreyi temsil eder. Üçüncü sütun daha önce alınmış kartları bile masada sayar. İki boyutlu ölçüler çerçeve içindeki dilleri, menteşeleri, eklemleri ve taşıma sırasında üç boyutlu çarpışmayı kapsamıyor. 2,62 mm pay, konum ve açı hataları ile yanal yaylanma birlikte bu değeri geçerse kaybolur.

## Zaman hesabı

[H02 hareket planlayıcısı](../../alternatives/hibrit/hibrit/h02.py) 2,9 kg uç yükü, 1 kg mil, %72 tahmini tork ve %88 eksen hızı ayarlarıyla kullanıldı. Konumlar yerel arka kenara göre mm, açılar +Y yönünden saat yönünde derece. Başlangıç (−329,09, 190), teslim noktası (530, −125). Oyuncu sırasını sabit tutup krupiyeyi sekiz farklı konuma ekleyerek en kısa rotayı aradım. En hızlısı 1 → 2 → 3 → D → E → 4 → 5 → 6 → 7 → kaset oldu. Tek tek hesaplanan bacak süreleri tam yolun 1 ms çözünürlüklü süresiyle aynı çıktı.

| Dokuz durak | 19 kart | 33 kart |
|---|---:|---:|
| Her durakta kasete dönen sürüm, yalnız hareket | 5,789 s | 5,716 s |
| Uçta biriktirme, yalnız hareket | 1,703 s | 1,644 s |
| Durak başına 200 ms ve tek boşaltma 200 ms | 3,703 s | 3,644 s |
| Durak başına 300 ms ve tek boşaltma 200 ms | 4,603 s | 4,544 s |
| Durak başına 400 ms ve tek boşaltma 200 ms | 5,503 s | 5,444 s |

[ARRISE](https://challenge.arriselive.com/) temizlik için 5 saniyenin altını hedefliyor. 19 kartta iniş, alma, hizalama, tutma, kaldırma ve kontrolün toplamı durak başına ortalama 344,1 ms’nin altında kalmalı. 33 kartta sınır 350,7 ms civarında. Ölçülen kol hareketleri proje modelinden geliyor. **Durak işlemleri ve 200 ms boşaltma birer bütçe varsayımı.** Bugünkü H02 modelindeki 35 mm kaldırma ve indirme komutlarının süreleri 130 ve 150 ms. Bunları seri uygularsak 19 kartta her durakta diğer işlemlere yalnızca 64 ms kalır. Bu nedenle 300 ms toplam duruşu garanti edemiyoruz. Daha kısa strok veya güvenli örtüşme araştırılmalı. Uç değişikliği nedeniyle mevcut hız ve tork varsayımları da yeniden doğrulanmalı.

## Kaynaklar ve karar deneyi

- [Stäubli TS2-80](https://www.staubli.com/us/en/robotics/products/industrial-robots/scara/ts2-80.html) 800 mm erişim ve 8,4 kg taşıma bildiriyor. 0,30 s katalog çevrimi 2 kg yük ve 25–300–25 mm içindir. Bu sayı kart alma süresinin kanıtı değildir.
- [İki parmakla düz zeminden ince nesne alma araştırması](https://www.sciencedirect.com/science/article/pii/S0921889017308898) bir taraftan alttan destekleme fikrine, [Heidelberg StackStar P](https://www-server1.heidelberg.com/global/en/print_and_packaging/finishing/folding/robotics/p_stacker.jsp) kâğıt paketlerini taşıma ilkesine örnek. İkinci sistem A5–A4 paketler içindir. Hiçbiri keçede 0,30 mm kalınlıklı kartın 300 ms içinde alınacağını göstermiyor.
- [US8579289B2](https://patents.google.com/patent/US8579289B2/en) kart yığını üzerindeki kuvveti kart sayısına bağlı ayarlama yaklaşımını açıklıyor. Farklı doluluk düzeylerinde ön yükü deneyle belirlemek gerekir.

**İlk fizik testi** robot satın almadan tek bir masaüstü mekanizmasıyla yapılabilir. Önce ayrı duran iki krupiye kartı, ardından tek kart ve üst üste dört oyuncu kartı denenmeli. Farklı aşınmada kartları her iki alma yönünde test edin. Yavaş çekimden en alttaki kartın kaçıp kaçmadığını, kenar izini, tutma sırasında yön değişimini ve tam durak süresini ölçün. Krupiyenin yan yana iki kartı güvenilir biçimde üst üste getirilemiyorsa bu seçeneği eleyin. Kartların masada tek yönlü olması, kavramanın da tek yönlü sonuç vereceğini tek başına göstermez.

[Betik](packet.py) ve [hesap çıktısı](packet.json) depo kökünden H02 Python ortamında yeniden üretilebilir.

```sh
python engineering/h04/packet.py
```

JSON içinde C 33 kart, C19 19 kart içindir. round ve full, krupiye elini bölmeden önce kullanılan sekiz duraklı karşılaştırmadır.
