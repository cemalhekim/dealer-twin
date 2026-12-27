# AKIŞ 01

Robotsuz krupiye masası: benzetim, testler ve 3D görüntüleyici. Hiçbir parça gerçekte denenmedi; sonuçlar bilgisayar benzetimidir.

- `dist/AKIS-01.html`: görüntüleyici. İndirip çift tıklayınca açılır.
- `dist/rapor.md`: sonuçlar, varsayımlar ve sınırlar.
- `docs/parca-listesi.csv`: parçalar.
- `out/`: ölçüm dosyaları (`kart-sureleri.csv`, `dayaniklilik.csv` ve ham JSON).

```
pip install -r requirements.txt
python3 -m akis.round round            # tek koşu: round, split veya full
python3 -m akis.export round           # görüntüleyici kaydı: round, split, full, shoe
python3 -m akis.robust cases 0 4       # zorlanmış koşullar, 4 işlemci
python3 -m akis.robust random 12 4     # rastgele koşullar
python3 -m akis.singulate              # tek kart ayırma tezgâhı
python3 -m akis.pace                   # 1000 rastgele elin zaman planı
python3 -m pytest -q tests
python3 -m akis.geo && python3 -m akis.summary
cd viewer && npm i && node build.mjs   # dist/AKIS-01.html
```

`akis/params.py` ölçüler ve varsayımlar, `net.py` kart yolları, `plan.py` zaman planı, `model.py` MuJoCo modeli, `sim.py` merdane çekişi, `round.py` oyun ve ölçümler.
