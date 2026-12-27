# ASTRA 04 için SCARA seçimi

26 Aralık 2026 · [Hesap tablosu](scara.csv) · [Hesap kodu](../physics/scara_screen.py)

**Seçim: Stäubli TS2-80, 400 mm Z, taban montajı, CS9 kontrolcü.** Yeterli hız ve çevrim verisi olan adaylar içinde taranan yerleşimlerde en düşük tahmini kart süresini verdi. TS2-100 ile fark sadece 3 ms.

[Önceki taramada](https://github.com/cemalhekim/dealer-twin/blob/2fda132/engineering/scara.md) TS2-100 seçilmişti. İki taban konumunda aynı alış noktası ve aynı bilek izi kullanılmıştı. Yeni hesap her robota kendi en iyi tabanını, alış noktasını ve dirsek yönünü verir. Kol ivmesi de her robotun kendi katalog çevriminden (25–300–25 mm) hesaplanır.

| Model | Katalog çevrimi | En yavaş kart | 16 kart | Not |
|---|---:|---:|---:|---|
| [**Stäubli TS2-80**](https://www.staubli.com/content/dam/robotics/products/robots/ts2/TS2-80-4-axis-product-data-sheet-EN.pdf) | 0,30 s | **528 ms** | **6,74 s** | Seçildi |
| [Stäubli TS2-100](https://www.staubli.com/us/en/robotics/products/industrial-robots/ts2-100.html) | 0,35 s | 531 ms | 7,28 s | Yedek seçenek, daha çok erişim payı |
| Epson GX10-C854S | 0,37 s | 573 ms | 7,83 s | J1 ve J2 hızları ayrı yayımlanmıyor |
| [ABB IRB 930-12/1.05](https://carolinamotioncontrols.com/content/abb-robotics/IRB-930/ABB-IRB-930-Datasheet.pdf) | 0,39 s | 584 ms | 8,08 s | |
| [Mitsubishi RH-20FRH100](https://www.mitsubishielectric.com/fa/products/rbt/robot/pmerit/horizontal/spec2.html) | 0,36 s | 652 ms | 8,22 s | |
| Mitsubishi RH-20FRH85 | 0,30 s | 670 ms | 8,57 s | Çevrim aynı, eklemler yavaş |
| ABB IRB 930-12/0.85 | 0,38 s | 688 ms | 8,61 s | |
| OMRON i4-850H, sürekli | 0,50 s | 781 ms | 10,58 s | Kısa süreli 0,31 s ile 519 ms |

Bu süreler 10 ms kare yuvarlaması ve besleyici beklemesi olmadan robotun kendi süresidir. Hücrenin toplamı 7,43 s'dir. Eklem hızları kataloğun %90'ı.

## Daha hızlı olabilecek modeller

- **[IAI IXA-60](https://www.valin.com/sites/default/files/2023/asset/document/IXA-SCARA-Robot-from-IAI-Fastest-in-the-Industry.pdf)** bulduğum en kısa katalog çevrimine sahip (0,26 s). 600 mm erişimi masanın kenarına yetmiyor.
- **FANUC SR-20iA** için yayımlanmış çevrim bulamadım. 0,30 s varsayılırsa 468 ms, yaklaşık 0,35 s olursa TS2-80 ile eşit. SR-12iA 0,30 s varsayımıyla 529 ms, Shibaura THE1000 593 ms.
- **[DENSO HM-40A0](https://www.densorobotics.com/products/4-axis/hm-series/)** 0,31 s çevrimle 468 ms, HM-4085 487 ms verir. J1 ve J2 hızları ayrı yayımlanmadığı için hesap yalnızca birleşik hıza dayanır.

FANUC ve DENSO'dan satın almadan önce bu masanın yolu ve gerçek uç yüküyle çevrim testi istenmeli. Sonuç TS2-80'i geçerse seçim değişir.

## TS2-80'in 04-S içindeki kullanımı

| Eksen | Dağıtımda katalog kullanımı |
|---|---:|
| J1, 550°/s | %90 |
| J2, 700°/s | %88 |
| J3, 2,1 m/s | %38 (tüm turda %53) |
| J4, 2.500°/s | %14 (tüm turda %22) |

04-L aynı J1 ve J2 değerlerini, J4 için %56 kullanır. En uzak erişim 782,4 mm, robot sınırı 800 mm. 17,6 mm radyal pay için kurulum toleransları ayrıca doğrulanmalı. J4 ataleti en çok 0,10 kg·m². Süpürgeli uç takım tartılmadan bu seçim kesin sipariş değildir.

## Tekrar

```sh
python -m physics.scara_screen
python -m unittest tests.test_scara_screen
```
