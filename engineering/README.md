# ASTRA F3 • pasif uç takım

`out/exports/ASTRA-EOAT/ASTRA.html` çevrimdışı inceleme raporudur. İlk görünüm yakın plan. Yüksüz iki ağız toplam 2,2 mm açıklıktan başlayıp 3,5 mm ileride teğet olarak buluşur. Sonraki 12,5 mm paraleldir. Hareketli iki pabuç ayrı pimlerde yaylara karşı açılır. `F3.step` yalnızca çeneyi, `ASTRA.step` açık süpürgeli tüm yerleşimi içerir. STEP duruşunda 0,30 mm kart vardır. `ASTRA-Blackjack.html` aynı hareketi masa üzerinde gösterir.

## Tekrar çalıştırma

Depo kökünden Python 3, NumPy, MuJoCo 4.1.0 ve gripper3d altındaki npm bağımlılıklarını kullan. Ana komutlar eski kamlı referans senaryosunu korur. Pasif dağıtım için aşağıdaki komutların tamamı gerekir. Tam turdan sonra aynı dosya adına kısmi tur yazma.

```sh
python -m unittest discover -s tests -v
for case in p35 draw2 p6 pHot pFast pSoft pSlow draw0 draw1 draw3
do
  python -m physics.flip_bench "$case" || exit 1
done
mkdir -p out/cad
python -m physics.passive_replay
```

[Üretici LVCM STEP](https://moticont.com/3D/STEP/LVCM/LVCM-038-038-01-solid.STEP) ve [CubeMars arşivinden](https://www.cubemars.com/data/cms/202602/ak60-6-v3-0-robotic-actuator-3d-drawing.zip) KV80 V3.0 STEP dosyaları kullanılır. Renishaw dosyalarını [CAD listesi](https://www.renishaw.com/en/optical-encoders-technical-drawings-and-cad-models--31031) üzerinden edin. Yeni bir revizyon geldiğinde katı sıralamasını ve montaj dönüşümlerini karşılaştır. Bu makinede dosyalar zaten mevcuttur. CadQuery 2.8.0 ve Python 3.12 kullanıldı.

```sh
mkdir -p out/oem
curl -fLsS https://www.renishaw.com/resourcecentre/en/download/cad-model-atom-dx-20-microm-30-mm-rcdm-disc--109932 -o out/oem/rcdm.step
curl -fLsS https://www.renishaw.com/resourcecentre/en/download/cad-model-atom-dx-20-microm-rtlf--109965 -o out/oem/rtlf--109965
out/engineering-work/cad/bin/python engineering/assembly.py out/cad out/engineering-work/motor.step "out/engineering-work/AK60-6 KV80 V3.0.STEP"
python engineering/report.py out/exports/ASTRA-EOAT
(cd gripper3d && npm run build && node build.mjs --passive)
(cd out/exports && zip -q ASTRA-EOAT.zip ASTRA-EOAT/*)
```

## Model sınırları

- MuJoCo modelinde iki pasif kızak ve iki yay eşdeğeri var. Kam aktüatörü XML ve komut listesinden çıkarılır. F3 parmaklarının iç eğrisi CAD'de dairesel yay, temas çözücüsünde aynı eğrinin 16 parçalı yaklaşımıdır. Videoda kart pozu, ölçüm dosyasında iki ayrı pabuç konumu saklanır.
- P35 turunda 19/19 devir teslim, 11/13 senaryo şartı sağlandı. 930 ms çevrim ve alttan beslemede 8/9 grup hedefe ulaşmadı. 6 ms emiş süresinde sonuç değişiyor. Basınç ve rijit temas parametreleri kalibre edilmedi. Basınç eşiği aşılırsa bağ bir sonraki adımda kopar. İlk hatadan sonraki sonuçlar bağımsız deneyler değildir.
- Ana masa oynatıcısı kartları, süpürge temas yüzeylerini, merdaneleri ve hareketli baskı tablasını fizik kaydından alır. Uç takım üzerindeki sabit donanım ve F3 grubu CAD görünümünden gelir. SCARA, kablolar, kayış, pim ve yaylar ayrıntılı fizik modelleri değildir. Hızlar fiziksel robot için onaylanmadı.
- Numune kart, yüzey STEP ve hortum şeması tek poz katı kesişim testine dahil edilmez. Kılavuz toleransı, motor mili bağlantıları, Z stroku, vakum hattı ve kart esnemesi ayrıca ölçülmeli. Maxon, Schmalz ve H2W parçaları üretici çizimlerinden oluşturulmuş yaklaşık dış modellerdir.
- Stok ve sipariş sonekleri doğrulanmadı. OEM kaynakları ve üretilen teslim paketleri yerel `out/` dizininde tutulur.
