"""Collects every result file into out/results.json for the viewer and writes the CSV tables."""
import csv, glob, json, math
from .params import P
from .robot import limits, tcp_acc
from .round import SHOE

J = lambda n: json.load(open(f'out/{n}.json'))
tr = lambda x, d=2: f'{x:.{d}f}'.replace('.', ',')


def main():
    p = P(); R = J('rec_round'); m = R['metrics']; X = J('extras'); sg = J('singulate'); pc = J('pace'); st = J('seats')
    cases, rnd = J('robust_cases_0'), J('robust_random_0') if glob.glob('out/robust_random_0.json') else []
    slim = lambda r: [r[0], dict(ok=r[1]['ok'], error=r[1].get('error'), kw=r[1]['kw'], **({} if r[1].get('error') else dict(
        gap=max([r[1]['first'], *r[1]['gaps']]), deal16=r[1]['deal16'], demand=max(r[1]['demand']), reveal=r[1]['reveal'], clear=r[1]['clear'], left=r[1]['left'], err=max(r[1]['err']), yaw=max(map(abs, r[1]['yaw'])),
        faces=r[1]['faces'], touched=r[1]['touched'], seen_ms=sum(r[1]['seen'].values()), tau1=r[1]['tau1'], tau2=r[1]['tau2'])))]
    cases, rnd = [slim(r) for r in cases], [slim(r) for r in rnd]
    shoe = next(v for k, _, v in X if k == 'shoe'); spl = next(v for k, _, v in X if k == 'split')
    clear = [dict(n=v['n'], time=v['time'], left=v['left'], note=', '.join(filter(None, [f"μ keçe {tr(k['mu_felt'], 1)}" if 'mu_felt' in k else '', f"kart–kart {tr(k['mu_cc'])}" if 'mu_cc' in k else '', f"dudak {tr(k['lip'] * 1e3)} mm yukarıda" if 'lip' in k else '']))) for t, k, v in X if t == 'clear']
    worst = lambda q: max(q['deal']['max'], q['demand']['max'], q['dealer']['max']); a, b, c = pc['normal'], pc['hizli_oyuncu'], pc['robot_60']; over = lambda q, k: f"{q[k]['n']} kartın {q[k]['over']} tanesi"
    pace = [f"{a['rounds']} rastgele el: 1 ile 7 arasında oyuncu, temel strateji, split ve ikiye katlama. Bu test yalnızca hareketi hesaplar, temas fiziği içermez.",
            f"Dağıtımda kart arası en çok {a['deal']['max']} ms, istenen kartta {a['demand']['max']} ms, krupiyenin kartında {a['dealer']['max']} ms. 650 ms'yi aşan: dağıtımda {over(a, 'deal')}, istekte {over(a, 'demand')}. Oyuncular ortalama 0,8 s düşünür.",
            f"Oyuncular hiç düşünmeden, kart durduğu anda yeniden isterse en uzun bekleme {b['demand']['max']} ms olur ve istenen {over(b, 'demand')} 650 ms'yi aşar. Bunun nedeni, tamburun o anda boşalmış olması ve besleyiciye uğramasıdır.",
            f"Robot ivmesinin yalnızca %60'ı kullanılabilirse dağıtımda en uzun aralık {c['deal']['max']} ms olur ve {over(c, 'deal')} sınırı aşar.",
            f"Yedi oyunculu ilk dağıtım ortalama {tr(a['seven'])} s sürer. Bir elde en çok {a['cards_max']} kart kullanıldı.",
            f"Dağıtım, 1 ile 6 oyuncu için tam temas fiziğiyle de koşuldu: en yavaş kart {max(v['worst'] for _, v in st) * 1e3:.0f} ms, en büyük sapma {tr(max(v['err'] for _, v in st), 1)} mm, bütün yüzler doğru: {'evet' if all(v['faces'] for _, v in st) else 'hayır'}."]
    n1 = sum(x['single'] for _, x in sg)
    sing = (f"Desteden kart alma ayrı bir tezgâhta denendi: kart–kart sürtünmesi 0,20–0,45, merdane sürtünmesi 0,6–0,9, yarık 0,36–0,48 mm. {n1} / {len(sg)} denemede tek kart çıktı. "
            "Tezgâhta kartların birbirine yapışması yok ve hiçbir koşulda hata üretilemedi; bu yüzden sonuç gerçek kartla doğrulanmadan kesin sayılmamalı. Tasarımda ayrıca çift kart sensörü var.")
    L = limits(p)
    checks = [
        ['Kapalı kartlar', f"Dağıtılmamış ve kapalı kartların yüzü 37 oyuncu ve stüdyo kamerasına toplam {sum(m['seen'].values())} ms göründü. Tambur, kapak ve masa sayılmadan aynı kontrol kartları görüyor, yani kontrol çalışıyor."],
        ['Kapalı kartın açılması', f"{tr(m['reveal'])} s, masaya gömülü çevirme plakasıyla"],
        ['Split', f"Eller {tr(spl['separate'])} s içinde ayrıldı, iki yeni kart {tr(spl['both'])} s sonunda masadaydı"],
        ['Yerleşim', f"En büyük sapma {tr(max(m['err']), 1)} mm, en büyük dönüklük {tr(max(map(abs, m['yaw'])), 1)}°"],
        ['Masadaki karta değme', 'Yok' if not m['touched'] else f"Kart {m['touched']}"],
        ['Yeni ele hazır olma', f"Toplama başladıktan {tr(m['ready'])} s sonra tambur dolu ve başlangıç yerinde"],
        ['Eklem torku', f"Katalog çevriminin gerektirdiği tepe torkun en çok %{tr(max(m['tau1'], m['tau2']) * 100, 0)}’u, etkin değer %{tr(max(m['rms1'], m['rms2']) * 100, 0)}’i"],
        ['Eklem hızı', f"Katalogdaki en yüksek hızın en çok %{tr(max(m['v1'], m['v2'], m['v4']) * 100, 0)}’ı"],
        ['Kol esnemesi', f"Hareket hâlinde yoldan en çok {tr(m['track'], 1)} mm sapma; kart konurken yaklaşık 0,1 mm"],
    ]
    how = ['SCARA’nın ucunda tek vakum yerine sekiz vakumlu bir tambur vardır. Kol besleyiciye her kart için değil, sekiz kartta bir uğrar.',
           'Oyuncunun önünde robotun kendi dikey ekseni beklemez: tambur 45° ilerler, sıradaki ped yaklaşık 24 mm iner, kartı durur hâlde bırakır.',
           'Besleyici masanın altındadır. Sekiz yuvalı döner tabla, robot kart dağıtırken arkada dolar. Tambur üstüne gelince sekiz pedin hepsi aynı anda kart alır.',
           'Kapalı kart, masanın altındaki kapalı döner kasette önceden çevrilir. Kaset dönerken alçalır, böylece masanın üstüne çıkmaz. Tamburun kendisi ışık geçirmez bir örtüdür.',
           'Açılma sırası gelince keçeye gömülü vakumlu plaka kapalı kartı çevirir.',
           'Temizlikte tamburun çevresindeki yarım halka iner ve 1. oyuncudan başlayıp bütün kartları tek geçişte sağdaki açıklığa götürür.',
           'Yedek deste yan yuvada hazır bekler. Değişimde kızak 110 mm kayar; robotun desteyi taşıması gerekmez.',
           'Split’te ve hatalı kartta boş bir ped üstteki kartı vakumla alıp yerine koyar.']
    design = [['Robot', 'Stäubli TS2-80: 800 mm erişim, 8,4 kg, ±0,015 mm (katalog)'], ['Eklem sınırı', f"Torklar katalogdaki 0,30 s çevrimden hesaplandı: {tr(L[0], 0)} ve {tr(L[1], 0)} N·m. Uç ivmesi en çok {tr(tcp_acc(p), 0)} m/s²."],
              ['Tambur', f"Ped halkası {tr(p.ring_r * 1e3, 0)} mm yarıçap, dış çap {tr(p.drum_R * 2e3, 0)} mm, {tr(p.m_drum)} kg varsayıldı"], ['Ped', f"SMC ZCUK sınıfı vakumlu silindir, en çok {tr(p.pad_v, 1)} m/s; tutma kuvveti {tr(p.vac, 0)} N varsayıldı"],
              ['Besleyici', f"8 yuvalı tabla, döner kaset, kaldırmalı deste; kart hızı {tr(p.v_feed, 1)} m/s"], ['Masa açıklığı', f"Besleyici üstünde çap {tr(p.pit_R * 2e3, 0)} mm, iki kanatlı kapak {tr(p.lid_T * 1e3, 0)} ms"],
              ['Süpürge', f"Yarım halka, yarıçap {tr(p.sc_R * 1e3, 0)} mm, {tr(p.v_sweep, 1)} m/s"], ['Kart toplama açıklığı', 'Krupiyenin sağında 380 × 150 mm']]
    limits_ = ['Hiçbir parça gerçekte üretilip denenmedi. Süreler fizik benzetiminden, rastgele eller ise yalnızca hareket hesabından gelir.',
               'Tamburun kütlesi (1,95 kg), kolun iç kütleleri, J3 ve J4 ivmeleri katalogda yok; varsayıldı. Robot, katalog çevriminden çıkan torkun %60’ını veremezse 650 ms aşılıyor.',
               'Çok hızlı oyunda sınır aşılabilir: tambur boşaldığı anda oyuncu hemen kart isterse bekleme 650 ms’yi geçebiliyor.',
               'Süpürgenin dudağı keçeye değmek zorunda. Keçeden 0,15 mm yukarıda kalırsa kartların çoğu masada kalıyor.',
               'Belirgin kıvrık kartlar (kenarda yaklaşık 0,8 mm) bazen yaylanıp yerinden oynuyor. Kıvrık kart desteye girmemeli; ped çekilişi de yumuşatılmalı.',
               'Vakumun kartı tutması, kopmayan bir bağ olarak modellendi; hesaplanan yanal kuvvet, sürtünmenin taşıyabileceğinin yaklaşık yirmide biridir. Hava akışı, valf süreleri (6 + 12 ms) ve gerçek kart yüzeyi denenmedi.',
               'Kapak, kızak (0,60 s) ve deste kontrolü (0,50 s) süreleri varsayımdır.',
               'J4 ekseninin toplam dönüşü katalogdaki 1000° sınırına yakındır; hortum ve kablo geçişi ayrıca tasarlanmalıdır.',
               'Kart okuyan kamera ve çift kart sensörü benzetilmedi. Çevirme plakasının keçedeki yuvası modelde yoktur.',
               'Ayrıntılı CAD çizimi ve fiyat yoktur.', 'Yarışmanın süreyi tam olarak nasıl ölçtüğü herkese açık sayfada yazmıyor.']
    nxt = ['Tek ped ve gerçek kartla bırakma deneyi: 24 mm inme, bırakma ve kalkma 100 ms içinde temiz oluyor mu?', 'Robot satıcısından, 2 kg ve 0,028 kg·m² yükle kısa hareketlerin (150–400 mm) süresini istemek.', 'Yarım halkayı gerçek keçede 33 kartla denemek.', '10.000 kartlık tek kart ayırma deneyi.']
    out = dict(robust=dict(cases=cases, random=rnd), shoe=shoe, split=spl, clear=clear, singulate=sing, pace=pace, pace_raw=pc, checks=checks, how=how, design=design, limits=limits_, next=nxt)
    json.dump(out, open('out/results.json', 'w'), ensure_ascii=False, indent=1)
    with open('out/kart-sureleri.csv', 'w', newline='') as f:
        w = csv.writer(f); w.writerow(['sira', 'kart', 'yer', 'kacinci', 'yuzu', 'birakma_s', 'durma_s', 'sure_ms', 'sapma_mm', 'donukluk_derece']); prev = R['t_start']
        for n, l in enumerate(R['lays']):
            iv = l['rest'] - (prev if l['kind'] == 'initial' else l['req']); prev = l['rest']
            w.writerow([n + 1, SHOE[l['i']], 'krupiye' if l['seat'] == 7 else f"oyuncu {l['seat'] + 1}", l['k'] + 1, 'acik' if l['up'] else 'kapali', f"{l['tr'] - R['t_start']:.3f}", f"{l['rest'] - R['t_start']:.3f}", round(iv * 1e3), f"{math.hypot(l['err_t'], l['err_r']):.2f}", f"{l['yaw']:.2f}"])
    with open('out/dayaniklilik.csv', 'w', newline='') as f:
        ks = ['gap', 'deal16', 'demand', 'reveal', 'clear', 'left', 'err', 'yaw', 'tau1', 'tau2', 'seen_ms', 'touched', 'faces']
        w = csv.writer(f); w.writerow(['kosu', 'sartlar_saglandi', *ks, 'degisen_degerler', 'hata'])
        for n, v in cases + rnd: w.writerow([n, int(v['ok']), *[round(v[k], 4) if isinstance(v.get(k), float) else v.get(k) for k in ks], json.dumps(v['kw']), v.get('error') or ''])
    ok = [v['ok'] for _, v in cases + rnd]; print(sum(ok), '/', len(ok), [c[0] for c in cases + rnd if not c[1]['ok']]); [print(*c, sep=': ') for c in checks]; print(*pace, sing, clear, sep='\n')


if __name__ == '__main__': main()
