# TAMBUR 8

Sekiz kart taşıyan SCARA krupiye: tasarım, fizik benzetimi ve 3B görüntüleyici.

- `dist/TAMBUR-8.html`: görüntüleyici. Çift tıklayınca açılır, internet gerekmez.
- `rapor.md`: sonuçlar, varsayımlar ve sınırlar.
- `docs/parca-listesi.csv`: parçalar.
- `out/`: ölçüm dosyaları (`kart-sureleri.csv`, `dayaniklilik.csv` ve ham JSON).

## Yeniden çalıştırma

Python 3.11+ ve Node 20+ gerekir.

```
pip install mujoco numpy pytest
for s in round shoe split full; do python3 -m tambur.export $s; done    # görüntüleyici kayıtları
python3 -m tambur.extras; python3 -m tambur.singulate; python3 -m tambur.seats 4; python3 -m tambur.pace 300 4
python3 -m tambur.robust cases 0 25 4; python3 -m tambur.robust random 0 24 4    # yaklaşık 20 dakika, 4 çekirdek
python3 -m tambur.summary; python3 -m tambur.report
cd viewer && npm install && node build.mjs && cd ..
python3 -m pytest tests
```

Bütün tasarım değerleri `tambur/params.py` dosyasındadır.
