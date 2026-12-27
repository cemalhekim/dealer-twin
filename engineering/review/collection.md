# Hibrit toplama deneyi · Masa kesmeden 33 kart

**Tercih edilen geometri masa arkasına bağımsız taşıyıcıyla kurulan bir kutu.** Kartların masadan kaybolması tek başına yeterli bir başarı ölçütü değil. Son konumda kutunun içinde kalıp kalmadıklarını da kontrol ettim. Bu çalışma, mevcut Hibrit yolunu sabit tutup yalnız alıcı geometrisini değiştiriyor. Üretim veya donanım doğrulaması içermiyor.

## Yerleşim varsayımı

[Dealer Twin masa çiziminde](../../gripper3d/src/table.js) yarıçap 980 mm, keçenin arka sınırı Y=−120 mm ve tabla 30 mm kalınlıkta. 80 mm etek dahil dış kenar Y=−200 mm. Yerel koordinat sisteminde bu dış kenar Y=0, oyuncular pozitif Y yönünde. Bu yüzden mekanizmanın tüm noktalarını Dealer Twin sistemine aktarırken Y’den 200 mm çıkarılır. [Caner’in özgün görüntüleyicisinde](../../alternatives/hibrit/viewer/src/scene.js) ise arka kenar Y=−600 mm. Orada aynı hazneyi aynı koordinatlara koymak yüzeyi keser. Düz kenar, yükseltilmiş arka bordür olmaması ve keçe bitişinin takılmaması gerçek masada ölçülmeli.

Dış kutunun ağzı X=220–920, Y=−450–0 mm. İç taban keçeden 210 mm aşağıda. Yan ve arka duvarlar 20 mm kalınlıkta. Hibrit 02’de tabla altında Y=0–80 mm boyunca uzanan, kalınlığı 49 mm olan bir arka destek modellendi. Tabla tarafındaki kutu duvarı bu desteğin altından, Z=−79 mm’den başlar. Kutu ve tabanın dış zarfı 740 × 490 × 220 mm. Arka kenarın ötesinde 470 mm boşluk ve aşağıda çıkarma alanı gerekiyor. Sol sınır X=200 mm, sağ sınır X=940 mm. Sağda nominal tabla sınırına 40 mm kalır. Yaklaşık 66 litre geometrik hacim, üst koruma, erişim engeli ve kart sayımı gerektirir. Açık ağızla kullanıcıya sunulmamalı. Bu deneyde masa üstünün düz kenarı ve alıcı fiziksel modele dahil, yarıçap sınırındaki oyuncu bordürü, bağlantılar ve ayaklar hariç.

## Aynı sorunlu başlangıçta yapılan değişiklikler

Orijinal [Hibrit modelinde](../../alternatives/hibrit/hibrit/cell.py) yedi oyuncunun her birine dört kart, krupiyeye beş kart konuyor. Başlangıç 0, yerleşim gürültüsünü tekrarlayan rastgele sayı tohumudur.

| Geometri | Ağız, mm | Derinlik, mm | Keçede kalan | Temizlenme |
|---|---:|---:|---:|---:|
| Özgün iç kesim | 380 × 150 | 210 | 1 | başarısız |
| Küçültülmüş iç kesim | 340 × 120 | 210 | 1 | başarısız |
| Sığ ek tabla | 380 × 150 | 24 | 19 | başarısız |
| Sığ ek tabla | 540 × 180 | 24 | 0 | 2,394 s |
| Sığ ek tabla | 640 × 300 | 24 | 0 | 2,387 s |
| Geniş açıklık, yan yüzeyler korunmuş | 700 × 450 | 210 | 0 | 2,339 s |

İlk iki denemede 6. kartın merkezi X=804,9 ve Y=−44,1 mm’de kaldı. Yalnızca açıklığı daraltmak sağa kaçışı önlemedi. Sığ ek tabla seçeneğinde 10 mm üst panel, 24 mm iç derinlik, 4 mm alt plaka ve 2 mm alt pay ile oyun yüzeyi 30 mm yükseliyor. 380 × 150 mm sığ tasarımda temas modelinin tabanı deldiği örnekler de görüldü. Daha büyük iki sığ seçenek tek başlangıçta geçti. Kart çıkarma, eğilme ve tekrar dolma ayrıca sınanmalı.

## Doğrulama

Kaynak kodun süre ölçütü, son kartın bütün parça merkezlerinin ilk kez Z=−5 mm altına indiği anı esas alıyor. Kutuya düşüş tamamlanıp sistem yeniden hazır olana kadar geçen süre daha uzun. Son karede her kartın yedi rijit parçasının sekiz köşesine eşdeğer eksen izdüşümünü denetledim. Alt ve yan duvarlara sayısal temas için 0,5 mm pay verdim. Bu bir montaj toleransı değil. Koşullar birbirinden bağımsız yeni süreçlerde çalışıyor.

Geniş açıklıkla eski modelin yan keçe parçalarını koruyunca başlangıç 0–3 için masa sırasıyla 2,339 / 2,332 / 2,333 / 2,341 s’de temizlendi. Her seferinde 33 kartın parça merkezleri kutudaydı. Başlangıç 1’de bir kartın köşesi ek sınır testini geçmedi. Bu yüzden dış kutuyu ayrıca gerçek düz kenar ve yalnızca kutu duvarlarıyla denedim.

