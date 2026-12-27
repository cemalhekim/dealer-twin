# ASTRA / Dealer Twin — Proje devir belgesi

**[13 tasarım tek dosyada](alternatives/hibrit/ana-goruntuleyici/ROBOT-KRUPIYE.html)** · [Model A · Birleşik 01](alternatives/birlesik/README.md) · [Model B · Uçta hazne](alternatives/model-b/README.md)

**Hibrit 04 · Üç toplama alternatifi** · [Karar ve testler](engineering/h04/README.md) · [3D karşılaştırma](out/exports/Hibrit-04.html) · [31 saniyelik video](out/exports/Hibrit-04.mp4)

**Hibrit 03 · Tek yönlü kart istifi** · [Araştırma ve testler](engineering/h03/README.md) · [3D oynatıcı](out/exports/Hibrit-03.html) · [Video](out/exports/Hibrit-03.mp4)

**Hibrit 02 · Kesimsiz prototip adayı** · [Analiz ve açık riskler](engineering/review/README.md) · [İnteraktif 3D](out/exports/Hibrit-02.html) · [24 saniyelik video](out/exports/Hibrit-02.mp4)

[Caner’in tasarımları ve bağımsız performans incelemesi](engineering/caner-review.md)

[Güncel tasarım raporu](engineering/astra-04.md) · [Kart bazlı deneyler](engineering/deal-sweep.csv) · [SCARA seçimi](engineering/scara.md)

**ASTRA 04** · Stäubli TS2-80 ile iki düzen. Önerilen 04-S (mekik ve kapalı döner kaset) en yavaş kartı 530 ms'de, 16 kartı 7,43 s'de verir. 04-L (masa altı kaset ve asansör) 560 ms ve 7,39 s. Temizlik 4,74 s. Süreler simülasyondan gelir, donanımda doğrulanmadı. Önceki [ASTRA 03](engineering/central-feed.md), [ASTRA 02](engineering/slider.md) ile F3 ve CAD belgeleri tarihsel referanstır. Aşağıdaki Epson ve F3 bölümleri bu eski sürümleri anlatır.

## İlk açılacak dosyalar

GitHub'dan klonla veya arşivi indir. HTML dosyalarını bilgisayarda WebGL2 destekli tarayıcıyla aç. GitHub önizlemesi oynatıcıyı çalıştırmaz.

| İhtiyaç | Depo kökünden yol |
|---|---|
| Güncel masa animasyonu, 04-S | [ASTRA-Blackjack.html](out/exports/ASTRA-Blackjack.html) |
| İkinci düzen, 04-L | [ASTRA-Blackjack-lift.html](out/exports/ASTRA-Blackjack-lift.html) |
| ASTRA 04 parça listesi | [bom-astra04.psv](engineering/bom-astra04.psv) |
| Yakın plan, ölçümler ve deneyler | [ASTRA.html](out/exports/ASTRA-EOAT/ASTRA.html) |
| Mekanik teslim paketi | [ASTRA-EOAT.zip](out/exports/ASTRA-EOAT.zip) |
| Montaj ve özel çene | [ASTRA.step](out/exports/ASTRA-EOAT/ASTRA.step) · [F3.step](out/exports/ASTRA-EOAT/F3.step) |
| F3 malzeme listesi (eski) | [BOM.csv](out/exports/ASTRA-EOAT/BOM.csv) · [düzenlenebilir kaynak](engineering/bom.psv) |
| F3 deneyleri | [Deneyler.csv](out/exports/ASTRA-EOAT/Deneyler.csv) · [Eksenler.csv](out/exports/ASTRA-EOAT/Eksenler.csv) · [Sonuclar.json](out/exports/ASTRA-EOAT/Sonuclar.json) |
| F3 pozları ve 13 kontrol | [replay.json](out/cad/replay.json) · [parça geometrisi](out/cad/parts.json) |
| Sürgülü ana masa | [mühendislik](gripper3d/dist/gripper.html) · [oyuncu](gripper3d/dist/player.html) |
| İlk istatistiksel model | [twin.html](out/twin.html) · [parametreler](params/baseline.json) |

## Başvuru ve zaman tanımı

