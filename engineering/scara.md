# ASTRA 03 için SCARA seçimi

26 Aralık 2026 · [Hesap tablosu](scara.csv) · [Hesap kodu](../physics/scara_screen.py) · [Mevcut dağıtım](central-feed.md)

**Prototip için Stäubli TS2-100, 400 mm Z, taban montajı ve CS9 kontrolcü seçiyorum.** Tabanı mevcut konumunda ve dirseği pozitif çözümde tutuyorum. Bu seçim üreticiyle yüklü çevrim deneyi içindir. Simülasyonda çalışan Epson GX10-C854S yerinde kaldı.

**Standart çevrimde en hızlı eşleşme Mitsubishi RH-12FRH85 ve RH-20FRH85.** İkisi de 2 kg yükle 25–300–25 mm gidiş dönüşte 300 ms bildiriyor. [MELFA FR kataloğu, s. 47–48](https://dl.mitsubishielectric.com/dl/fa/document/catalog/robot/l%28na%29-09091eng/l09091e.pdf). ASTRA'da tek yön yatay mesafe 610 mm'ye kadar çıkıyor. Merkezden kenara dönerken omuz ve dirseğin ayrı ayrı ulaşabildiği hız belirleyici. Üreticinin standart çevrimini kart süresi olarak kullanmak burada sıralamayı tersine çeviriyor.

## Mevcut rotada ne oluyor?

20 model veya varyantı, 11 markayı, iki taban konumunu ve erişilebilen her rota için iki dirsek yönünü taradım. Tablo mevcut taban ve mevcut dirsek yönünü kullanıyor. Karşılaştırma ortak bilek izine bağlı. Farklı markalara özgü en iyi yolları bulma iddiası taşımıyor.

| Model | Dağıtımda en yoğun eksen / katalog sınırı | İlk 16 kart, %90 hız senaryosu | En uzun aralık | 650 ms üzeri |
|---|---:|---:|---:|---:|
| [Stäubli TS2-100](https://www.staubli.com/content/dam/robotics/products/robots/ts2/TS2-100-4-axis-product-data-sheet-EN.pdf) | %85 | **9,78 s** | **630 ms** | **0** |
| [Shibaura THE1000](https://www.shibaura-machine.co.jp/documents/en/product/robot/download/th/catalog/ROB-SCARA-EN-04.pdf) | %164 | 11,47 s | 916 ms | 11 |
| [FANUC SR-12iA](https://www.fanucamerica.com/docs/default-source/fanuc-robot-datasheets-new/sr-12ia-product-information.pdf?sfvrsn=4864c3f0_2) | %138 | 11,63 s | 815 ms | 12 |
| [Mitsubishi RH-20FRH10035](https://dl.mitsubishielectric.com/dl/fa/document/catalog/robot/l%28na%29-09091eng/l09091e.pdf) | %189 | 12,56 s | 1.042 ms | 12 |
| [ABB IRB 930-12/0.85](https://library.e.abb.com/public/8894fdd19b354352a3aed506fa1606b4/IRB%20930_datasheet_20231206.pdf) | %195 | 13,42 s | 1.108 ms | 13 |
| [Mitsubishi RH-12/20FRH8535](https://dl.mitsubishielectric.com/dl/fa/document/catalog/robot/l%28na%29-09091eng/l09091e.pdf) | %177 | 14,43 s | 1.020 ms | 16 |

%90 benim seçtiğim duyarlılık varsayımı. Her hamlenin mevcut 230 ms süresini korudum ve sadece gerekli yerde yavaşlattım. Hız tavanları %100 alınsa ve daha kısa hareketlere izin verilse bile aynı izde FANUC'un en uzun aralığı 749 ms, Mitsubishi 850'nin 933 ms çıkıyor. Bu sonuçlar örneklenmiş hareketlere ait. Gerçek motor ivmesi, kontrolcü interpolasyonu, oturma süresi, hortum yükü ve ısınma süreyi değiştirebilir.

## TS2-100 seçimindeki iki koşul

[Üretici verisi](https://www.staubli.com/global/en/robotics/products/industrial-robots/scara/ts2-100.html) ve [ölçülü teknik çizim](https://www.staubli.com/content/dam/robotics/products/robots/ts2/TS2-100-4-axis-product-data-sheet-EN.pdf) 580 + 420 mm kol, 8,4 kg kapasite, 350 ms standart çevrim ve isteğe bağlı 400 mm strok veriyor. 200 mm strok turdaki 250,6 mm düşey hareketi karşılamıyor. Katalogda 206 mm iç erişim belirtiliyor. Çizim ve ±160° dirsek sınırıyla daha ihtiyatlı 234,5 mm kullandım. Besleme merkezinde 60,5 mm, en dış noktada 172,6 mm radyal pay kalıyor. Bunlar gövde çarpışma açıklığı ölçüsü değildir.

| Eksen | 19 kart ve açış dahil tepe | Üretici sınırı | Kullanım |
|---|---:|---:|---:|
| J1 omuz | 464°/s | 550°/s | %84,4 |
| J2 dirsek | 595°/s | 700°/s | %85,1 |
| J3 düşey | 802 mm/s | 2.100 mm/s | %38,2 |
| J4 bilek | 1.220°/s | 2.500°/s | %48,8 |

1. **Süpürgeye geçiş yeniden zamanlanmalı.** 18,06 s'de başlayan bölümde J1 yaklaşık 1.085°/s istiyor. İlk 300 ms pencereyi aynı izde hız sınırına indirmek için yaklaşık 592 ms, %90 senaryosunda 658 ms gerekiyor. İlk deneme için 660 ms ve iki uçta yumuşak geçiş öneriyorum. Ardından kalan bölümde en yüksek oran %78,4. Ek 360 ms dağıtımdan sonra gelir. Pencere sınırında hız sürekliliği, temaslar ve yeni toplama süresi tekrar simüle edilmeli.
2. **Uç takımın ataletini ölçmek gerekiyor.** J4 için azami 0,10 kg·m². Örneğin 2 kg kütlenin merkezi 200 mm kaçık olsa yalnızca paralel eksen terimi 0,08 kg·m² tüketir. Süpürge açık, kapalı ve kartlarla doluyken ayrı ayrı toplam kütle, ağırlık merkezi ve atalet tensörü istenmeli. İzin verilen bilek dönüşü için teknik föyde özel koşul var. Gerekli kesintisiz tarama yaklaşık 507°. Flanş yönünü merkezleyerek ±254° ihtiyacını ve hortum güzergâhını teyit et. Ø50 mm dört M6 bağlantı, vakum hattı ve montaj adaptörü saha kontrolüne dahil.

## Diğer seçenekler

| Aday | Bulgular |
|---|---|
| [Epson GX10-C854S](https://epson.com/For-Work/Robots/SCARA/GX10C-SCARA-Robot/p/RGX10-C651SST8), [GX20-C854S](https://epson.com/For-Work/Robots/SCARA/GX20C-SCARA-Robot/p/RGX20-C851SST8) | 850 mm varyantlarında 370 ms. Mevcut montajda 22,6 mm dış pay. GX10 en az mekanik değişiklik isteyen yedek. [Kılavuzdaki](https://files.support.epson.com/far/docs/e_gx_robot_r11.pdf) 11 m/s birleşik hızdan 572 ve 729°/s ayrı eksen talepleri doğrulanamıyor. RC800 ile aynı testi iste. |
| [DENSO HM-40854 ve HM-40A04](https://www.denso-wave.com/en/robot/product/four/hm.html) | [2 kg ile 310 ms](https://www.densorobotics.com/products/4-axis/hm-series-old/). 850 mm model J1'de 834°/s, 1.000 mm model 580°/s istiyor. İkinci modelde merkez payı sadece 11 mm. Varyanta özel J1/J2 teyidi eksik. |
| [Inovance IR-S20, GS20 ve S35 100Z42S](https://portal-file.inovance.com/owfile/ProdDoc/CY/19120306-CY/A03/19120306-CY_A03_Inovance%20Robot%20Selection%20Guide_EN%2020251120_Web.pdf) | 705°/s J4 sınırı, pozitif dirsekte yaklaşık 1.141°/s talebin altında. |
| [Yamaha YK900XG](https://global.yamaha-motor.com/business/robot/lineup/ykxg/large/pdf/index/yk900xg.pdf) | 490 ms standart çevrim. Uzun stroklu sürüm erişiyor. Mevcut dirsekte 920°/s bilek sınırını aşıyor. |
| [OMRON i4-850H](https://robotics.omron.com/wp-content/uploads/i4H_Datasheet_Rev_C_I873-E-03.pdf) | İç sınır yaklaşık 306 mm. 295 mm besleme noktası erişim dışında. 310 ms harmanlanmış kısa süreli değer, sürekli çevrim 500 ms. |
| [ABB IRB 930-12/1.05](https://www.abb.com/global/en/areas/robotics/products/robots/scara-robots/irb-930), [FANUC SR-20iA](https://www.fanuc.eu/~/media/files/pdf/products/robots/flyer/mfl-04305-ro%20sr-20ia/mfl-04305-en.pdf?la=es), [IAI IXA-4NSN10040](https://www.iai-robot.co.jp/download/catalog/pdf/ACTUATOR/IXA%28CJ0256-4A-1%29.pdf) | İç sınır yüzünden merkez sırasıyla 28, 36 ve 82 mm dışarıda kalıyor. |
| [Stäubli TS2-80](https://www.staubli.com/content/dam/robotics/products/robots/ts2/TS2-80-4-axis-product-data-sheet-EN.pdf) | 300 ms katalog değeri. Sabit tabanda 27,4 mm eksik. Taban 50 mm ileri alınınca yetişiyor. %90 senaryosunda iki dirsek yönünde de en uzun aralık 780 ms'yi aşıyor. |

Ek taramada [Yaskawa SG650](https://www.yaskawa.eu.com/products/robots/packaging-palletising/productdetail/product/sg650_6642) ve [Kawasaki duAro](https://kawasakirobotics.com/uploads/sites/4/2022/02/Dual-Arm_Scara_Robot.pdf) sabit taban erişimiyle elendi. [KUKA KR 12 R850 Z340 CS CR](https://www.kuka.com/-/media/kuka-downloads/imported/8350ff3ca11642998dbdc81dcc2ed44c/0000411729_en.pdf) için 1 kg ile 2,17 çevrim/s veriliyor. [Estun 850 ve 1000](https://en.estun.com/static/upload/file/20241015/1728967328573452.pdf) için aynı koşullardaki verileri tamamlayamadım. Bu ikisine sayısal sıra vermedim. Kapsam kamuya açık ve doğrulanabilen modellerle sınırlı.

## Yöntem ve tekrar

[Tur oluşturma kodu](../physics/integrated.py) ile 100 Hz, 2.580 karelik bilek izini oluştur. Ardından aşağıdaki komutları depo kökünde çalıştır.

```sh
python -m physics.integrated
python -m physics.scara_screen
python -m unittest tests.test_integrated tests.test_scara_screen
```

- Taban X=0, Y=−145 mm. Alternatif Y=−95 mm. Aynı masa ve uç takım pozu korunur. İki bağımsız düzlemsel ters kinematik çözümünde dirsek işareti tur boyunca değişmez. J4, mutlak yönelimden J1 ve J2 çıkarılarak kesintisiz hesaplanır. Z montaj yüksekliği ve sabit takım açısı ayarlanabilir kabul edildi.
- Tam turda bilek yarıçapı 295–827,38 mm. Negatif radyal pay erişim engelidir. Boş hız hücreleri eksik veri veya erişim engelidir. Açısal hızlar derece/s, doğrusal hızlar mm/s. 10 ms farklar örnek arası pikleri kaçırabilir.
- İlk 16 kart için 16 gidiş ve 15 dönüş var. İlk aralıkta 250 ms ilk besleme, 140 ms alma, gidiş ve 10 ms bırakma var. Sonraki aralıklar dönüş + 140 + gidiş + 10 ms. Beslemenin dönüşle örtüşmesi korunur. Oyuncu beklemeleri bu hesaba girmez.
- CSV'de `endpoint` her eksenin yer değiştirmesini hız sınırına bölüp en büyüğünü alır. `trace` her hamleyi örneklenmiş tepe oranıyla ölçekler. İkisi de ivme ve bekleme dinamiklerini dışarıda bırakır. `cap90` hamle başına en az 230 ms ve en çok %90 katalog hızı kullanır. `entry_scale` toplama girişinin ilk 300 ms için hız çarpanıdır. Hiçbiri üretici kontrolcüsünün ölçümü değildir.

## Satın alma öncesi kabul deneyi

Stäubli Robotics Suite ve CS9 üzerinde gerçek yük, takım koordinatları, tabla, kapalı kart istasyonu, hortum, tüm kol katıları ve mahfazayla dene. Epson RC+ üzerinde aynı pozları kontrol grubu olarak kullan. Her üreticiye ayrıca kendi en hızlı interpolasyonunu deneme olanağı ver. Kart alma ve bırakma anlarındaki hız ve hassasiyet koşullarını eşitle.

Önerilen deney ısınma sonrasında en az 1.000 el. İlk beslemeyi, bırakmadan bırakmaya süreyi, 15→16 geçişini, açışı ve toplamayı ayrı kaydet. Kontrolcü zamanı ile vakum sensörü ve kamera zamanını eşleştir. P50, P95, P99 ve en yüksek süreyi, kaçırılan veya çift alınan kartları, yerleşim hatasını, eklem yüklerini ve sıcaklık uyarılarını raporla. 650 ms katı sınırsa herhangi bir aşımda yeniden ayarla. Kart yüzey hasarı, çekişme ve çarpışma kontrolünden sonra sipariş kararı ver.
