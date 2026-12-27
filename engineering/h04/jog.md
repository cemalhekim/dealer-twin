# Kenar hizalama ve alçak tavanlı tepsi

**Karar** — Yüz çevrilmesini önlemek için kartları düşmeden yakalamak mantıklı. Geniş girişli bir huninin veya titreşimli köşenin her geliş açısını düzelteceğini varsaymak riskli. Basit, kısa stroklu yan iticileri ancak kart açısı önceden sınırlandıktan sonra son hizalama için öneriyorum.

## Girişte ne var?

[Betik](jog.py) [Hibrit 03](../../out/exports/Hibrit-03.html) içindeki kartların yedi parçalı geometrisini açar. Süpürme başladıktan sonra her kartın ilk köşesinin Y=0 sınırını geçtiği ilk kayıt karesini seçer. Sonuçlar **farklı zamanlarda** alınan giriş örnekleridir.

| Ölçüm | 19 kart | 33 kart |
|---|---:|---:|
| Yüzü açık, kenarda → tepside | 19 → 19 | 33 → 32 |
| Kenarda X zarfı, mm | 365,7–703,9 | 369,4–700,5 |
| İlk ve son geliş arası | 205 ms | 245 ms |
| En yüksek kart orta yüzeyi | 4,4 mm | 5,6 mm |
| Tek eksenin ideal açı aralığında | 18 | 30 |

**Tepsi önerisi.** X=350–720 mm arasında 370 mm ağız, yukarıdan kartı sınırlayan yuvarlatılmış bir kapak ve arkada sığ hareketli taban. 33 × 0,30 mm = 9,9 mm, 48 kartta 14,4 mm. Deneme için 18–22 mm kapalı kanal düşünülürse düz rijit bir kart, 63 mm kısa kenarının dik konumundan geçemez. Bu çıkarım ancak kartın tamamı içerideyken geçerli. Girişte kısmen serbest olan veya kıvrılan bir kart hâlâ dönebilir. Süpürge ve robot ucuna çarpmamak için konumu kesitte sınamak gerekir. Geniş ağızdan aynı alana taşınan kartların üst üste kayacağı da garanti edilemiyor. Tek tek beslenmeyen kartlar kenar kenara sıkışabilir.

## Sıkıştırma deneyi

63 × 88 mm kartın dar ekseni ile çene normali arasındaki dar açı θ ise gerekli açıklık **63 cos θ + 88 sin θ** mm. En büyük değer 108,23 mm çevresinde, açı yaklaşık 54,40°. Daha büyük açılarda karşılıklı baskı kartı ters yönde döndürüp 88 mm genişliğe getirebilir. Bu yüzden tek bir doğrusal daraltmada enine kalan bir kart bütün akışı kilitleyebilir.

İdeal bir alternatifte kamla önce 45° sonra 135° doğrultusunda 88,5 mm açıklığa kadar sıkıştırma, her darbede tam açılma ve son olarak 90° doğrultusunda 64 mm açıklığa kadar sıkıştırma deneniyor. İlk iki darbe kartları iki dik doğrultuya yaklaştırır. Son darbe her grubun eksenine yaklaşık 45° açı yapar. Son kontrol 67 × 91 mm kasete merkezlenmiş kartın sığıp sığmadığıdır.

[Hesap](jog.py) karşılıklı köşe temasında açısal momentin sürtünmeyi yenemediği durumda o kartın çeneyi durdurduğunu varsayar. Bu sınır için açıklığın radyan başına türevinin mutlak değerinin açıklığa oranı μ ile karşılaştırılır. Bütün kartlar aynı açıklığı paylaşır. Katmanların baştan eş merkezli olup birbirinden bağımsız dönebildiği varsayımı iyimserdir. Başka bir karta çarpma, düşüş, esneme, kartlar arası sürtünme ve süre modellenmiyor. μ ölçülmüş malzeme verisi değil, temas hassasiyetini tarayan bir varsayım.

**Tekrar deneyi.** İlk iki darbe bir kez daha uygulandı. Her kaydın geliş açılarına bağımsız ±2° düzgün dağılımlı sapmalar eklendi. Hücreler 1.000 denemeden bütün kartların sığdığı el sayısını veriyor. Sol değer ilk yöntem, sağ değer ek darbelerle tekrar.

| μ | 19 kart | 33 kart |
|---:|---:|---:|
| 0 | 1000 → 1000 | 1000 → 1000 |
| 0,01 | 831 → 1000 | 448 → 916 |
| 0,03 | 551 → 1000 | 52 → 585 |
| 0,05 | 274 → 1000 | 0 → 155 |
| 0,10 | 0 → 187 | 0 → 0 |

μ=0,03 ve sapmasız 33 kart kaydında ek iki darbe sorunu çözüyor. Aynı işlem küçük açı değişikliklerinde sık sık başarısız. Bunlar saha başarı oranı sayılamaz. Çenelerin sıkışmada geri çekilmesi, kontrolsüz kuvvet uygulamaması ve hatada durması gerekir.

## Araştırma ve prototip

- [Martin Yale 400](https://martinyale.com/paper-handling-products/400-paper-jogger/) ve [Lassco Wizer kataloğu](https://www.lasscowizer.com/cmsb/uploads/lassco-wizer-catalog-2012.pdf) kâğıt yığınlarını hizalayan ticari örnekler. Rastgele açılarda giren oyun kartlarında sonuç bildirmiyorlar.
- [US4047713A](https://patents.google.com/patent/US4047713A/en) aynı kamla yan ve uç iticileri, esnek durdurucuyla birlikte çalıştırmayı gösteriyor. Küçük son düzeltmeler için uygun bir hareket örneği.
- [US20110272881A1](https://patents.google.com/patent/US20110272881A1/en) kontrollü kart aktarımı ve titreşimli toplayıcı fikrine örnek. Titreşimin çevrilmiş bir kartın yüzünü seçerek düzeltebileceğini göstermiyor.

Önce kapaklı tepsiyle kenardan içeri geçişi ve yüz korunmasını yüksek hızlı videoyla sınayın. İkinci testte açısı sınırlandırılmış kartlara tek kamlı köşe hizalaması uygulayın. Geçiş ve üstten görüntü sayımları uyuşmadan kaseti kapatmayın. Örtülü ters kartın doğrulanması gerekiyorsa girişte iki yüz kontrolü veya tekilleştirme gerekir.

Depo kökünden NumPy ve Shapely bulunan ortamda `python engineering/h04/jog.py` çalıştırılır. Kaynak kayıtlar HTML içinde. Rastgele tohum 42.
