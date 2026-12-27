# Hibrit ve ana görüntüleyici

- `ana-goruntuleyici/ROBOT-KRUPIYE.html`: sekiz tasarımın hepsi tek dosyada. İndirip çift tıklayınca açılır, internet gerekmez.
- `dist/HIBRIT.html`: yalnız hibritin 3B görüntüleyicisi.
- `rapor.md`: hibritin sonuçları, varsayımları ve sınırları.
- `docs/parca-listesi.csv`: hibritin parçaları.
- `out/`: ölçüm dosyaları (`kart-sureleri.csv`, `dayaniklilik.csv` ve ham JSON).
- `karsilastirma/`: bütün tasarımların puanları ve maliyet tahmini.

Diğer tasarımlar kendi dallarındadır: `orbit-01`, `tambur-8`, `akis-01`, `astra-04`, `astra-02-kanat` ve `main` (ASTRA 03).

## Yeniden çalıştırma

Python 3.11+ ve Node 20+ gerekir. `orbit/` ve `tambur/` o iki tasarımın kendi paketleridir; hibrit onları kullanır.

```
pip install mujoco==4.1.0 numpy shapely
for s in round shoe split full; do python3 -m hibrit.export $s; done   # kayıtlar
python3 -m hibrit.robust        # 31 zorlanmış tam el, yaklaşık 10 dakika, 4 çekirdek
python3 -m hibrit.pace 300 2    # rastgele eller, yalnız hareket
python3 -m hibrit.tables        # farklı masalarda temizlik
python3 -m hibrit.post          # deste yuvası direğinin açıklığı
python3 -m hibrit.summary       # out/results.json ve CSV dosyaları
cd viewer && npm ci && node build.mjs && cd ..
git fetch origin && python3 ana-goruntuleyici/build.py   # öbür görüntüleyicileri kendi dallarından alır
```
