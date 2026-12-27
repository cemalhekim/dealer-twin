# Caner’in tasarımları ve bağımsız performans incelemesi

27 Aralık 2026 · [Sekiz modeli içeren çevrimdışı oynatıcı](../alternatives/hibrit/ana-goruntuleyici/ROBOT-KRUPIYE.html) · [Kaynak depo](https://github.com/caner1396/dealer-twin-astra-04) · [Bağımsız koşu çıktısı](hibrit-replay.json)

**6 saniyelik açılış için önce Hibrit başlığını deneyelim.** Sekiz destelik hazneyi kolda taşıyarak her kartta geri dönüşü kaldırıyor. Hareket sırasında serme doğruluğu ve yoğun masada toplama henüz yeterince güvenilir değil. Bu yüzden ana simülasyonu ASTRA 04-S yaptım. Komut geldiğinde kaset boş olabiliyorsa 04-L daha iyi seçenek.

## Ne birleşti?

Caner'in main dalı bizim 2fda132 sürümümüzle aynıydı. Üzerindeki astra-04 dalı 84c86b9 ile doğrudan birleşti. Ortak geçmişi olmayan dört tasarımın kaynakları, raporları, ham kayıtları, parça listeleri ve oynatıcıları kendi klasörlerinde duruyor. Hibritin kullandığı ORBIT ve TAMBUR paketlerini kendi sürümlerinde tuttum. ASTRA 02 kanatlı dalından yalnızca oynatıcıyı aldım. [Eski ASTRA 03 analizi](https://github.com/cemalhekim/dealer-twin/blob/2fda132/engineering/scara.md) geçmişte, [oynatıcısı](../out/exports/ASTRA-03.html) ve [kart ölçümleri](deal-sweep-03.csv) bu sürümde de mevcut.

Aşağıdaki rakamlar kaynak depodaki örnek koşulardır. İlk 16 kartın bitişi, bir kartın talep süresi ve iki bırakma arasındaki süre farklı ölçülerdir. Paralel beslemede birden çok kart aynı anda yolda olabilir. ASTRA 04 temizliği boşaltmayı içeriyor, diğer modellerde ölçüm kartlar yüzeyden ayrıldığında bitebiliyor. Bu rakamlar birebir aynı test protokolünden gelmiyor.

| Tasarım ve kaynak sürümü | En uzun kart | İlk 16 | 19 kart toplama | Deste değişimi | Zorlanmış tam el |
|---|---:|---:|---:|---:|---:|
| [ASTRA 02 kanat cd67ddf](../out/exports/ASTRA-02-kanat.html) | 1.170 ms | 14,64 s | 4,98 s | — | — |
| [ASTRA 03 2fda132](central-feed.md) | 630 ms | 9,78 s | 4,98 s | — | — |
| [ASTRA 04-S 84c86b9](astra-04.md) | 530 ms | 7,43 s | 4,74 s | — | — |
| [ASTRA 04-L 84c86b9](astra-04.md) | 560 ms | 7,39 s | 4,74 s | — | — |
| [ORBIT 01 3419246](../alternatives/orbit-01/rapor.md) | 524 ms | 4,93 s | 2,58 s | 2,32 s | 43/46 |
| [TAMBUR 8 fd2fc98](../alternatives/tambur-8/rapor.md) | 551 ms | 3,15 s | 2,40 s | 6,65 s¹ | 42/49 |
| [AKIŞ 01 6acca50](../alternatives/akis-01/dist/rapor.md) | 568 ms | 2,97 s | 2,60 s | 1,17 s | 49/50 |
| [Hibrit 305d257](../alternatives/hibrit/rapor.md) | 532 ms | 5,664 s | 2,322 s | 2,333 s | 28/31 |

¹ TAMBUR eski kartların toplanmasını ve ilk yeni kartı da sayıyor. Zorlama koşulları tasarıma göre değişiyor. Geçen koşu oranlarını saha güvenilirliği olarak yorumlamayın. [Puan tablosunda](../alternatives/hibrit/karsilastirma/puanlar.csv) Hibrit 74/100 ile ilk sırada. Bu öznel değerlendirme. [33–52 bin € maliyet](../alternatives/hibrit/karsilastirma/maliyet-tahmini.csv) mühendislik ve KDV hariç tek prototip tahmini. Tedarikçi teklifi yok.

## Bağımsız incelemede değişen sonuçlar

**Hibrit** — Epson GX10-B 850, ORBIT’in çift çıkışlı başlığı ve TAMBUR’un yarım halkasını birleştiriyor. Hareket hâlinde merdane hızı kartı bırakan başlığın hızını dengeliyor. MuJoCo'da taşıyıcı idealize edilmiş. SCARA torku aynı yol için ayrı hesaplanıyor. Tahmini 2,9 kg uç yüküyle modelin tork kullanım oranları %99,86 ve %99,97. Katalogdan türetilen sınırlara çok yakın. Motor doğrulaması için gerçek ataletle üretici testi gerekiyor.

- 19 kartta ölçtüğüm en uzun süre **546 ms**, açılış **5,696 s**, temizlik **2,318 s**. Kapalı kart görünme süresi sıfır, en büyük konum hatası 3,04 mm. Hazne değişimi 2,333 s, yeni kartın gelişiyle 2,924 s.
- 33 kartta kaynak kaydındaki 2,332 s sonucunu başlangıç 0 ile tekrarlayamadım. Aynı durum tekrarlandı. 6. kartın merkezi yaklaşık X=805, Y=−44 mm konumunda kaldı. Başlangıç 1, 2 ve 3 ile temizlik 2,335 / 2,335 / 2,340 s sürdü. Farkın nedeni henüz izole edilmedi. Oynatıcı kaynak kaydını koruyor.
- 300 elin hareket hesabında 4.142 karttan ikisi 650 ms sınırına takıldı. En yüksek süre 686 ms, P99 566 ms. Kaynak rapor yalnızca 1 ve 7 numaralı koltukların dolu olduğu geçişi işaret ediyor. [Zorlama verilerinde](../alternatives/hibrit/out/dayaniklilik.csv) sert kartla 1 m/s hızda 27 mm sapma, 10 m/s² ivmede 690 ms, dudak 0,15 mm yükseldiğinde kalan bir kart var.

**ASTRA** — Önceki TS2-100 önerisi sabit alış noktasına dayanıyordu. Yeni tarama robot tabanını, alış noktasını ve dirsek yönünü birlikte değiştiriyor. TS2-80 tabanı Y=−100 mm, kart alışı Y=280 mm. En uzak nokta 782,38 mm. TS2-100 ile robot taramasındaki fark sadece 3 ms. 04-S’nin 2,35 s açılış kazancında hareketlerin örtüşmesi ve yeni besleme de etkili. Tek başına robot değişimine atfedilemez.

- Eski kodu tekrar çalıştırdım. 100 m/s² ile 630 ms ve 9,78 s, 52 m/s² ile 710 ms ve 10,64 s çıktı. 52 ve 84 m/s² değerleri standart çevrimden tahmin ediliyor. Gerçek motor ivmesi bilinmiyor.
- 04-S hazır ilk kart 450 ms, ilk yükleme dahil 680 ms. En uzun ardışık aralık 530 ms. 04-L ilk kart dahil en fazla 560 ms. İki tasarımda da varsayılan ivme yarıya inince 650 ms çıkıyor ve katı sınır kaçıyor. Deste değişimi ölçülmedi. Temizlikte kol önceden konumlanıyor ve eski temas kaydı kullanılıyor.
- Montaj testi kapak üzerinde yatay örtüşme olmadığı için sonsuz açıklık raporluyordu. Üç boyutlu kutu mesafesini ekledim. Örneklenmiş karelerde 04-S uç takımının besleme kapağına en yakın mesafesi 6,36 mm. Bu kontrol esneme veya tolerans hesabı içermiyor.

**Diğer üç tasarım** — ORBIT özel bir döner kol kullanıyor. 0,15 mm dudak boşluğunda 14 kart kalmış. TAMBUR sekiz kartı toplu alıyor. 35 ms vakum gecikmesinde kapalı kart 1.076 ms görünmüş. AKIŞ robotu kaldırıp masa altı kanalları kullanıyor. En hızlı açılışı sağlıyor. Hız ve ivme %70 olunca 668 ms ölçülmüş. Kıvrık kart sıkışmaları açık risk.

## Kontroller ve karar

ASTRA'da 46 Python testi, 30 kaset koşulu, 04-S için 2.042 ve 04-L için 2.095 montaj pozu geçti. TAMBUR 10, AKIŞ 47 test geçti. ORBIT ilk koşuda 14/15 kaldı. Plakasız kontrol μ=0,12'de de kartı gizliyordu. Testi altı sürtünme değerine genişlettim. Plakayla altısında da görünürlük sıfır, plakasız beşinde görünürlük var. Güncel sonuç 15/15. Alternatiflerin uzun zorlama serilerini kayıtlarından inceledim, hepsini baştan çalıştırmadım.

[Hibrit tekrar betiği](../alternatives/hibrit/verify.py) orijinal kayıtların üzerine yazmadan örnek el, hazne değişimi, 33 kart ve 300 el hareket testini çalıştırır. Python 3.13, MuJoCo 4.1.0, NumPy 2.5.5 ve Shapely kullanıldı. AKIŞ'ın kendi bağımlılık dosyasında farklı sürümler var. Depo kökünden `python alternatives/hibrit/verify.py` ve ardından `python alternatives/hibrit/ana-goruntuleyici/build.py` çalıştırılabilir.

İlk fiziksel deneyi 0,8 m/s düz kızakta 1.000 kartla yapmayı öneriyorum. Hedef çift kart sıfır ve 6 mm altında sapma. Ardından 1↔7 geçişini ve 33 kartta sağ boşaltma ağzını doğrulayalım. Bunlar geçene kadar Hibriti başvuruya hazır kabul etmiyorum.
