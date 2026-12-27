# ORBIT 01

Uçan hazneli robot krupiye: tasarım, fizik benzetimi ve 3B görüntüleyici.

- `dist/ORBIT-01.html`: görüntüleyici. Çift tıklayınca açılır, internet gerekmez.
- `rapor.md`: sonuçlar, varsayımlar ve sınırlar.
- `docs/parca-listesi.csv`: parçalar.
- `out/`: ölçüm dosyaları (`kart-sureleri.csv`, `dayaniklilik.csv` ve ham JSON).

## Yeniden çalıştırma

Python 3.11+ ve Node 20+ gerekir.

```
pip install mujoco==4.1.0 numpy shapely pytest
for s in round shoe split full; do python3 -m orbit.export $s; done   # görüntüleyici kayıtları, yaklaşık 3 dakika
python3 -m orbit.extras; python3 -m orbit.singulate; python3 -m orbit.sweep; python3 -m orbit.clearance; python3 -m orbit.pace 400
python3 -m orbit.robust cases 4; python3 -m orbit.robust random 24 4  # yaklaşık 20 dakika, 4 çekirdek; ardından python3 -m orbit.report raporu yazar
python3 -m orbit.summary
cd viewer && npm install && node build.mjs
python3 -m pytest tests
```

Bütün tasarım değerleri `orbit/params.py` dosyasındadır.
