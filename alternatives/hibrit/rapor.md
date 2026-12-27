# HİBRİT: robot krupiye, benzetim raporu

ORBIT 01'in kart seren başlığı, hazır bir SCARA robot (Epson GX10-B 850) ve TAMBUR 8'in yarım halkası tek hücrede birleşti. Tam elde üç süre şartını da sağlıyor. Bütün sonuçlar benzetimdir, gerçek donanım denenmedi.

| Şart | Sınır | Hibrit |
|---|---|---|
| En yavaş kart (19 kart) | 650 ms | 532 ms |
| Deste değişimi | 30 s | 2,33 s |
| Temizlik, 19 kart | 5 s | 2,32 s |
| Temizlik, 33 kart, tek geçiş | 5 s | 2,33 s |
| İlk 16 kart | – | 5,66 s |

> [Entegrasyon kontrolü](../../engineering/caner-review.md) sırasında örnek elde 546 ms ve 5,696 s ölçüldü. 33 kartta aynı başlangıçla bir kart kaldı. Yukarıdaki tablo orijinal kaydın sonuçlarını gösteriyor.

## Önerideki taslaktan fark

İlk taslakta kartları ORBIT 01'in uzun bıçağı topluyordu. Bıçak SCARA'nın ucunda oyuncuların ve fişlerin üzerine taşıyordu, bu yüzden yerine TAMBUR 8'in yarım halkası geldi. 33 kartın temizliği iki geçişten tek geçişe, 4,13 saniyeden 2,33 saniyeye indi.

İlk halkada (24 mm duvar, üstü açık) bir kart duvarın üstünden kaçtı. Duvar 38 mm oldu ve üstüne saydam çatı kondu. Bundan sonraki denemelerde, dudak keçeye değdiği sürece masada kart kalmadı.

## Zorlanmış koşullar

31 tam el koşusunun 28'i bütün şartları sağladı. Kalanlar:

- **Çok sert kart ve 1,0 m/s serme hızı:** bir kart 27 mm saptı. Aynı kart 0,8 m/s ile geçti. Hız 0,8 m/s kalmalı.
- **Düz çizgi ivmesi 20 yerine 10 m/s²:** en yavaş kart 690 ms. 20 m/s² Epson'dan doğrulanmalı.
- **Halka ile keçe arasında 0,15 mm boşluk:** 1 kart masada kaldı. Dudak keçeye değmek zorunda.

Robotun ivmesi yarıya inince en yavaş kart 614 ms, daha ucuz Epson LS10-B ile 638 ms oldu.

300 rastgele elin hareket hesabında dağıtılan 4.142 kartın 2'si sınırı aştı (686 ms). İkisi de masada yalnız 1. ve 7. oyuncunun olduğu eldeydi. Bu geçiş için hareket profili iyileştirilmeli.

## Kanıtlanmayanlar

- Hareket hâlinde kart sermenin gerçekteki doğruluğu. En büyük risk budur.
- Benzetimde başlığı güçlü bir taşıyıcı kol götürür. Robotun torku ve eklem hızları aynı hareket için ayrıca hesaplanır.
- J1 ve J2'nin ayrı hız sınırları, uç takımın 2,9 kg kütlesi ve bilek ivmesi varsayımdır.
- CAD çizimi ve fiyat teklifi yoktur.
