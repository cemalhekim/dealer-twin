# AKIŞ 01: robotsuz krupiye masası

ARRISE LIVE Automated Dealer Challenge için, hiçbir robot kolu içermeyen tasarım. Her şey bilgisayar benzetimidir; gerçek parça üretilmedi.

Yarışma sayfası belirli bir robot biçimi istemiyor: *"Any mechanism or combination of technologies"* ([challenge.arriselive.com](https://challenge.arriselive.com/)). Robotsuz çözüm kurallara uygun.

## Sonuç

| Şart | Sınır | AKIŞ 01 | ORBIT 01 | ASTRA 04-S |
|---|---|---|---|---|
| Kart dağıtma, en yavaş kart | 650 ms | **{worst} ms** | 524 ms | 530 ms |
| Deste değişimi | 30 s | **{shoe} s** | 2,32 s | ölçülmedi |
| Masa temizliği, 19 kart | 5 s | **{c19} s** | 2,58 s | 4,74 s |
| Masa temizliği, 33 kart | 5 s | **{c33} s** | 4,27 s | – |
| İlk 16 kart | – | **{d16} s** | 4,93 s | 7,43 s |

Zorlanmış koşullarda {ok} / {n} tam el bütün şartları sağladı. {fail}

En yavaş tek kartta diğer iki tasarımdan biraz geridedir, çünkü 1. oyuncuya giden yol ana hattı geçip geri döner. Buna karşılık yolda aynı anda birkaç kart olduğu için ilk 16 kart belirgin biçimde kısa sürer.

## Nasıl çalışır

Robot yoktur; masanın kendisi makinedir.

1. **Deste** masanın arkasında yatık durur. Yarım ay biçimli bir merdane en alttaki kartı çeker. Kart okunur ve çift kart kontrolünden geçer.
2. **Ana hat** keçenin 50 mm altındadır. Kart 2 mm aralıklı bir kanalda, merdaneler arasında gider ve üç sırayı keser: krupiye, split elleri, oyuncu elleri.
3. **Kavşakta** kart 90° yön değiştirir ama kendisi dönmez. Bir merdane çifti bırakır, diğeri tutar.
4. **Çıkışta** bir klape kartı 60 mm yarıçaplı rampaya yönlendirir. Kart 8° eğimle, siperlik altındaki yarıktan çıkar ve keçeyle aynı düzlemdeki küçük banda oturur. Bant 20 mm ilerler; sonraki kart üstüne gelir ve yelpaze oluşur. Yarığın yan kenarları yukarı doğru 4 mm açılır; banda eğri oturan bir kart geri çekilirken ortalanır.
5. **Kapalı kart** masa altındaki bir halkadan geçerek ters çıkar. Açılırken aynı halkadan yeniden geçer.
6. **Split** için üst kart masa altına iner ve arkadaki split yerinden çıkar.
7. **Temizlikte** bantlar geri döner. Kartlar en yenisinden başlayarak tek tek içeri çekilir, yeniden okunur ve sırası bilinerek kutuya düşer.
8. **Deste değişiminde** iki gözlü bir kızak yana kayar. Boşalan göz oyun sürerken elle doldurulur.

15 çıkış modülü (7 oyuncu, 7 split, 1 krupiye) birbirinin aynısıdır. Arızalanan modül yedeğiyle değiştirilebilir.

## Bu hızlar gerçekte olur mu?

- **Kart hızı 3,8 m/s.** Banknot makineleri 11 m/s'ye çıkar ve saniyede 44 banknota kadar işler ([Wikipedia, Banknote processing](https://en.wikipedia.org/wiki/Banknote_processing)). Oyun kartı banknottan serttir; kıvrım yarıçapı bu yüzden 60 mm tutuldu.
- **Motor.** Bölge başına hesaplanan tepe moment 0,16 N·m, devir 4536 dev/dk. maxon EC-i 40 (100 W) için katalog: sürekli yaklaşık 0,21 N·m, durma momenti 1,85 N·m ve üstü, anma devri 3920–4390, en çok 8000 dev/dk ([katalog](https://www.maxongroup.com/medias/sys_master/root/9406692261918/Cataloge-Page-EN-310.pdf)). Merdanelerin ataleti tahmindir.
- **Klape 12 ms.** Kendrion PDM050 için katalog 10–20 ms verir ([Kendrion](https://www.kendrion.com/en/products-services/solenoids-actuators/rotary-solenoids/bistable-rotary-solenoids-pdm)). 20 ms ile sonuç dayanıklılık tablosundadır.
- **Deste kızağı.** 0,75 m/s ister; Oriental Motor EAS4 800 mm/s'ye çıkar ([katalog](https://www.orientalmotor.com/products/pdfs/2015-2016/E/EAS_Series-Linear_Actuators.pdf)).
- **Çift kart sensörü sınırda.** Seçilen ultrasonik sensörün gecikmesi yaklaşık 15 ms, kartın geçişi 23 ms sürer ([Pepperl+Fuchs](https://files.pepperl-fuchs.com/webcat/navi/productInfo/45/453554.pdf)). Üretici daha kısa süreyi istek üzerine sunuyor.

Kısaca: hızlar kâğıt taşıyan makinelerin bilinen aralığındadır. Kanıtlanmamış olan, gerçek oyun kartının binlerce geçişte sıkışmadan ve kenarı yıpranmadan bu yolu izlemesidir.

## Testler

- **Tam el:** 7 oyuncu, 19 kart; dağıtma, kart isteme, ikiye katlama, açma, krupiyenin kartı ve temizlik kesintisiz tek koşuda. En büyük yerleşim sapması {err} mm. Açılana kadar kapalı kartın yüzü 37 kamera konumunun hiçbirine görünmedi.
- **Split:** bir elde iki split, 20 kart. İkinci kart {split} s içinde ayrı ele geçti.
- **33 kart:** 7 oyuncuda dörder, krupiyede beş kart. Kutudaki kart sırası beklenen sırayla aynı.
- **Rastgele eller:** {pace}
- **Tek kart ayırma:** {sing}
- **Deste değişimi:** {shoetext}
- **Birim testleri:** {unit}

Testler tasarımı değiştirdi. İlk koşularda kartlar yarık kenarına takıldı, kapalı kart 8 ms göründü ve atık kutusu taştı. Bunun üzerine yarık ağzı genişletildi, siperliğin altına baskı plakası, kutuya alçalan taban eklendi. Benzetimin kendisinde de iki hata bulunup düzeltildi. Son tablo bütünüyle son sürümle koşuldu; rastgele koşulların 13–24 arası, düzeltmelerin yapılmasında kullanılmadı.

Kart başına süreler `kart-sureleri.csv`, bütün zorlanmış koşullar `dayaniklilik.csv` içindedir.

**Süre tanımı (varsayım).** İlk 16 kartta süre, bir önceki kartın durmasından bu kartın durmasına kadardır. Sonradan istenen kartlarda istek anından ölçülür. Yarışma kendi tanımını yayımlamıyor.

## Sınırlar ve varsayımlar

{limits}

## İlk yapılacak deneyler

{next}

## Kaynağı çalıştırma

`akis-01-kaynak.zip` içinde: `python3 -m akis.round round|split|full` (tek koşu), `python3 -m akis.robust cases`, `python3 -m pytest tests`, görüntüleyici için `cd viewer && npm i && node build.mjs`. Python paketleri: mujoco, numba, numpy, pytest.
