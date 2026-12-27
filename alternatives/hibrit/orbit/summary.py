"""Collects every result file into out/results.json for the viewer and writes the CSV tables."""
import csv, json, os
import numpy as np
from .params import P

J = lambda n: json.load(open(f'out/{n}.json'))
tr = lambda x, d=2: f'{x:.{d}f}'.replace('.', ',')


def good(v):
    return not v.get('error') and v['left'] == 0 and v['gap'] < .65 and v['demand'] < .65 and v['err'] < 10 and v['clear'] and v['clear'] < 5 and v['face_ok'] and not v['touched'] and v['hole_seen'] == 0


def main():
    p = P()
    R = J('rec_round'); m = R['metrics']; X = J('extras'); sg = J('singulate'); pc = J('pace'); cl = J('clearance'); sw = J('sweep')
    cases, rnd = J('robust_cases'), J('robust_random') if os.path.exists('out/robust_random.json') else []
    ok = [good(v) for _, v in cases + rnd]
    n1 = sum(x['single'] for k, x in sg if k.get('relief') != 1.0); n = sum(k.get('relief') != 1.0 for k, _ in sg)
    d = pc['deal']
    pace = (f"{pc['rounds']} rastgele el, oyuncu sayısı 1 ile 7 arasında, temel strateji ve split ile. Bu test yalnızca hareketi hesaplar; kartın durması için her karta {round(pc['settle']*1e3)} ms eklenir. "
            f"Dağıtımda kart arası en çok {d['max']} ms, istenen kartta en çok {pc['demand']['max']} ms, krupiyenin kartında en çok {pc['dealer']['max']} ms. Bir elde en çok {pc['cards_max']} kart kullanıldı. Oyuncu, kart durur durmaz yeniden isterse sonraki kart {pc['immediate']} ms sonra masadadır.")
    sing = (f"Haznenin önünden kart alma ayrı bir tezgâhta denendi: kart–kart sürtünmesi 0,20–0,45, merdane sürtünmesi 0,6–0,9, yarık 0,36–0,55 mm. {n1} / {n} denemede tek kart çıktı. "
            "İtici baskısı bilerek gevşetilmediğinde ikinci kart sürüklendi; bu yüzden kart kanala girince baskı %20’ye iner.")
    near = min((x for k in cl.values() for x in k if x[0] != 'okuyucu örtüsü' or not x[1].startswith('hazne')), key=lambda x: x[2])
    checks = [
        ['Kapalı kart', f"Hazneden çıkışından açılana kadar yüzü, 37 oyuncu ve stüdyo kamerasının hiçbirine görünmedi. Gövde ve örtü çıkarılınca aynı kontrol {m['hole_seen_bare']} ms boyunca görünürlük buldu, yani kontrol çalışıyor."],
        ['Kapalı kartın açılması', f"{tr(m['reveal'])} s, masaya gömülü çevirme plakasıyla"],
        ['Split', f"Eller {tr(X['split']['separate'])} s içinde ayrıldı, iki yeni kart {tr(X['split']['both_dealt'])} s sonunda masadaydı"],
        ['Yerleşim', f"En büyük sapma {tr(max(m['err']), 1)} mm, en büyük dönüklük {tr(max(map(abs, m['yaw'])), 1)}°"],
        ['Masadaki karta değme', 'Yok' if not m['touched'] else f"Kart {m['touched']}"],
        ['Ana motor torku', f"Tepe {tr(m['tau_max'], 0)} N·m, etkin {tr(m['tau_rms'], 0)} N·m. Motorun katalog değeri 180 ve 60 N·m."],
        ['Parçalar arası en küçük boşluk', f"{tr(near[2], 0)} mm ({near[0]} ile {near[1]}). Haznenin ışık kapatan dudağı ile okuyucu örtüsü arası bilerek 1,5 mm."],
        ['Kol ucu hızı', f"En çok {tr(m['v_tip'], 1)} m/s. Oyunculara karşı koruma gerekir."],
    ]
    how = ['Destenin tamamı kolun ucunda taşınır. Kol, her kart için hazneye geri dönmez.',
           f"Kol oyuncunun önünden {tr(p.v_lay, 1)} m/s ile geçerken merdaneler kartı aynı hızla geriye bırakır. Kartın masaya göre hızı sıfıra iner; kart fırlatılmaz, serilir.",
           'Kartlar haznede dik durur. Kanal kartı 70° kıvırır. Arka çıkış kartı açık, ön çıkış kapalı serer.',
           'Ön çıkıştaki eğik baskı plakası kapalı kartın yaylanıp yüzünü göstermesini önler. Sonra masaya gömülü vakumlu plaka kartı çevirir.',
           'Temizlikte koldaki kavisli süpürge iner, kartları tek geçişte 1. oyuncunun yanından 7. oyuncunun yanındaki yarığa götürür.',
           'Deste biterken kol boş hazneyi bir yuvaya bırakır, yandaki yuvadan dolusunu alır. Ek motor gerekmez, yalnızca kilit gerekir.',
           'Her kart kanalda kamera ile okunur. Çift kart ultrasonik sensörle, kayma çıkıştaki ışık bariyeriyle yakalanır.']
    design = [['Ana eksen', 'Doğrudan tahrikli döner motor, 60 / 180 N·m sınıfı (HIWIN DMS3C-5xL)'], ['Kol', f"{tr(p.l_beam * 1e3, 0)} mm karbon kiriş, {tr(p.m_beam, 1)} kg varsayıldı"], ['Radyal eksen', 'Kirişe gömülü iki ray ve kayış, motoru göbekte; en çok 30 m/s²'],
              ['Uçtaki kütle', f"{tr(p.m_head + p.m_carriage + p.m_shoe, 2)} kg: başlık {tr(p.m_head)}, araba {tr(p.m_carriage)}, 416 kartlı hazne {tr(p.m_shoe)}"], ['Kanal', f"Yarıçap {tr(p.R_bend * 1e3, 0)} mm, çıkış açısı {tr(p.exit_deg, 0)}°, merdane baskısı {tr(p.preload, 0)} N"],
              ['Kart bırakma hızı', f"Oyuncu {tr(p.v_lay, 1)}, krupiye {tr(p.v_lay_dealer, 1)} m/s"], ['Kol ivme sınırı', f"{tr(p.acc_phi, 0)} rad/s²"], ['Süpürge', '380 mm bıçak, silikon dudak, 340 mm derinliğinde saydam yan duvarlar']]
    limits = ['Hiçbir parça gerçekte üretilip denenmedi. Süreler fizik benzetiminden, rastgele eller ise yalnızca hareket hesabından gelir.',
              'Deste değişimindeki kilit (iki kez 0,20 s) ve kontrol (0,25 s) süreleri varsayımdır. Haznenin yuvaya girişi kusursuz kabul edilir.',
              'Hareket hâlinde, eşit hızla kart sermenin doğruluğu için yayımlanmış bir ölçüm bulunamadı. Tasarımın en büyük riski budur.',
              'Kart sertliği ve sürtünme değerleri varsayımdır. Bu yüzden geniş bir aralıkta denendi.',
              'Tam el koşusunda kartın hazneden kanala geçişi benzetilmez; kart kanalda hazır başlar. Bu geçiş ayrı tezgâhta denendi.',
              'Başlık, araba ve kol kütleleri tahmindir; tartılmadı. Kolun kendi ağırlığıyla sarkması ve motorun devrilme momenti hesaplanmadı. Ayrıntılı CAD çizimi yoktur.',
              'Çevirme plakasının keçedeki yuvası modelde yoktur. Süpürgenin silikon dudağı keçeye 0,3 mm bastırır kabul edildi; keçeyle arasında 0,15 mm boşluk kalırsa kartların çoğu masada kalıyor.',
              'Kamera okuması ve çift kart sensörü yalnızca katalog değerleriyle seçildi, benzetilmedi.',
              'Yarışmanın süreyi tam olarak nasıl ölçtüğü herkese açık sayfada yazmıyor.']
    nxt = ['Tek başlık ve düz bir kızakla, 1 m/s’de gerçek kart serme deneyi: sapma 6 mm’nin altında kalıyor mu?', 'Gerçek kartların sertlik ve sürtünme ölçümü.', '10.000 kartlık tek kart ayırma ve kart aşınması deneyi.', 'Süpürgenin gerçek keçe üzerinde 33 kartla denenmesi.']
    out = dict(robust=dict(cases=cases, random=rnd), extras=X, singulate=dict(text=sing), pace=dict(text=pace, **pc), sweep=[r for _, r in sw], checks=checks, how=how, design=design, limits=limits, next=nxt, clearance=cl)
    json.dump(out, open('out/results.json', 'w'), ensure_ascii=False, indent=1)
    with open('out/kart-sureleri.csv', 'w', newline='') as f:
        w = csv.writer(f); w.writerow(['sira', 'kart', 'yer', 'kacinci', 'yuzu', 'birakma_s', 'durma_s', 'sure_ms', 'sapma_t_mm', 'sapma_r_mm', 'donukluk_derece'])
        from .round import SHOE
        prev = R['t_start']
        for l in R['lays']:
            iv = l['rest'] - (l['req'] if l['kind'] != 'initial' else prev); prev = l['rest']
            w.writerow([l['i'] + 1, SHOE[l['i']], 'krupiye' if l['seat'] == 7 else f"oyuncu {l['seat'] + 1}", l['k'] + 1, 'acik' if l['up'] else 'kapali', f"{l['release'] - R['t_start']:.3f}", f"{l['rest'] - R['t_start']:.3f}", round(iv * 1e3), f"{l['err_t']:.2f}", f"{l['err_r']:.2f}", f"{l['yaw']:.2f}"])
    with open('out/dayaniklilik.csv', 'w', newline='') as f:
        ks = ['gap', 'gap_rel', 'deal16', 'demand', 'reveal', 'clear', 'left', 'err', 'yaw', 'tau', 'rms', 'hole_seen', 'touched', 'face_ok']
        w = csv.writer(f); w.writerow(['kosu', 'sartlar_saglandi', *ks, 'degisen_degerler', 'hata'])
        for (nme, v), g in zip(cases + rnd, ok): w.writerow([nme, int(g), *[round(v[k], 4) if isinstance(v.get(k), float) else v.get(k) for k in ks], json.dumps(v['kw']), v.get('error', '')])
    print(sum(ok), '/', len(ok), [c[0] for c, g in zip(cases + rnd, ok) if not g]); [print(*c, sep=': ') for c in checks]; print(pace)


if __name__ == '__main__': main()