[ARRISE LIVE Automated Dealer Challenge](https://challenge.arriselive.com/) yedi pozisyonda tam Blackjack akışını istiyor. Yayımlanan eşikler dağıtım <650 ms, deste değişimi <30 s ve temizlik <5 s. 650 ms = 0,65 s. Kamuya açık sayfadaki “Deal time” ifadesinin başlangıç, bitiş ve istatistik tanımını [başvuru](https://forms.cloud.microsoft/e/dsYJKZbTW5) ardından verilen ürün brifiyle teyit et. Bu depoda başvuru veya onay kaydı yok.

İç değerlendirmede ilk kart için başlangıçtan bırakmaya, sonraki 15 kart için ardışık bırakmalar arasına, ek kartlar için talepten bırakmaya bakılıyor. 16 × 650 ms = 10,4 s. Ekibin iddialı 6 s hedefi ortalama 375 ms gerektiriyor. Ortalamanın düşük olması en yavaş kartın sınırı geçtiğini dışlamaz. Fırlatmalı çözümde çıkış sensörü, köşenin görünmesi ve kartın durması için ayrı zaman damgaları kaydet.

## Tasarımın gelişimi

1. **16856e4** — Python Monte Carlo modeli. Sekiz deste, 416 kartlık sayım, 1–3 vantuz, S17, hit/double/split, peek, temizlik ve deste değişimi. 20.000 el, seed 7 ve üç vantuzla ilk dağıtım P99 yaklaşık 717 ms/kart, en uzun aralık P99 1.600 ms, temizlik 4,1 s, değişim 4,3 s. Bunlar varsayımsal süre dağılımları. Ayrıntılar [README](README.md) içinde.
2. **db646e8–46979a1** — MuJoCo temas modeli, tek vantuz, yaylı parmak, merdaneli toplama, iki kasetli eski düzen ve bağlantı kontrolleri. Eski 16 kartlık çevrimde bildirilen 635 ms ve 1,04 s kaset değişimi yalnızca tarihsel sonuç. [Önceki handoff](https://github.com/cemalhekim/dealer-twin/blob/e95a5b3/handoff.md) veya `git show e95a5b3:handoff.md` ile incelenebilir.
3. **28a3c69–10c0551** — Yedi koltuk, kompakt silindirik vantuz, küçültülmüş taşıyıcı, sağda sabit şeffaf hazne, solda şeffaf toplama kutusu. Kayan çift kaset kaldırıldı. Süpürge kılavuzları yuvarlatıldı, taban inceltildi. Tek servo alt kapağı ve besleyiciyi 87° açıyor. Oyuncu görünümü, bakiye, bahisler, koltuk adları, sonuçlar, kavisli keçe yazıları ve üzerinde hız değeri bulunmayan “Ağır çekim” düğmesi eklendi.
4. **3a2d509 ve 9281c3f** — Akım sınırlı eksen modeli, ticari parça listesi, CAD montajı ve pasif F3. **f16bfa9** hazır çıktıları, OEM girdilerini ve kapalı dağıtım deneylerini arşivler.

## Gösterilen el ve mekanik

[Tur planı](physics/round_plan.py) yedi oyuncuya ve krupiyeye iki turda 16 kart verir. S2 kart çeker, S3 ikiye katlar, S4 doğal Blackjack yapar. Krupiyenin altısı açık, onlusu kapalıdır. Onlu açılır, 16 üzerine üç çekilir ve 19'da durulur. Toplam 19 kart. Bu elde peek, split ve farklı doluluklar denenmiyor. Karar süreleri kısaltıldı. Oyuncu kamerası 1×, ağır çekim 0,25×. Oyuncu görünümünde kapalı kartın yüzü çevrilene kadar gizleniyor. Kart sırası HTML içinde bulunduğundan bu oynatıcı canlı oyun güvenliği sağlamaz.

- Epson GX10-C854S referansı, 450 + 400 mm kol, 420 mm strok. [Üretici kılavuzu](https://files.support.epson.com/far/docs/e_gx_robot_r11.pdf#page=339). Referans kaydında en uzak erişim 827,38 mm, J4 tepe 358,73°. Kol ters kinematikle çiziliyor. Eklem torku, kablo sarımı, geri dönüş, çarpışma ve sıcaklık doğrulanmadı.
- Sağ haznede sırtı yukarı 416 kart var. İlk 19 ayrı rijit gövde, kalan 397 tek kütle. Ø25 mm vantuz bastırır, kartı 72 mm yana çeker ve kaldırır. Platform turda 5,71 mm yükselir. Bu hareket bir sonraki kartı sunar. Boş haznenin değişimi ölçülmedi.
- F3'te lineer eksen çeneyi kart kenarına iter. Girişte 2,2 mm açıklık, 3,5 mm kavis ve teğet birleşimden sonra 12,5 mm düz yüzey var. Kart iki yaylı pabucu ayırır. Bağımsız çene açma aktüatörü kaldırıldı. Vantuz geri çekilir, mil 180° döner ve diğer yüzden yeniden tutar. Temas eğrisi 16 parçayla yaklaştırıldı.
- Süpürgede PTFE dudak, 17,7° rampa, 150 → 94 mm huni, üç merdane ve yaylı baskı var. Eski denemelerde 7 mm baskı stroku, yüksek sönüm ve boşluksuz baskı sıkışma yaptı. 15 mm strok, 0,6 mm boşluk ve dönüş öncesi 0,30 m düz ilerleme tercih edildi. Erken boşaltma kart kaçırdı. Kapak hareketi yaklaşmayla örtüştürüldü. Grup sırası için kart esnemesi ve gerçek sürtünme ölçülmeli.

## Ticari parçalar ve özel imalat

| İşlev | Seçilen aday |
|---|---|
| Flip ve yataklama | maxon ECX FLAT 22 L, NSK 685ZZ, MISUMI kayış/kasnak |
| İleri eksen ve vantuz Z | Moticont LVCM-038-038-01, HIWIN MGN7, H2W NCC20-15-027-1RC |
| Geri besleme | Renishaw ATOM DX, RCDM ve RTLF |
| Vakum | Schmalz SUF 25 SI-55, SCPMc 07, VSL hortum, SMC ZSE20A, KQ2, IRV10 ve ZFC |
| Temas ve taşıyıcı | BISCO HT-6135, Lee Spring, özel F1–F4 parçaları, bağlantılar |
| Toplama | CubeMars AK60-6 KV80 V3.0, maxon ECX FLAT 22 S, SMC CJPB6-15 ve VQ110 |
| Sürücü ve kontrol | Copley Accelnet Plus BEL-090-06, Beckhoff CX5240 / TwinCAT 3, Mean Well RSP ailesi |

[Montaj kodu](engineering/assembly.py) Moticont, CubeMars ve Renishaw üretici STEP girdilerini kullanır. Kaynak adresleri [mühendislik notlarında](engineering/README.md). Maxon, Schmalz ve H2W dış geometrileri çizimlerden yaklaşık modellendi. F3 özel imalat. STEP tek pozda 0,30 mm kart içerir. [Kesişim listesi](out/cad/overlap.json) boş, ancak numune kart, yüzey STEP ve hortum şeması hariç. Tüm strok boyunca çakışma, bağlantılar, hortum bükülmesi, toleranslar, stok, sipariş kodları ve sürücü uyumu fiziksel olarak doğrulanmalı. Üçüncü taraf CAD dosyalarını dışarıya yayımlamadan önce kullanım haklarını kontrol et.

## Sonuçlar ve sınırlar

| Deney | Ortalama / en yavaş | Bulgular |
|---|---|---|
| Kamlı referans | 621 / 649 ms | 13/13 iç kontrol. Açık çevrim hareket komutları çok yüksek hız ve ivme istiyor. |
| Pasif F3 p35 | 888 / 930 ms | 11/13 iç kontrol. 19/19 yerleşim, en fazla 0,94 mm hata, kapalı kartı açma hatası 0,44 mm. |
| F3 toplama | 3,24 s toplama / 4,98 s kutu dahil | 19/19 kutuda, alttan besleme 8/9 grup. Yalnızca 20 ms süre payı. |
| F3 deste değişimi | Ölçülmedi | Otomatik değişim bu modelde yok. |

MuJoCo 4.1.0, adım 0,25 ms. p35 turu 2.961 kare. Eksik iki iç kontrol dağıtım hızı ve grup sırası. Bunlar yarışma puanı değildir. Nominal −35 kPa, 4 ms vakum ve 120 ms çekişte 19/19 devir teslim. −40 kPa ile 4 ms'de 19/19, 6 ms'de 17/19. Sıcak ve ağır durumda 18/19. Hareket sırasında flip denemesi pFast 0/19. Akım sınırı, gecikme ve vakum kopması yaklaşık modellendi. Rijit kart, varsayılan sürtünme ve eşik tabanlı vakum modeli kart aşınmasını, kaçakları ve esnemeyi doğrulamaz. Gerçek motor veya PLC ile çevrim testi yapılmadı.

### Bütün kartları kapalı bırakma deneyi

F3 çevriminde 24 ms stabilizasyon + 232 ms çevirme kaldırıldı. Normal çevrim 930 → 674 ms. Krupiyenin ikinci kartı zaten kapalı geldiği için 18 × 256 ms = 4,608 s kazanç. Taşıma 260 → 230 ms olunca 19 kartta toplam fark 5,178 s. Süreler karar beklemelerini ve ayrı krupiye açma adımını dışarıda bırakan dağıtım metriklerinin toplamıdır.

| Koşul | Ortalama / en yavaş | Toplam | Yerleşim |
|---|---|---|---|
| Normal p35 | 888 / 930 ms | 16,877 s | 19/19 |
| down ve down40 | 646 / 674 ms | 12,269 s | Her biri 18/19 |
| fast, −35 kPa | 616 / 644 ms | 11,699 s | 18/19 |
| fast40, −40 kPa | 616 / 644 ms | 11,699 s | 19/19, en fazla 0,219 mm |

[Deney betiği](out/flip/compare_down.py) mevcut senaryo metnini bellekte değiştirir. Kaynak değişirse değiştirme noktalarını kontrol et. [−35 kPa kaydı](out/flip/compare_down.txt) ve [−40 kPa kaydı](out/flip/compare_down40.txt) her kartın hatasını ve yüz normalini verir. fast40 tek başarılı koşu, pay 6 ms. Oyuncu kartları kapalı kaldığı için gerçek turda ayrıca yön düzeltme gerekir.

## Hazır dağıtıcı araştırması

16 kart için süreler farklı oyunlardaki hızların doğrusal tahminidir. Sekiz hedefe iki tur, başlangıç gecikmesi, keçe üzerindeki kayma ve son konum bu tahminlerde doğrulanmadı.

| Aday | Kanıt ve değerlendirme |
|---|---|
| [VQP B0CTK4WJV4](https://www.amazon.de/-/en/VQP-Automatic-Programmable-Rechargeable-Distributor/dp/B0CTK4WJV4) | [İlan kaydı](https://pricehistory.app/p/vqp-automatic-card-shuffler-dealer-2-1-xnoKGgQ2) iki rulolu karıştırma ve 1–8 kişilik programlanabilir dağıtım bildiriyor. Dağıtım süresi belirsiz. |
| [LONSTAR PK1](https://lonstarhub.com/products/lonstar-pk1-automatic-card-shuffler-and-dealer-1-4-decks-ultra-slim-1-77) | Dört deste, 229 × 229 × 45 mm, Blackjack modu, araştırmada 119,99 USD. [Satıcı iddiası](https://snapklik.com/en-gb/product/lonstar-pk1-card-shuffler-and-dealer-select-random-mode-for-true-shuffle-ultra-slim-1-77-8-buttons-triple-anti-cheat-4-decks-5200mah-12-players-5-preset-custom-for-uno-blackjack-bridge-etc/0LVC4PL7JDJE5) 108 kart / 45 s, yaklaşık 417 ms ve 6,67 s. Elektronik dağıtım rastgeleliği fiziksel karıştırmayı kanıtlamaz. İlk masa deneyi için aday. |
| [Çin bağımsız karşılaştırması](https://ishare.ifeng.com/c/s/v0020sAWyr7lBOqQxzinD4J96gca-_qzw5ceBv-_-_-_lzxapNA__) | 快爪 ve 趣队长 108 kartı 47 s'de, 财哥 43 s'de dağıtmış. Sonuncuda 540 kartta iki çift çıkış. Tam model eşleşmesi belirsiz. |
| [Innofun OEM](https://dealer.innofun.digital/) | 108 kart, ayarlanabilir atış ve döner kafa. Prototipte 54 kart / 85 s, yavaş. |
| [Longford C350](https://www.longfordint.com/Resources/LongfordFeederPortfolioEnglish1.pdf#page=12) | Dakikada en fazla 300 kart, 200 ms besleme. Kart ayırma modülü olarak değerlendir. Oyuncuya yönlendirme eklenmeli. |
| [Duplimate Mk 4.6](https://www.duplimate.com/mk4-6) | Briç kartlarını bölmelere yaklaşık 5 s'de dizer. Hızlı ayırma referansı. |

Hiçbir aday satın alınmadı veya masada denenmedi. 16 kartı doğru yüzle, doğru sırada ve doğru konumda altı saniyede dağıtan hazır bir cihaz doğrulanamadı.

## Önceki bütünleşik karıştırıcı önerisi (arşiv)

Tek gövde içinde aşamalı akış. Toplama havuzu → hizalama → tekilleştirme ve çift kart kontrolü → yön ve bütünlük kontrolü → karıştırma → hazır deste → seçilebilir çevirme → servo yönlendirmeli dağıtım → kamera doğrulaması → SCARA ile havuza dönüş. Kullanıcı havuza kart bırakabilmeli. Mevcut sol şeffaf kutu ilk giriş adayı. Masa üstünde görüşü korumak için büyük modülleri masa altına yerleştirmek önerildi.

1. Ürün brifinde izin verilen deste döngüsünü, kart okuyucuyu ve dağıtım zamanını netleştir. Sürekli karıştırma (CSM) ile iki ayrı deste grubunu dönüşümlü kullanan toplu karıştırmayı ayrı değerlendir. Onaylı akış belirlenmeden kullanılan kartları aktif gruba katma.
2. VQP ve PK1 üzerinde komut arayüzü, konum seçimi, tek kart isteği, sıralı besleme ve çıkış tutarlılığını ölç. Ayrı bir testte C350 tipi besleyiciyi değerlendir. Dört destelik kapasitenin sekiz destelik senaryoya etkisini çöz.
3. Dönüşümlü açık/kapalı giriş, eğri kart, çift çekme ve sıkışma ile havuzu test et. Her geçişte kart sayımını uzlaştır. Belirsizlikte dağıtımı durdur ve operatör kurtarma adımını kaydet.
4. Yüzü kapalı kart için düz geçiş, açık kart için sabit çevirici tasarla. Sıradaki kartı hazırlarken kart kimliğini izleyiciden gizle. Birden yediye doluluk, iki tur, hit/double, peek, reveal ve başarısız denemeleri sınayıp p50, p99, maksimum ve hata oranını kaydet.
5. Ön bütçe 200 ms ayırma + 20 ms okuma + 100 ms yönlendirme + 50 ms çıkış = 370 ms. 16 kartta 5,92 s yalnızca teorik. Flip, kayma ve yerleşim eklenmeli. Daha genel hedef 400–500 ms/kart, temizlik <4 s, hazır deste değişimi <5 s. Yeni model henüz bu değerleri göstermedi.
6. Yeni modülleri ayrı bir senaryoda kur. Eklem bağlantılarını, çarpışmayı, oyuncu kamerasını, süpürge açıklığını ve kart görünürlüğünü baştan sona bağımsız incelet. Bulguları düzeltip aynı koşullarda tekrar çalıştır. Stüdyo yazılımı, uzaktan teşhis, güvenli duruş, fiziksel dayanım ve bakım doğrulaması açık.

## Yeniden çalıştırma

GitHub özel deposu [cemalhekim/dealer-twin](https://github.com/cemalhekim/dealer-twin), dal main. İlk çalışma kopyasında origin ev sunucusunu, github GitHub'ı gösterir. GitHub'dan yeni klonda origin GitHub olur. Depoda kaynaklar, nihai çıktılar, kullanılan STEP girdileri ve deney kayıtları var. Sanal ortam, node_modules, önbellekler, ham NPY izleri ve geçici araştırma dosyaları yerelde kalır.

```sh
python3.13 -m venv .venv
. .venv/bin/activate
python -m pip install mujoco==4.1.0 numpy==2.5.5 shapely
python -m unittest discover -s tests -v
(cd gripper3d && npm ci && npm test)
PYTHONPATH=. python out/flip/compare_down.py normal down fast
PYTHONPATH=. python out/flip/compare_down.py down40 fast40
```

Devir kontrolünde 17/17 Python testi ve referans görüntüleyicinin npm montaj testi geçti. Referans testlerinin geçmesi pasif F3'ün iki eksiğini kapatmaz. [Mühendislik tarifi](engineering/README.md) on deneyin, CAD'in ve HTML'in yeniden üretimini anlatır. CadQuery için ayrı Python 3.12 ortamında cadquery==2.8.0 kullan. CAD girdileri arşivde bulunduğundan indirme adımları yalnızca eksik dosya için gerekli. Kamlı referans için `python -m physics.run_scenario`, pasif tur için `python -m physics.passive_replay` çalıştır. Ardından `(cd gripper3d && npm run build && node build.mjs --passive)` ile iki oynatıcıyı yenile. Üretim komutları izlenen teslim dosyalarını günceller. Kısmi turu tam turun üzerine yazma.