| Dış kutu başlangıcı | Yüzey temizliği, Hibrit 01 (arka destek eklenmeden önce) | Son karede tüm köşeleri içeride | Kutu içindeki en yüksek noktanın yüzeye uzaklığı |
|---|---:|---:|---:|
| 0 | 2,342 s | 33/33 | 104,47 mm |
| 1 | 2,334 s | 33/33 | 206,57 mm |
| 2 | 2,355 s | 33/33 | 206,22 mm |
| 3 | 2,344 s | 33/33 | 203,60 mm |
| 4 | 2,337 s | 33/33 | 207,02 mm |
| 5 | 2,339 s | 33/33 | 146,13 mm |

**İlk dış kutu deneyi** — Altı başlangıcın hepsinde 33 kart tamamen kutuda kaldı. Süreler 2,334–2,355 s. Bu karşılaştırma Hibrit 01 taşıyıcısında, arka destek eklenmeden önce yapıldı. Betikteki güncel `external` seçeneği ise destekli geometri kullanır. Modellerde kart başına 1 mm konum ve 0,01 radyan açı standart sapması kullanılıyor. Altı başlangıç, nem, keçe birleşimi, hava akımı, defalarca kullanım veya sıkışma güvenilirliğini göstermez. Kartları süpürme ile yüzeydeki çevirme mekanizması bağımsızdır. İkincisi de çözülmeden masanın tamamının kesimsiz kurulabileceği söylenemez.

## Hibrit 02 kontrolü

[Hibrit 02](../../alternatives/hibrit/hibrit/h02.py) son ayarlarında aynı altı başlangıçla yeniden çalıştırıldı. TS2-80, Y=−130 mm taban, 2,9 kg uç yükü, 0,72 ivme çarpanı ve J1/J2 hızları için %88 hedefi kullanıldı. Dış kutunun ağzı aynı kaldı. İlave 80 mm arka desteğin etkisi de bu testte mevcut.

| Başlangıç | Temizlik | Kutudaki merkezler | Köşe testinden geçen kart | En büyük taşma |
|---|---:|---:|---:|---:|
| 0 | 2,349 s | 33/33 | 33/33 | ≤0,5 mm |
| 1 | 2,356 s | 32/33 | 32/33 | 11,198 mm |
| 2 | 2,342 s | 33/33 | 33/33 | ≤0,5 mm |
| 3 | 2,343 s | 33/33 | 33/33 | ≤0,5 mm |
| 4 | 2,355 s | 33/33 | 32/33 | 3,577 mm |
| 5 | 2,341 s | 33/33 | 33/33 | ≤0,5 mm |

İlk yerleşimin 2,349 s sonucu tam masa dışa aktarımıyla aynı. Altı başlangıcın hepsinde yüzey temizlendi. Tamamı hazne içinde olma testini yalnız dört başlangıç geçti. Özellikle başlangıç 1’de 4. kartın bir kısmı simülasyondaki 10 mm tabanı tamamen geçiyor. En derin nokta nominal tabanın 11,198 mm altında. Başlangıç 4’te bir kartın köşesi tabla tarafındaki Y duvarına 3,577 mm giriyor. Bu iki ihlal temas çözümünden kaynaklanabilecek bir fizik tutarsızlığıdır. Gerçek kutuda bu sürede sorunsuz toplama kanıtı sayılamaz.

**Zaman adımı kontrolü** — Başlangıç 1 ve 4’ü 0,20 ms yerine 0,10 ms fizik adımında yeniden koştum. Temizlik sırasıyla 2,361 s ve 2,352 s sürdü. İki koşulda da 33 kartın tüm köşeleri hazne denetimini geçti. Sonuç simülasyon adımına duyarlı. İlk ihlaller geçerliliğini koruyor. Bir adımlık kontrol gecikmesi de fizik adımıyla değiştiği için tek nedenin temas çözümü olduğu sonucu çıkarılamaz.

**Kapsam** — Bu çalışma önceden yerleştirilmiş 33 kartla başlar. Hibrit 02’nin ayrıca üretilen 19 kartlık tam el kaydında yüzey temizlenmesi 2,320 s, kolun yeni çevrime hazırlanması 3,616 s sürüyor. Gerçek oyundaki kart kaymalarını kapsayan daha geniş örneklem ve önceden dolmuş hazne deneyi gerekli.

## Tekrar çalıştırma

[Betik](collection.py) özgün Hibrit dosyalarını diskte değiştirmeden seçilen koşulu ayrı süreçte uygular. Depo kökünden MuJoCo 4.1.0, NumPy 2.5.5 ve Shapely yüklü Python ortamıyla çalıştır.

```sh
python engineering/review/collection.py --cases baseline narrow tray small tiny --seeds 0
python engineering/review/collection.py --cases edge --seeds 0 1 2 3
python engineering/review/collection.py --cases h02 --seeds 0 1 2 3 4 5
python engineering/review/collection.py --cases h02-fine --seeds 1 4
```

Her satırda `time` kaynağın temizlik süresini, `left` yukarıda kalan kart sayısını, `inside` parça merkezlerinin açıklık içinde olduğu kart sayısını, `contained` son karede tamamı iç hacme sığan kart sayısını ve `violation_mm` izin verilen sayısal payın dışındaki en büyük X/Y/Z taşmasını verir. Bu son denetim zaman serisindeki ara çarpışmalar için bir uygunluk belgesi sağlamaz.
