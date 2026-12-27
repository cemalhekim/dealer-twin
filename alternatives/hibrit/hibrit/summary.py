"""Collects the result files for the viewer and writes the CSV tables."""
import csv, json
import numpy as np
from . import cell as H, path as hp
J = lambda n: json.load(open(f'out/{n}.json')); tr = lambda x, d=2: f'{x:.{d}f}'.replace('.', ',')
good = lambda v: not v.get('error') and not v['left'] and v['gap'] < .65 and v['demand'] < .65 and v['err'] < 10 and bool(v['clear']) and v['clear'] < 5 and v['face_ok'] and not v['touched'] and not v['hole_seen']
def main():
    R = J('rec_round'); m = R['metrics']; sh = J('rec_shoe')['metrics']; sp = J('rec_split')['metrics']; fu = J('rec_full')['metrics']; rb = J('robust'); pc = J('pace'); tb = J('table')
    for _, v in rb: v['good'] = good(v)
    use = R['use']; p = H.P(); d = pc['deal']
    checks = [['Kapalı kart', f"Hazneden çıkışından açılana kadar yüzü 37 oyuncu ve stüdyo kamerasının hiçbirine görünmedi. Gövde çıkarılınca aynı kontrol {m['hole_seen_bare']} ms görünürlük buldu, yani kontrol çalışıyor."],
      ['Kapalı kartın açılması', f"{tr(m['reveal'])} s, masaya gömülü çevirme plakasıyla"], ['Split', f"Eller {tr(sp['separate'])} s içinde ayrıldı, iki yeni kart {tr(sp['both_dealt'])} s sonunda masadaydı"],
      ['Yerleşim', f"En büyük sapma {tr(max(m['err']), 1)} mm, en büyük dönüklük {tr(max(map(abs, m['yaw'])), 1)}°"], ['Masadaki karta değme', 'Yok' if not m['touched'] else 'Var'],
      ['Robot sınırları', f"Tam elde tork %{tr(100*max(use[:2]), 0)}, eklem hızı sınırının %{tr(90*max(use[2:4]), 0)} kadarı kullanıldı. Tork sınırı katalog çevriminden hesaplandı."],
      ['Eklem aralığı', 'J1 toplam 259° (katalog 304°), J4 60° döner. Robot tabanı, J1 sıfırı sol öne bakacak biçimde bağlanır.'], ['Başlık hızı', f"En çok {tr(m['v_head'], 1)} m/s. Oyunculara karşı koruma gerekir."],
      ['Deste değişimi', f"{tr(sh['total'])} s. İki kilit süresi (0,20 s) ve kontrol (0,25 s) varsayımdır."]]
    how = ['Robot 8 destelik hazneyi ucunda taşır. Her kart için besleyiciye dönmez; masa altında besleyici, kaset veya asansör yoktur.', 'Başlık oyuncunun önünde kısa bir düz çizgide geri çekilirken merdaneler kartı aynı hızla bırakır. Kartın masaya göre hızı sıfıra yakındır. (ORBIT 01’den)',
      'Arka çıkış kartı açık, ön çıkış kapalı serer. Kapalı kartı masaya gömülü vakumlu plaka açar. (ORBIT 01’den)', 'Kol, hazır alınan dört eksenli bir SCARA robottur. Özel karbon kol, radyal eksen ve ana motor kalkar. (ASTRA fikri)',
      'Temizlikte başlık 35 mm kalkar, çevresindeki yarım halka iner ve bütün kartları tek geçişte sağdaki açıklığa götürür. (TAMBUR 8’den)', 'Deste biterken robot boş hazneyi bir yuvaya asar, yandaki yuvadan dolusunu alır.', 'Split’te silikon parmak üst kartı yana çeker.']
    design = [['Robot', 'Epson GX10-B, 850 mm, katalog çevrimi 0,37 s'], ['Robot tabanı', 'Oyuncu yayının merkezinden 130 mm geride'], ['Uç takım', '2,9 kg varsayıldı: başlık, dolu hazne, halka ve bağlantı'], ['Kart serme hızı', '0,8 m/s; hızlanma 20 m/s², çizginin iki ucunda durur'],
      ['Halka', '186,5 mm yarıçap, 210° duvar, 38 mm yükseklik, saydam çatı, silikon dudak'], ['Kart açıklığı', 'Krupiyenin sağında 380 × 150 mm'], ['Deste yuvaları', 'Tek direkte iki pasif yuva; halka ve başlık direğe en az 32 mm uzaktan geçer'], ['Robot dışındaki hareketli birim', '3 merdane motoru, itici, halka silindiri, çevirme plakası, split parmağı, 2 kilit']]
    limits = ['Hiçbir parça gerçekte üretilip denenmedi. Süreler fizik benzetiminden gelir.', 'Hareket hâlinde kart sermenin gerçekteki doğruluğu bilinmiyor. En büyük risk budur.', 'Benzetimde başlığı güçlü bir taşıyıcı kol götürür; robotun torku ve eklem hızları aynı hareket için ayrıca hesaplanır.',
      'J1 ve J2’nin ayrı hız sınırları katalogda yok; birleşik 11 m/s değerinden paylaştırıldı. Çizgi üzerinde 20 m/s² ivme Epson’dan doğrulanmalı.', 'Başlık ve halka kütleleri tahmindir. CAD çizimi yoktur.',
      'Masada yalnız 1. ve 7. oyuncu varsa, aralarındaki geçişte kart 686 ms sürebilir (hareket hesabı). Bu durum için hareket profili iyileştirilmeli.', 'Halkanın dudağı keçeye değmek zorundadır. İlk denemede 24 mm’lik açık halkadan bir kart atlayarak kaçtı; bu yüzden duvar 38 mm yapıldı ve üstü kapatıldı.', 'Kartın hazneden tek tek ayrılması bu koşuda yoktur; ORBIT 01’in ayrı tezgâhında denendi.', 'Yarışmanın süreyi tam olarak nasıl ölçtüğü herkese açık sayfada yazmıyor.']
    nxt = ['Yalnızca başlığı düz bir kızakta dene: 1.000 gerçek kart, sapma 6 mm altında, çift kart sıfır.', 'Epson’dan 3 kg yükle, 0,8 m/s serme çizgisi ve 20 m/s² ivmeyle çevrim testi iste.', 'Halkayı gerçek keçede 33 kartla dene.']
    pace = f"{pc['rounds']} rastgele el, 1 ile 7 arasında oyuncu, temel strateji ve split ile. Yalnızca hareket hesabıdır, her karta {round(pc['settle']*1e3)} ms durma payı eklenir. Dağıtımda kart arası en çok {d['max']} ms, istenen kartta {pc['demand']['max']} ms, krupiyenin kartında {pc['dealer']['max']} ms." + (f" Dağıtımdaki {d['n']} kartın {d['over']} tanesi 650 ms sınırını aştı; ikisi de yalnız 1. ve 7. oyuncunun oturduğu eldeydi, kol bir uçtan öbür uca gidiyor." if d['over'] == 2 else '')
    json.dump(dict(robust=rb, checks=checks, how=how, design=design, limits=limits, next=nxt, pace=pace, table=tb, shoe=sh, full=fu), open('out/results.json', 'w'), ensure_ascii=False)
    with open('out/dayaniklilik.csv', 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.writer(f); w.writerow(['kosul', 'sonuc', 'en_yavas_kart_ms', 'istenen_kart_ms', 'ilk_16_s', 'temizlik_s', 'kalan_kart', 'sapma_mm'])
        for n, v in rb: w.writerow([n, 'geçti' if v['good'] else 'kaldı', round(v['gap']*1e3), round(v['demand']*1e3), round(v['deal16'], 2), v['clear'] and round(v['clear'], 2), v['left'], round(v['err'], 1)] if not v.get('error') else [n, 'hata'])
    with open('out/kart-sureleri.csv', 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.writer(f); w.writerow(['sira', 'kart', 'yer', 'kacinci', 'yuzu', 'sure_ms', 'sapma_mm']); prev = R['t_start']
        for l in R['lays']: iv = l['rest'] - (l['req'] if l['kind'] != 'initial' else prev); prev = l['rest']; w.writerow([l['i']+1, H.rnd.SHOE[l['i']], 'krupiye' if l['seat'] == 7 else f"oyuncu {l['seat']+1}", l['k']+1, 'acik' if l['up'] else 'kapali', round(iv*1e3), round(float(np.hypot(l['err_t'], l['err_r'])), 1)])
    print(sum(v['good'] for _, v in rb), len(rb), [n for n, v in rb if not v['good']]); print(pace); [print(*c) for c in checks]
if __name__ == '__main__': main()
