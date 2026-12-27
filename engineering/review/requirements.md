# ARRISE LIVE Automated Dealer Challenge · Şartlar ve ASTRA doğrulaması

27 Aralık 2026 · Açık kaynak incelemesi · Proje kaydı `edae0e4`

**Önceki iki ASTRA 04 seçeneği arasındaki karar** — Teklifte 04-L’yi ilk yüklemeyi de içeren zaman hesabıyla, 04-S’yi hazır kaset koşuluyla gösterin. 04-S ilk yükleme dahil 680 ms, 04-L 560 ms. Her iki sürümde de hazne değişimi ölçülmedi. Tam stüdyo uyumunu gösterecek veri henüz yok.

**Kanıt düzeyleri** — **A** organizatörün açıkça yayımladığı bilgi. **B** proje dosyasından doğrulanabilen simülasyon veya hesap. **C** organizatör teyidi ya da fiziksel deney bekleyen husus. Aynı organizatörün farklı belgeleri birbirini destekleyebilir. Bunlar bağımsız laboratuvar doğrulaması sağlamaz.

Hibrit 02 için [güncel karşılaştırma](README.md) geçerlidir.

## 1. Resmî çerçeve

| Konu | Kanıt ve sonucu |
|---|---|
| Performans | **A** [Çağrının hedefler bölümü](https://challenge.arriselive.com/) üç kesin eşik veriyor. Dağıtım **<650 ms**, kart haznesi değişimi **<30 s**, masa temizliği **<5 s**. Eşitlik hedefi karşılamıyor. [Şartlar §3.1, §3.7, §15.1](https://challenge.arriselive.com/terms-and-conditions/) ürün brifine atıf yapıyor ve ölçütlerin değişebileceğini söylüyor. Şartlar bu üç sayıyı ayrıca tanımlamıyor. |
| Oyun kapsamı | **A** [Gereksinimler ve sık sorulanlar](https://challenge.arriselive.com/) ile [Şartlar §3.1–3.2](https://challenge.arriselive.com/terms-and-conditions/) yedi oyuncu konumuna kadar tam fiziksel akışı istiyor. Dolu konumların her kombinasyonuna dağıtım, ek kart, ikiye katlama, krupiye açılışı ve Blackjack kontrolü, toplama ve stüdyo yazılımıyla doğru sıra önemli. Sohbet ve doğrudan oyuncu iletişimi kapsam dışında. |
| Mekanizma ve masa | **A** [Çağrı ve SSS](https://challenge.arriselive.com/) mekanizma seçimini açık bırakıyor. Stüdyo yerleşimi, kullanılabilir hacim, kamera, ışık ve ses koşullarına uyum gerekiyor. Mevcut karıştırıcılar, kart okuyucular, algılayıcılar, görüntü sistemleri ve yazılımla birlikte çalışmalı. [ARRISE stüdyo kurulum rolü](https://arrise.com/job/job-project-manager-7840/) bu arayüzleri operasyonel bağlamda doğruluyor. İlan yarışma şartnamesi yerine geçmez. |
| Güvenilirlik | **A** [Teknik gereksinimler](https://challenge.arriselive.com/) kartların hasarsız ayrılması, alınması, yerleşmesi, çevrilmesi ve toplanmasını istiyor. Çift besleme, boş alma, hatalı okuma ve yanlış yerleşimi önleme ve saptama, kart sırasını sistem durumuyla karşılaştırma, belirsizlikte güvenli duruş ve müdahaleye karşı koruma gerekiyor. |
| Tam çevrim | **A** [Teknik gereksinimler](https://challenge.arriselive.com/) stüdyonun tam tur temposuna uyulmasını istiyor. Beklemeler, sıfırlama, hatadan toparlanma ve temizlik dahil. Düşük sıkışma ve hata oranı, mevzuat, oyun bütünlüğü ve güvenlik de değerlendirmede. |
| Ürünleşme | **A** [Teslim koşulları](https://challenge.arriselive.com/) ve [Şartlar §3.2, §6.1](https://challenge.arriselive.com/terms-and-conditions/) katalog parçalarına öncelik, gerekçeli özel donanım, modüler seri üretim, maliyet, entegrasyon ve sürdürülebilir desteğe ağırlık veriyor. Kalan insan müdahaleleri açıklanmalı. Uzaktan tanı, yedek parça, bakım ve stüdyo personeli eğitimi planlanmalı. |

**C · Kamuya açık olmayan ayrıntılar.** [Çağrı](https://challenge.arriselive.com/) tam ürün brifinin başvurudan sonra e-postayla iletildiğini söylüyor. İncelenen resmî sayfalarda milimetre cinsinden masa ölçüsü, kesim izni, tabla altı boşluk, izin verilen hedef sapması, kamera görüş hacmi, desibel sınırı, kart toleransları ve hata oranı için sayısal sınır bulunmadı. 04-S ve 04-L [masa kesimi gerektiriyor](../astra-04.md). İki düzende de önce masa ve sabitleme arayüzü yazılı olarak teyit edilmeli. Oyun ekran görüntüsünden ölçü veya kesme izni çıkarılamaz.

**C · Ölçüm tanımı.** Kamuya açık hedefler süreyi hangi olayın başlattığını, kartın bırakılması mı yoksa yüzeyde durup doğrulanması mı beklendiğini, ortalama, yüzdelik veya en kötü durum ölçüsünü açıklamıyor. 650 ms × 16 = 10,40 s, ancak aynı ölçümün her karta ardışık uygulanması varsayımıyla bir iç bütçedir. 6 s, projenin daha iddialı hedefidir. [Devir notu](../../handoff.md) aynı ayrımı yapıyor. Bunları iki ayrı resmî kural gibi sunmayın.

## 2. Süreleri kayıtlardan yeniden hesaplama

**B** [04-S](../../out/exports/ASTRA-Blackjack.html) ve [04-L](../../out/exports/ASTRA-Blackjack-lift.html) dosyalarında gömülü 100 Hz kayıtlar doğrudan okundu. İlk komut, bırakma, talep ve temizleme işaretleri [zaman çizelgesi kodu](../../physics/integrated.py), [kart sonuçları](../deal-sweep.csv) ve [tasarım raporu](../astra-04.md) ile karşılaştırıldı. Her kayıtta 19 dağıtım bırakması ve açılan eldeki üst kartın geri bırakılmasıyla toplam 20 vakum kapanışı var. Bu son ek olayı dağıtılan yeni kart saymak hatalı olur.

| Zaman aralığı | 04-S mekik | 04-L asansör |
|---|---:|---:|
| İlk komut → ilk bırakma | 450 ms | 560 ms |
| İlk yükleme dahil ilk kart | **680 ms** | 560 ms |
| 2–16. kartlar, en uzun iki bırakma arası | 530 ms | 530 ms |
| Ek kart 17 / 18 / 19, talep → bırakma | 410 / 390 / 340 ms | 520 / 500 / 460 ms |
| İlk 16 kart, ilk yükleme dahil | 7,43 s | 7,39 s |
| Son dağıtım → temizleme başlangıcı | 1,00 s | 1,00 s |
| Temizleme başlangıcı → kutuya boşaltma işareti | 4,741 s | 4,741 s |
| Son dağıtım → kutuya boşaltma işareti | **5,741 s** | **5,741 s** |
| Temizleme başlangıcı → kayıt sonu | 6,16 s | 6,16 s |
| Hazne değişimi | Ölçülmedi | Ölçülmedi |

**B · Sonuç hangi tanıma duyarlı?**

- 04-S, t = 0,30 s komutundan 230 ms önce ilk yüklemeye başlıyor. İlk bırakma t = 0,75 s. 04-L yüklemeye komutla başlıyor ve t = 0,86 s’de bırakıyor. Açılış ölçümünde 04-S'nin 230 ms farkı açıkça gösterilmeli.
- Krupiye kartının yüz normalinin yukarı döndüğü ilk işaret ile ek kart talebi arasında iki kayıtta da 850 ms var. O işaretten 19. kartın bırakılmasına 04-S’de 1,19 s, 04-L’de 1,31 s geçiyor. Yüz normalinin değişmesi tek başına kartın kamera tarafından okunduğunu göstermez. Tetik tanımını stüdyo belirlemeli.
- Son bırakmadan sonraki 1 saniyede kol ödeme sırasında süpürme konumuna gidiyor. [Kodda](../../physics/integrated.py) temizlik sayacı bundan sonra başlıyor. Kayıt sonu, üretimde yeni ele hazır sinyaliyle henüz eşleştirilmedi. Temizlikte eski fizik kaydı tekrar kullanıldı. [İkinci inceleme](../caner-review.md) aynı sınırlamayı bildiriyor.
- Varsayılan ivmenin yarısında iki ana düzende de 10. kart tam **650 ms** sürüyor ve katı eşik kaçıyor. Bu [duyarlılık sonucu](../deal-sweep.csv), tek nominal koşunun üretim garantisi vermediğini gösteriyor.
- [Tur planı](../../physics/round_plan.py) belirli bir yedi oyunculu eli kullanıyor. [Hibrit değerlendirmesinde](../caner-review.md) 300 elde 4.142 karttan ikisi 650 ms eşiğine takılıyor. Bu sonuç farklı bir tasarıma ait ve seyrek oturumların ayrıca denenmesi gerektiğini gösteriyor.

## 3. Kararı değiştirecek sorular ve kabul deneyleri

**C · Organizatörle netleştirilecekler**

1. İlk kart ve beklenmeyen ek kart için süre hangi stüdyo sinyaliyle başlıyor? Son olay vakum kapanışı, kartın durması, okuyucu onayı veya yazılım kabulünden hangisi? Paralel dağıtımda tek kart gecikmesi ile ardışık bırakma aralığı nasıl değerlendiriliyor?
2. İlk kartı önceden ayırmak ve kapalı bir ara haznede tutmak mümkün mü? Sonraki kart talep edilmezse, el erken biterse veya bağlantı kesilirse sıra nasıl muhafaza edilmeli?
3. Masa temizliği hangi komutla başlıyor? Kartın yüzeyden kalkması, kutuya girmesi veya kolun yeni ele hazır olmasından hangisi bitiş sayılıyor? Hazne değişiminde son eski kart, ilk yeni kart ve mutabakatın olayları nasıl tanımlanıyor?
4. Tabla kesilebilir mi? Kamera, servis ve süpürge için yasak hacimler, hedef koordinatları, konum ve açı toleransları ile kart ve okuyucu özellikleri neler?
5. Erken Blackjack kontrolü, farklı kapalı kart sıraları, el bölme ve sigorta için hangi varyantlar zorunlu? Açık duyuruda el bölme ve sigortanın ayrıntıları belirtilmiyor. Tam çevrim sınırı, istatistik, örnek büyüklüğü ve izin verilen arıza oranı nedir?

**B/C · Proje içi kabul önerisi.** Yedi konumun boş olmayan 127 kombinasyonunu, özellikle yalnız 1 ve 7 doluyken, iki ana mekanizmada da çalıştırın. İçeride ilk ve ek kart için soğuk ve hazır başlangıcı, komutu, tek kart algısını, bırakmayı, kartın durmasını ve stüdyo onayını ayrı kaydedin. Her koşulda en uzun süre, P99, gecikme sayısı ve eksik kart sayısı birlikte raporlansın. Krupiye sırası, çift besleme ve sensör uyuşmazlığı, kartın beklenmedik görünmesi, kontrollü duruş ile ancak sıra doğrulandıktan sonra yeniden başlama sınansın. Sıkışma giderme ve insan müdahalesini toplam turdan çıkarmayın. Bu yöntem proje önerisidir.

## 4. Başvuru, paylaşım ve haklar

**A** [Başvuru sayfası](https://challenge.arriselive.com/) ve [17 Kasım 2026 tarihli şartlar §3–6](https://challenge.arriselive.com/terms-and-conditions/) son günü **31 Aralık 2026** olarak gösteriyor. Şartlar tarihin değiştirilebileceğini belirtiyor. Kapanış saati ve saat dilimi açık sayfada doğrulanmadı. Üç ekibin en fazla dört aylık demo sürecine alınması, ardından bir ortağın seçilmesi öngörülüyor. Ödeme ve seçim ayrıca imzalanacak anlaşmalara bağlı.

- **Başvuru dosyası.** İngilizce [resmî form](https://forms.cloud.microsoft/e/dsYJKZbTW5) üzerinden ekip ve iletişim bilgileri, geçmiş iş örnekleri, uygunluk anlatısı ve **en çok üç sayfa** çözüm PDF’si bekleniyor. [Şartlar §5.1–5.3](https://challenge.arriselive.com/terms-and-conditions/) temel şema, ürünün işleyişi, donanım, yazılım ve özel parçaları tarif ediyor. Formun ilk sayfası açıldı. Bilgi girilmedi, sonraki aşamadaki dosya boyutu sınırı doğrulanmadı ve başvuru gönderilmedi.
- **Ekip.** [Şartlar §4](https://challenge.arriselive.com/terms-and-conditions/) her üyenin en az 18 yaşında ve bulunduğu ülkede yasal yeterliğe sahip olmasını, ekip temsilcisinin yetkilendirilmesini ve aksi yazılı kararlaştırılmadıkça başvuru sahibi başına tek başvuruyu öngörüyor. [Gizlilik bildirimi §1.3 ve §3.3](https://challenge.arriselive.com/privacy/) bilgileri paylaşılan ekip üyelerine bildirimin iletilmesini istiyor.
- **Haklar ve açık depo.** [Şartlar §2, §5.4, §8.2–8.9](https://challenge.arriselive.com/terms-and-conditions/) gönderimle bağlantılı bağlantıları ve diğer malzemeleri geniş tanımlıyor. Seçilmeyen başvurular için de hak devri hükümleri bulunuyor. Önceden mevcut fikrî haklar ayrı açıklanmalı. Bunlar için geniş lisans öngörülüyor. Açık kaynak, üretici CAD dosyaları, ticari donanım, yazılım ve üçüncü taraf hakları tek tek değerlendirilip ilgili lisanslar bildirilmeli. Tam depo bağlantısını başvuruya dahil etmeden önce hak kapsamını hukuk danışmanıyla inceleyin.
- **Gizlilik ve tanıtım.** [Şartlar §7.2(d), §11 ve §12.1](https://challenge.arriselive.com/terms-and-conditions/) önceden yazılı izin olmadan kamuya açık olmayan organizatör içeriğinin herkese açık yapay zekâ araçlarına veya harici platformlara iletilmesini kısıtlıyor. Marka kullanımı ve yarışma, başvuru veya seçime dair kamu açıklamaları için de yazılı onay öngörülüyor. Herkese açık depodaki adlandırmaları ve duyuruları başvuru öncesi gözden geçirin. Özel brif ve stüdyo çizimlerini açık depoya koymayın.

Bu bölüm başvuru öncesi dikkat noktalarını özetler. [Devir belgesinde](../../handoff.md) başvuru veya onay kaydı bulunmadığı yazıyor. Başvuru durumu, verilmiş özel izinler ve sözleşmeler bu incelemede bağımsız olarak doğrulanmadı.
