"""Writes rapor.md from the result files."""
import json
J = lambda n: json.load(open(f'out/{n}.json')); tr = lambda x, d=2: f'{x:.{d}f}'.replace('.', ',')


def main():
    R = J('rec_round'); m = R['metrics']; X = J('results'); F = J('rec_full')['metrics']; S = J('rec_shoe')['metrics']; pc = X['pace_raw']
    worst = max([m['first'], *m['gaps'], *m['demand']]) * 1e3; runs = X['robust']['cases'] + X['robust']['random']; ok = sum(v['ok'] for _, v in runs); C = dict(X['robust']['cases'])
    def why(n, v):
        if v['error']: return f'- {n}: benzetim hata verdi.'
        w = []
        if max(v['gap'], v['demand']) >= .65: w.append(f"en yavaş kart {max(v['gap'], v['demand'])*1e3:.0f} ms")
        if v['left']: w.append(f"{v['left']} kart masada kaldı")
        if v['err'] >= 6: w.append(f"bir kart yerinden {tr(v['err'], 0)} mm saptı")
        if v['touched']: w.append('ped masadaki bir karta değdi')
        if not v['faces']: w.append('bir kartın yüzü yanlış kaldı')
        if v['seen_ms']: w.append(f"kapalı bir kart {v['seen_ms']} ms göründü")
        return f"- {n}: {', '.join(w)}."
    bad = '\n'.join(why(n, v) for n, v in runs if not v['ok']); li = lambda a: '\n'.join('- ' + x for x in a); lip = [c for c in X['clear'] if 'dudak' in c['note']]
    open('rapor.md', 'w').write(f"""# TAMBUR 8: sekiz kart taşıyan SCARA krupiye

TAMBUR 8, yarışmanın üç süre şartını fizik benzetiminde sağlıyor. İlk 16 kartı önceki tasarımlardan belirgin biçimde hızlı dağıtıyor. Hiçbir parça henüz gerçekte denenmedi.

| Şart | Sınır | TAMBUR 8 | ORBIT 01 | ASTRA 04-S |
|---|---|---|---|---|
| Kart dağıtma, en yavaş kart | 650 ms | **{worst:.0f} ms** | 524 ms | 530 ms |
| Deste değişimi | 30 s | **{tr(S['total'])} s** | 2,32 s | ölçülmedi |
| Masa temizliği, 19 kart | 5 s | **{tr(m['clear'])} s** | 2,58 s | 4,74 s |
| Masa temizliği, 33 kart | 5 s | **{tr(F['time'])} s** | 4,27 s | ölçülmedi |
| İlk 16 kart | – | **{tr(m['deal16'])} s** | 4,93 s | 7,43 s |

Diğer iki tasarımın değerleri kendi raporlarındandır. Modellerin fizik ayrıntısı farklı olduğu için karşılaştırma yaklaşıktır. TAMBUR 8’in deste değişimi süresine masadaki kartların toplanması, 0,50 s kontrol ve ilk kartın konması da dahildir.

**Süre nasıl ölçüldü.** İlk 16 kartta, bir önceki kartın durmasından bu kartın durmasına ve pedin bırakmasına kadar. Sonradan istenen kartlarda, istekten kartın durmasına kadar. Yarışmanın resmi ölçüm tanımı herkese açık sayfada yazmıyor; bu tanım bir varsayımdır.

## Önceki çözümden farkı

ASTRA 04’te SCARA robot her kart için besleyiciye geri döner. TAMBUR 8’de aynı sınıf robotun ucunda sekiz vakum pedli bir tambur vardır. Robot sekiz kartı bir seferde alır, sonra oyuncudan oyuncuya kısa adımlarla ilerler. Bu yüzden kartlar arası sürenin çoğu {min(m['gaps'])*1e3:.0f}–{sorted(m['gaps'])[-2]*1e3:.0f} ms olur; yalnızca besleyiciye uğranan tek aralık {max(m['gaps'])*1e3:.0f} ms sürer.

## Nasıl çalışıyor

{li(X['how'])}

## Testler

**Tam el.** 19 kartlık el, baştan sona kesintisiz tek bir fizik koşusudur: torku sınırlı eklemler, esneyen kol, bükülen kartlar ve gerçek temas. En büyük yerleşim sapması {tr(max(m['err']), 1)} mm. Tambur masadaki hiçbir karta değmedi.

**Zorlanmış koşullar.** {ok} / {len(runs)} tam el koşusu bütün şartları sağladı. Robot torku, kol esnekliği, kart sertliği ve kıvrıklığı, sürtünme, keçe yüksekliği ve vakum gecikmesi değiştirildi. Sağlamayanlar:

{bad or '- Yok.'}

Kıvrık kart (kenarda yaklaşık 0,8 mm) en zayıf noktadır: Rastgele 16’da ped kalkarken kart yaylanıp yerinden fırladı. Pedin yeni kartı bastırırken alttaki karta kuvvet iletmesi değme sayılmadı; kart yine de ölçülen örneklerde en çok 1,7 mm kaydı. Çok pürüzlü keçede süpürge 1,2 yerine 1,0 m/s ile çalıştırılınca kart kalmadı ve toplama 2,82 s sürdü.

**Kart toplama.** 17, 33 ve 40 kart tek geçişte, {tr(max(c['time'] or 0 for c in X['clear']))} s içinde toplandı. Süpürgenin dudağı keçeden {', '.join(tr(x, 2) for x in (.15, .25, .35))} mm yukarıda kalınca 25 karttan {', '.join(str(c['left']) for c in lip)} tanesi masada kaldı. Dudağın keçeye değmesi şarttır.

**Rastgele eller.** {' '.join(X['pace'])}

**Kapalı kartlar.** {X['checks'][0][1]}

**Split.** {X['checks'][2][1]}.

**Tek kart ayırma.** {X['singulate']}

**Eklemler.** Tork, katalogdaki 0,30 s çevrimin gerektirdiği tepe değerin en çok %{max(m['tau1'], m['tau2'])*100:.0f}’u; etkin tork %{max(m['rms1'], m['rms2'])*100:.0f}. Eklem hızları katalog sınırının en çok %{max(m['v1'], m['v2'], m['v4'])*100:.0f}’ı.

## Testler sırasında çıkan sorunlar

Bunlar tasarım değiştirilerek giderildi:

- Vakum 10 ms geç bıraktığında tambur kartı sürüklüyor ve kart 23 mm kayıyordu. Ped artık kartın üstünde 15 ms daha bekliyor. En yavaş kart bu yüzden 536 ms’den {worst:.0f} ms’ye çıktı.
- Kapalı kartı çeviren kaset dönerken masanın üstüne çıkıyor ve tambura çarpabilirdi. Kaset artık dönerken 26 mm alçalıyor.
- Dört oyunculu ellerde besleyiciye kötü bir anda uğranıyor ve bir kart 704 ms sürüyordu. Tambur artık her zaman krupiyenin ilk kartından hemen sonra doluyor.
- Bekleyen kartlar kapak açılırken kameralara görünüyordu. Açıklık küçültüldü, tamburun kenarı büyütüldü.

## Gerçekte bu hızlara çıkabilir mi?

Hesaba göre evet, ama robot satıcısından doğrulanması gerekir. Robotun sınırları katalogdaki 2 kg’lık 0,30 s çevrimden hesaplandı ve planlayıcı bunun üstüne çıkmıyor. Tambur, 1,95 kg ile bu yükün içinde kalacak şekilde varsayıldı; J4 ataleti 0,028 kg·m² ile katalog sınırı olan 0,1’in altındadır. Kol torkun ve ivmenin yalnızca %60’ını verebilse en yavaş kart {C['Robot torku ve ivmesi %60']['gap']*1e3:.0f} ms, %50’sini verebilse {C['Robot torku ve ivmesi %50']['gap']*1e3:.0f} ms olur. Pedlerin hızı (0,5 m/s) seçilen silindirin katalogdaki en yüksek hızıdır. Tambur 4 m/s’nin üstüne çıktığı için oyuncularla arasında koruma gerekir.

**Bu çalışmanın kanıtlamadıkları**

{li(X['limits'])}

**İlk yapılacak deneyler**

{li(X['next'])}

## Dosyalar

- `TAMBUR-8.html`: 3B görüntüleyici. Dört kayıt içerir: tam el, deste değişimi, split ve 33 kart toplama.
- `parca-listesi.csv`: parçalar, katalogdan okunan değerler ve varsayımlar. Fiyat araştırılmadı.
- `kart-sureleri.csv`, `dayaniklilik.csv`: ölçümlerin tamamı.
- `tambur-8-kaynak.zip`: benzetim ve görüntüleyici kodu.
""")


if __name__ == '__main__': main()
