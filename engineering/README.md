# ASTRA uç takım deneyleri

Bu çalışma ana dağıtım animasyonundan ayrı çalışır. Ana senaryoda sürücü seçilmediğinde önceki model korunur. `ASTRA.html` çevrimdışı görüntüleyici ve inceleme raporudur. `ASTRA.step` dijital ön montaj, `BOM.csv` üretici ve teklif listesidir. CSV dosyalarında `Deneyler` özet sonuçları, `Eksenler` nominal 19 dönüşü 1 ms aralıkla verir. `Sonuclar.json` tüm turları içerir. Çene kuvvetleri ve vakum talebi ölçüm yerine sayısal kestirimdir.

## Tekrar çalıştırma

Depo kökünden Python 3, NumPy, MuJoCo 4.1.0 ve gripper3d altındaki npm bağımlılıklarını kullan. Tam tur gereklidir. Kısmi deneme aynı kodun önceki çıktılarını değiştirir.

```sh
python -m unittest discover -s tests -v
for case in safe20 base6 base_hot base_lag base_seal base_slow safe_hot target_hot sync_trial sync limited
do
  python -m physics.flip_bench "$case" || exit 1
done
```

[Üretici LVCM STEP](https://moticont.com/3D/STEP/LVCM/LVCM-038-038-01-solid.STEP) ve [CubeMars arşivinden](https://www.cubemars.com/data/cms/202602/ak60-6-v3-0-robotic-actuator-3d-drawing.zip) KV80 V3.0 STEP dosyalarını ayrı edin. Kaynak yönleri ve merkezleri değişirse `assembly.py` içindeki dönüşümleri yenile. CadQuery 2.8.0 ve Python 3.12 kullanıldı.

```sh
python engineering/assembly.py out/cad /path/to/LVCM-038-038-01-solid.STEP "/path/to/AK60-6 KV80 V3.0.STEP"
python engineering/report.py out/EOAT
```

Rapor oluşturucu nominal 19 devir teslimi, doğru kart kimliği, ilk bırakma, 13 senaryo kontrolü, seçili akım sınırları, BOM eşlemesi ve statik katı kesişimleri için denetimler içerir. Ara dosyalar `out/` altındadır. Üretici CAD dosyaları depoya eklenmez.

## Model sınırları

- MuJoCo teması, komutla sürülen robot kolu ve kapak, eşdeğer elektrik döngüsü, doğrulanmamış bağ rijitliği ve sürtünme kullanılır. Emiş algısı süreye göre oluşur. Modellenen vakum sınırı aşılırsa bağ bir sonraki adımda kopar. İlk hatadan sonraki sonuçlar bağımsız deneyler değildir.
- Silindirin basınç dinamiği, kartın esnemesi, lokal gerilme, valf açma zamanı, gerçek Copley ayarları ve haberleşme ölçülmedi. Belgelenen hızları fiziksel robota doğrudan uygulama.
- CAD yerleşimindeki numune kart, motor kabukları ve hortum şeması katı kesişim testinde yoktur. Bu test tek duruşta yapılır. Gömülü mil, kılavuz, kam takibi, itici bağlantıları, Z stroku ve kablo güzergâhı detay tasarım ve hareket hacmi kontrolü gerektirir. Çevirme görünümünde kayıtlı Y, Z, açı ve açıklık üstünden kinematik canlandırma yapılır. Kart yönü ve merkezi ideal kabul edilir.
- Sipariş öncesi üretici çizimleri, konfigürasyon sonekleri, kontrolcü yazılımı, teklif numaraları, yük hesabı ve güvenli fiziksel tezgâh doğrulaması gerekir.
