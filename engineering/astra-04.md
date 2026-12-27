# ASTRA 04 · Stäubli TS2-80 ile iki düzen

26 Aralık 2026 · 7 oyuncu · 19 kart · yalnızca simülasyon

**Komut anından ölçünce iki düzende de 19 kart 650 ms altında.** 04-S ilk kartı 450 ms’de verir. İlk yüklemeyi de sayarsak 230 + 450 = 680 ms olur. 04-L boş başlangıçta 560 ms sürer. [Bağımsız kontrol](caner-review.md). Önerilen 04-S en yavaş kartı 530 ms'de verir ve ilk 16 kartı 7,43 s'de bitirir.

| | Yüklenen hal | Repo, ASTRA 03 | **04-S mekik** | **04-L asansör** |
|---|---:|---:|---:|---:|
| Robot | Epson GX10-C | Epson GX10-C | TS2-80 | TS2-80 |
| En yavaş kart, hedef < 650 ms | 1.170 ms | 630 ms, 52 m/s² varsayımıyla 710 ms | **530 ms** | **560 ms** |
| 16 kart, ilk hazırlık dahil | 14,64 s | 9,78 s, 52 m/s² varsayımıyla 10,64 s | **7,43 s** | **7,39 s** |
| Oyun içi ek kart | – | – | 340–410 ms | 460–520 ms |
| Temizlik, hedef < 5 s | 4,98 s | 4,98 s | 4,74 s | 4,74 s |
| Kapalı kart görüş denetimi | Kaldı | Geçti | Geçti | Geçti |

Her iki eski sürüm uç ivmesini 100 m/s² varsaydı. Epson'un katalog çevriminden (0,37 s) 20 ms örtüşmeyen süre varsayımıyla yaklaşık 52 m/s² tahmin edildi. Bu varsayım üretici ivme sınırı olarak kullanılamaz. Repo sürümü bu değerle 650 ms sınırını geçemez. Yeni düzenlerde TS2-80'in 0,30 s çevriminden çıkan 84 m/s² kullanılır.

## Değişenler

- **Robot:** Stäubli TS2-80, 400 mm Z. Taban ekseni Y = −100 mm, alış noktası Y = 280 mm. [Seçim ve tarama](scara.md).
- **04-S, yüklenen yan beslemenin devamı.** Kanatlı çevirici kaldırıldı. O parça 92 mm yükseliyor, 95 mm duvar istiyor ve yaklaşık 1,1 s sürüyordu. Yerine 130 ms'lik çift tırnaklı mekik ve 38 mm kapalı kutu içinde 160 ms'de dönen kaset geldi. Sonraki kart kasette hazır bekler.
- **04-L, repodaki merkezî beslemenin devamı.** Döner kaset ve 82 mm asansör korundu. Yeni robot ve örtüşen hareketler süreyi kısalttı.
- **Örtüşme:** Vantuz dönüşün sonunda alçalır, kol kart 20 ms kalktıktan sonra yola çıkar. Robot ödeme sırasında süpürme başlangıcında bekler.

04-S önerilir. En yavaş kartı 30 ms, oyun içi kartları yaklaşık 110 ms daha hızlıdır. Bir büyük eksen (asansör) eksiktir. 04-L masa üstünde kutu istemiyorsanız uygundur. İkisi de masa kesimi ister.

## Ölçüm tanımı

İlk kart komuttan bırakmaya, 2–16 ardışık bırakmalar arasında, ek kartlar talepten bırakmaya ölçülür. ARRISE'ın resmî zaman tanımı teyit edilmedi. Ekibin 6 s iddialı hedefine ulaşılmadı.

## Dayanıklılık

[Kart bazlı tablo](deal-sweep.csv). En yavaş kart, ms:

| Koşul | 04-S | 04-L |
|---|---:|---:|
| Temel, vakum 20 ms, tahliye 10 ms | 530 | 560 |
| Kol ivmesi %70 | 580 | 580 |
| Kol ivmesi %60 | 600 | 600 |
| Kol ivmesi %50 | 650, kaldı | 650, kaldı |
| Vakum 40 ms, tahliye 20 ms | 560 | 590 |
| Vakum 50 ms, tahliye 30 ms | 580 | 610 |

Kol ivmesi varsayılanın %60'ına düşse de hedef tutar.

04-S kasetinin temas modeli 30 koşulda denendi (sürtünme 0,20–0,40, yay 0,15–0,30 N, iki zaman adımı). 30'u da geçti. En büyük temas örtüşmesi 0,129 mm. İlk denemede uç dayama teması 0,15 mm sınırını aştı. Dayamanın sayısal temas sertliği artırıldı. Bu bir model ayarıdır, malzeme ölçümü değildir.

Oynatıcı montaj denetimi tüm karelerde geçti. En uzak erişim 782,4 mm (sınır 800 mm). Önceki 3,5 mm boşluk değeri tekrarlanamadı. 04-S için örneklenmiş karelerde uç takım kutuları ile besleme kapağı arasındaki en küçük üç boyutlu mesafe 6,36 mm. Montaj toleransı ve dinamik esneme hesaba katılmadı.

## Sınırlar

- Donanım denenmedi. Kontrolcü yolu, tork, ısınma ve oturma süresi ölçülmedi.
- Uç takım tartılmadı. TS2-80 katalog çevrimi 2 kg yük içindir. Süpürgeyle toplam kütle ve atalet (en çok 0,10 kg·m²) ilk doğrulanacak değerdir. J3 ve J4 ivmeleri varsayımdır.
- Besleyici hareketleri komutla verilir. Motor tepkisi, kart esnemesi ve hazneden tek kart ayırma modellenmedi.
- Süpürme temasları eski MuJoCo kaydından gelir. Tüm el tek fizik koşusunda çözülmedi.
- 04-S görüş denetimi baskı alanını kart kenarından 1,5 mm içeride kabul eder. En çok 1,5 mm beyaz kenar görülebilir. Gerçek kamera ve yansıma denenmedi.
- Deste değişimi (< 30 s) ölçülmedi.
- STEP ve CAD paketi eski F3 çenesini anlatır. ASTRA 04 için üretim CAD'i yok. [ASTRA 04 parça listesi](bom-astra04.psv) gerekli değerleri verir.

## Tekrarlama

```sh
python -m physics.cassette_feed
python -m physics.integrated
python -m physics.deal_sweep
python -m physics.scara_screen
python -m unittest discover -s tests
(cd gripper3d && npm ci && npm run build && npm test)
```

Oynatıcılar: `out/exports/ASTRA-Blackjack.html` (04-S) ve `out/exports/ASTRA-Blackjack-lift.html` (04-L).
