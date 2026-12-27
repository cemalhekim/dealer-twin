# Model A: Birleşik 01

İki son seçenekten A. Diğer seçenek: [Model B (hazne robotun ucunda)](https://github.com/caner1396/dealer-twin-astra-04/tree/model-b/alternatives/model-b).

ASTRA 04-S'nin vantuzlu dağıtımı, Hibrit 03'ün süpürme ve istiflemesi, kart kaynağı ARRISE'ın vereceği kart makinesi. Robot Stäubli TS2-80. Yalnız simülasyon ve hareket hesabı.

`dist/BIRLESIK-01.html` tek dosyadır, internet gerekmez.

| Ölçüm | Sonuç | Kaynak |
|---|---:|---|
| En yavaş kart, 7 oyuncu / 127 düzen | 603 / 623 ms | hareket hesabı, 1,6 kg uç, tahmini torkun %72'si |
| İlk 16 kart | 8,39 s | hareket hesabı |
| Masa boş, 19 / 33 kart | 2,30 / 2,41 s | MuJoCo; robot süpürme başında bekler, 19 kartta halkanın 120 ms inişi eklendi |
| Tek deste, 19 / 33 kart | 26,52 / 42,72 s | istifleme hareket planı |
| Ters düşen kart, 5 koşu | 0 | MuJoCo, 16 mm tepsi |
| Çevirme kaseti | 60 / 60 | MuJoCo, iki başlangıç yönü |
| Tambur / oluk ile düzgün deste | 0 / 36 | MuJoCo, sert kart; oluklarda birkaç kart sayısal olarak model dışına çıktı |

Makine varsayımı: kart çekildikten sonra sıradaki kart en geç 400 ms içinde ağızda. Boyut (300 × 150 × 200 mm) yalnız yer tutucudur.

## Yeniden çalıştırma (depo kökünden)

```sh
pip install mujoco==4.1.0 numpy shapely numba
export PYTHONPATH="$PWD/alternatives/hibrit"; S=alternatives/birlesik/sim
python $S/sweep.py round; python $S/sweep.py full; for s in 1 2 3; do python $S/sweep.py full $s; done
python $S/tumble.py; python $S/kaset.py; python $S/yer.py; python $S/yer2.py; python $S/scan.py
python $S/compose.py; python $S/aciklik.py
cd alternatives/birlesik/viewer && npm ci && node build.mjs
```

Açık konular: makinenin modeli ve kartın sürtünmeyle çekilmesi, destenin makineye dönüşü, split, tek kart alma ve kamera, uç kütlesinin tartılması.
