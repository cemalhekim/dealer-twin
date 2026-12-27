# Model B: hazne robotun ucunda

İki son seçenekten B. Stäubli TS2-80 robotun ucundaki başlık sekiz destelik hazneyi taşır ve kartı hareket ederken serer. Tasarım Hibrit 02 ile aynıdır (`alternatives/hibrit`). Fark, robot ucundaki yükün hesaplanan 3,7 kg (3,1–4,4) ile alınmasıdır. Yalnız simülasyon ve hareket hesabı, hiçbir şey tartılmadı ya da donanımda denenmedi.

`dist/MODEL-B.html` tek dosyadır, internet gerekmez. Diğer seçenek: [Model A (Birleşik 01)](https://github.com/caner1396/dealer-twin-astra-04/tree/birlesik-01/alternatives/birlesik).

| Ölçüm (3,7 kg) | Sonuç | Kaynak |
|---|---:|---|
| En yavaş kart, 7 oyuncu, 19 kart | 512 ms | MuJoCo |
| En yavaş kart, 127 oturma düzeni | 587 ms (4,4 kg ile 599) | hareket hesabı |
| İlk 16 kart | 5,67 s | MuJoCo |
| Masa boş, 19 / 33 kart | 2,33 / 2,36 s | MuJoCo |
| Hazne değişimi | 2,23 s | MuJoCo |
| Serme sapması, 19 kart | en çok 3,1 mm | MuJoCo |

## Zorlu koşullar: 8 koşunun 5'i geçti

Geçmeyenler: çok sert kart (10,1 mm sapma, sınır 10), 0,15 mm dudak boşluğu (17 kart masada kaldı), kaygan merdane (kapalı kartın yüzü bir an göründü). Hepsi `out/zorlu-kosullar.json` içinde. 10 m/s² serme ivmesinde en yavaş kart 646 ms, sınıra 4 ms kalıyor.

## Yeniden çalıştırma (depo kökünden)

```sh
pip install mujoco==4.1.0 numpy shapely numba
export PYTHONPATH="$PWD/alternatives/hibrit"; S=alternatives/model-b/sim
for s in round full split shoe seats; do python $S/run.py $s; done
python $S/stress.py
cd alternatives/model-b/viewer && npm ci && node build.mjs
```

Açık konular: başlığın tartılması, hareket ederken sermenin gerçek kartla denenmesi, arka konsolun saha koruması. Robot torku tahmini bir modelden gelir (katalog çevriminin %72'si).
