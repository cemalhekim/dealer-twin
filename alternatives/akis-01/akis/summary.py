"""Collects every result file into out/results.json for the viewer and writes the CSV tables."""
import csv, json, os
from .params import P
from . import net

J = lambda n: json.load(open(f'out/{n}.json'))
tr = lambda x, d=2: f'{x:.{d}f}'.replace('.', ',')


def motor(p=P()):
    """Largest torque of a zone motor: 5 nips with 2 shafts and 4 wheels each, plus the rotor (44 g cm2), at the wheel."""
    J_nip = 2 * .5 * .015 * .0025 ** 2 + 4 * .5 * .0025 * .008 ** 2; a = p.acc_motor / .008; return dict(J=5 * J_nip + 4.4e-6, T=(5 * J_nip + 4.4e-6) * a * 1.3, rpm=p.v_line / .008 * 60 / 6.2832)


def main():
    p = P(); R, S, F, H = J('rec_round'), J('rec_split'), J('rec_full'), J('rec_shoe'); m = R['metrics']; sg = J('singulate'); pc = J('pace'); sh = J('shoe'); mt = motor()
    cases, rnd = J('robust_cases'), J('robust_random') if os.path.exists('out/robust_random.json') else []; ok = [v.get('ok') for _, v in cases + rnd]
    d = pc['deal']; h = H['metrics']
    pace = (f"{pc['rounds']} rastgele el, oyuncu sayısı 1 ile 7 arasında, temel strateji ve split ile. Bu test yalnızca zaman planını hesaplar, fizik içermez. "
            f"Dağıtımda kart arası en çok {d['max']} ms, istenen kartta en çok {pc['demand']['max']} ms, krupiyenin kartında en çok {pc['dealer']['max']} ms, temizlik en çok {tr(pc['clear']['max'] / 1e3)} s. Bir elde en çok {pc['cards_max']} kart kullanıldı.")
    n1 = sum(x['single'] for _, x in sg); t = [x['t18'] for _, x in sg]
    sing = (f"Destenin altından kart alma ayrı bir tezgâhta denendi: kart–kart sürtünmesi 0,20–0,45, merdane sürtünmesi 0,6–0,9, yarık 0,36–0,55 mm, dolu ve bitmek üzere olan deste. {n1} / {len(sg)} denemede tek kart çıktı. "
            f"İlk 18 mm {tr(min(t), 0)}–{tr(max(t), 0)} ms sürdü; tam el koşusundaki plan bu iş için yaklaşık 22 ms ayırır, yani en kötü durumda kart yaklaşık {tr(max(t) - 22, 0)} ms geç çıkar. Merdane yarım ay biçimlidir: kart kanala girince düz yüzü döner. Tam silindir ile denendiğinde ağır destede ikinci kart sürüklendi.")
    shoe = (f"İki deste gözü aynı kızaktadır. Kızak {tr(h['t_still'])} s içinde durur, kart yığını içinde en çok {tr(max(v['shear'] for v in sh.values()), 1)} mm kayar, en büyük itme kuvveti {tr(max(v['F'] for v in sh.values()), 0)} N olur. "
            f"{len(sh)} koşulda denendi: kaygan ve pürüzlü kartlar, yarım deste, zayıf motor, bol göz. Son karttan yeni ilk kartın masada durmasına kadar {tr(h['total'])} s geçer. Boşalan göz, oyun sürerken elle doldurulur.")
    checks = [
        ['Kapalı kart', f"Açılana kadar yüzü, 37 oyuncu ve stüdyo kamerasının hiçbirine görünmedi. Kısa siperlikle ve çok sert kartla (E = 6,6 GPa) yapılan ilk denemede aynı kontrol 8 ms görünürlük buldu; bunun üzerine krupiye çıkışına kartın burnunu alçakta tutan bir baskı plakası eklendi."],
        ['Kapalı kartın açılması', f"{tr(m['reveal'])} s: kart masanın altına iner, halkada ters döner, açık çıkar"],
        ['Split', ' ve '.join(tr(x) for x in S['metrics']['split']) + ' s içinde ikinci kart ayrı ele geçti; bir elde iki split denendi, 20 kart'],
        ['Yerleşim', f"En büyük sapma {tr(max(m['err_x'], m['err_y']), 1)} mm, en büyük dönüklük {tr(m['yaw'], 1)}°"],
        ['Kart sırası', 'Kutudaki sıra, planlanan toplama sırasının aynısı (19, 20 ve 33 kartta)' if all(x['metrics']['order_ok'] for x in (R, S, F)) else 'Sıra bozuldu'],
        ['Bölge motoru', f"Hesap: tepe {tr(mt['T'])} N·m, {tr(mt['rpm'], 0)} dev/dk. Seçilen motor sınıfının sürekli momenti 0,21 N·m, durma momenti 1,85 N·m."],
        ['Kart hızı', f"En çok {tr(p.v_line, 1)} m/s. Banknot ayırma makineleri 11 m/s’ye çıkar."]]
    how = ['Robot yoktur. Masanın kendisi makinedir: kartlar keçenin altındaki 2 mm’lik kanallarda, motorlu merdaneler arasında gider.',
           'Deste masanın arkasında yatık durur. En alttaki kart çekilir, okunur ve ana hatta girer.',
           'Ana hat üç sırayı keser: oyuncu elleri, split elleri, krupiye. Kavşakta merdaneler değişir, kart 90° yön değiştirir ama kendisi dönmez.',
           'Oyuncunun önünde bir klape kartı kısa bir rampaya yönlendirir. Kart 8° eğimle yarıktan çıkar ve keçeyle aynı düzlemdeki küçük bir banda oturur. Bant 20 mm ilerler, sonraki kart üstüne gelir.',
           'Krupiyenin kapalı kartı masa altındaki halkadan geçer ve ters çıkar. Açılırken aynı halkadan bir kez daha geçer.',
           'Temizlikte bantlar geri döner. Kartlar en yenisinden başlayarak tek tek içeri çekilir, yeniden okunur ve sırası bilinerek kutuya düşer.',
           'Aynı anda birkaç kart yoldadır. Bu yüzden ilk 16 kart, tek kolun dağıttığı tasarımlardan kısa sürer.',
           'Deste biterken iki gözlü kızak yana kayar ve dolu göz çıkışın üstüne gelir.']
    nz = len({w['zone'] for w in net.wheels(p)})
    design = [['Modül', '15 eş çıkış: 7 oyuncu, 7 split, 1 krupiye'], ['Bölge', f'{nz} bağımsız motorlu merdane bölgesi, {len(net.wheels(p)) + 15} merdane çifti'], ['Hız', f"Düz hat {tr(p.v_line, 1)}, rampa {tr(p.v_ramp, 1)}, halka {tr(p.v_loop, 1)} m/s; ivme {tr(p.acc, 0)} m/s²"],
              ['Kanal', f"Aralık {tr(2 * p.gap * 1e3, 1)} mm, halkada {tr(2 * p.gap_loop * 1e3, 1)} mm; en küçük yarıçap {tr(p.R * 1e3, 0)} mm"], ['Çıkış', f"{tr(p.exit_deg, 0)}° eğim, merdane baskısı {tr(p.preload, 0)} N, siperlik yüksekliği 15 mm"], ['Bant', f"Kart başına {tr(p.index * 1e3, 0)} mm, el başına en çok 8 kart"],
              ['Klape', f"{tr(p.t_gate * 1e3, 0)} ms içinde yön değiştirir; 20 ms’lik klape de denendi"], ['Masa altı derinliği', '275 mm (halka 170 mm, atık kutusu 200 mm)'], ['Koltuk aralığı', '240 mm, düz sıra']]
    limits = ['Hiçbir parça gerçekte üretilip denenmedi. Süreler fizik benzetiminden, rastgele eller yalnızca zaman planından gelir.',
              'Koltuklar düz bir sıradadır, yay üzerinde değildir. Bütün kartlar birbirine paralel durur. Yaylı bir masa için sıraların açılı parçalara bölünmesi gerekir.',
              'Merdane–kart teması düz kanalda bir lastik sürtünme modelidir, çıkışta bu model ile gerçek temasın karışımıdır. Kavrama değerleri varsayımdır.',
              'Klape ve kavşak benzetimde aç–kapa olarak değişir; hareket ederken karta çarpması hesaplanmaz.',
              'Deste sırası, tam el koşusunda kart kanalda hazır başlar. Desteden ayırma ayrı tezgâhta denendi.',
              'Koltuk başına bir split vardır. Bir elde 8 karttan fazlası sığmaz.',
              'Benzetimde kartlar yeni ve düzdür. Kıvrılmış, nemli veya köşesi bükük kart denenmedi. Sıkışma en olası arızadır; bu yüzden üst keçe panelleri ve kanal kapakları elle açılır olmalıdır.',
              'Kamera okuması, çift kart sensörü ve gürültü benzetilmedi.',
              'Çok sayıda motor ve klape vardır. Tek robottan daha çok parça demektir, ama modüller aynıdır ve yedekle değişir. Fiyat toplamı çıkarılmadı.',
              'Yarışmanın süreyi tam olarak nasıl ölçtüğü herkese açık sayfada yazmıyor.']
    nxt = ['Tek bir çıkış modülü: rampa, klape, yarık ve bant ile 10.000 gerçek kart.', 'Kartın 3,8 m/s’de 90° kavşaktan geçmesi: kayma ve kart kenarı aşınması.', 'Kapalı kartın halkadan geçişi, yıpranmış kartlarla.', 'Altı karta kadar yığından en yenisini geri çekme deneyi.']
    bad = [c[0] for c, g in zip(cases + rnd, ok) if not g]; fail = os.path.exists('out/failtext.txt') and open('out/failtext.txt').read().strip() or ''
    json.dump(dict(robust=dict(cases=cases, random=rnd), singulate=dict(text=sing), pace=dict(text=pace, **pc), shoetext=shoe, checks=checks, how=how, design=design, limits=limits, next=nxt, failtext=fail), open('out/results.json', 'w'), ensure_ascii=False, indent=1)
    with open('out/kart-sureleri.csv', 'w', newline='') as f:
        w = csv.writer(f); w.writerow(['kosu', 'sira', 'kart', 'yer', 'kacinci', 'yuzu', 'tur', 'durma_s', 'sure_ms', 'sapma_x_mm', 'sapma_y_mm', 'donukluk_derece'])
        for nm, r in (('tam el', R), ('split', S), ('33 kart', F)):
            prev = r['t_start']
            for l in r['lays']:
                iv = l['rest'] - (l['req'] if l['kind'] != 'initial' else prev); prev = l['rest']
                w.writerow([nm, l['i'] + 1, r['cards'][l['i']]['id'], 'krupiye' if l['seat'] == 7 else f"oyuncu {l['seat'] + 1}" + (' (split eli)' if l['row'] == 'B' else ''), l['k'] + 1, 'acik' if l['up'] else 'kapali', dict(initial='dagitim', demand='istek', dealer='krupiye', split='split')[l['kind']], f"{l['rest'] - r['t_start']:.3f}", round(iv * 1e3), f"{l['dx']:.2f}", f"{l['dy']:.2f}", f"{l['yaw']:.2f}"])
    with open('out/dayaniklilik.csv', 'w', newline='') as f:
        ks = ['gap', 'deal16', 'demand', 'reveal', 'clear', 'left', 'order', 'err', 'yaw', 'hole_seen', 'face_ok']
        w = csv.writer(f); w.writerow(['kosu', 'sartlar_saglandi', *ks, 'degisen_degerler', 'hata'])
        for (nme, v), g in zip(cases + rnd, ok): w.writerow([nme, int(bool(g)), *[round(v[k], 4) if isinstance(v.get(k), float) else v.get(k) for k in ks], json.dumps(v['kw']), v.get('error', '')])
    print(sum(map(bool, ok)), '/', len(ok), bad); [print(*c, sep=': ') for c in checks]; print(pace, sing, shoe, sep='\n')


if __name__ == '__main__': main()
