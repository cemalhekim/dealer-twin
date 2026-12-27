// Inline the bundle and the MuJoCo recording into one self-contained HTML (works from file://).
import { readFileSync, writeFileSync, mkdirSync } from "node:fs";

const bundle = readFileSync("dist/bundle.js", "utf8");
const passive = process.argv.includes("--passive");
const lift = process.argv.includes("--lift");
const integrated = !passive && !process.argv.includes("--reference");
const data = readFileSync(integrated ? (lift ? "../out/cad/integrated-lift.json" : "../out/cad/integrated.json") : passive ? "../out/cad/replay.json" : "data/scenario.json", "utf8");
const S = JSON.parse(data);

// side section of the scoop in the scoop (hinge) frame, mm, straight from the simulated model
const sec = S.meta.section;
const Y = (z) => -z; // svg y grows downwards
const floorPts = sec.floor.map(([x, z]) => `${x},${Y(z)}`).join(" ");
const felt = sec.floor[0][1] + 0.6;
const px0 = sec.back_x - sec.card_w + 4;
const stackX0 = sec.back_x - sec.card_w;
const cards = [0, 1, 2, 3].map((k) => `<rect x="${stackX0}" y="${Y(sec.seat_z + 0.6 + k * 0.9)}" width="${sec.card_w}" height="0.7" fill="#f2efe6"/>`).join("");
const circ = ([x, z, r], fill, stroke) => `<circle cx="${x}" cy="${Y(z)}" r="${r}" fill="${fill}" stroke="${stroke}" stroke-width="0.6"/>`;
const profile = `
<svg viewBox="-140 -16 160 52" class="profile" aria-label="Faraş kesiti"><style>.profile .dim{font-size:4px}</style>
  <rect x="-140" y="${Y(felt)}" width="160" height="6" fill="#0d5c3b"/>
  <polyline points="${floorPts}" fill="none" stroke="#d98a2b" stroke-width="2.2" stroke-linejoin="round"/>
  <line x1="${sec.back_x}" y1="${Y(sec.seat_z)}" x2="${sec.back_x}" y2="${Y(sec.seat_z + 22)}" stroke="#d98a2b" stroke-width="2"/>
  <line x1="${sec.floor[0][0]}" y1="${Y(sec.floor[0][1])}" x2="${sec.floor[1][0]}" y2="${Y(sec.floor[1][1])}" stroke="#fff" stroke-width="1"/>
  ${cards}
  <rect x="${px0}" y="${Y(sec.seat_z + 0.6 + 4 * 0.9 + 2)}" width="${sec.back_x - px0}" height="1.6" fill="#b04fd6" opacity="0.8"/>
  ${circ(sec.roller, "#f2d33c", "#b89818")}${circ(sec.guide, "#f2d33c", "#b89818")}${circ(sec.feeder, "#56c271", "#2f7a45")}
  <circle cx="0" cy="0" r="2.5" fill="#22252b" stroke="#9aa2ad"/>
  <text x="-136" y="${Y(felt) + 4.5}" class="dim" fill="#cfe">bıçak keçede −0,6 mm</text>
  <text x="${sec.roller[0] - 14}" y="${Y(sec.roller[1] + 13)}" class="dim">giriş silindiri</text>
  <text x="${sec.guide[0] - 10}" y="${Y(sec.guide[1] + 8)}" class="dim">bastırma sil.</text>
  <text x="${sec.feeder[0] - 8}" y="${Y(sec.feeder[1] - 10)}" class="dim">alt besleme</text>
  <text x="${px0}" y="${Y(sec.seat_z + 9)}" class="dim">yaylı baskı plakası</text>
  <text x="${sec.floor[4][0] + 6}" y="${Y(sec.seat_z - 5)}" class="dim">oturak: kartın %75'i</text>
  <text x="-100" y="${Y(sec.floor[1][1] - 9)}" class="dim">rampa 17,7° → 0°</text>
  <text x="2" y="-3" class="dim">servo</text>
</svg>`;

// timing against the challenge targets
const tm = S.meta.timing;
const tg = S.meta.targets;
const cyc = tm.deal_cycles;
const row = (name, val, target) => `<tr><td>${name}</td><td>${val}</td><td>${target}</td><td class="${val.ok ? "ok" : "bad"}">${val.ok ? "✓" : "✗"}</td></tr>`;
const fmt = (v, ok) => Object.assign(new String(v), { ok });
const timing = `<table class="tm"><tr><th>Ölçüt</th><th>Simülasyon</th><th>Hedef</th><th></th></tr>
${row("Kart başına dağıtım (en uzun)", fmt(`${Math.round(Math.max(...cyc) * 1000)} ms`, Math.max(...cyc) < tg.deal), `&lt; ${tg.deal * 1000} ms`)}
${row("Kart başına dağıtım (ortalama)", fmt(`${Math.round((cyc.reduce((a, b) => a + b, 0) / cyc.length) * 1000)} ms`, cyc.reduce((a,b)=>a+b,0)/cyc.length < tg.deal), `&lt; ${tg.deal * 1000} ms`)}
${row("Masa temizliği (19 kart faraşta)", fmt(`${tm.clear?.toFixed(2) ?? "—"} s`, tm.clear != null && tm.clear < tg.cleanup), `&lt; ${tg.cleanup} s`)}
${row("Temizlik + boşaltma", fmt(`${tm.cleanup_total.toFixed(2)} s`, tm.cleanup_total < tg.cleanup), `&lt; ${tg.cleanup} s`)}
</table>`;

const opening = cyc.slice(0,16).reduce((a,b)=>a+b,0);
const cycleReport = integrated ? `<h2>Kart süreleri</h2>
<p>İlk 16 kart <b>${opening.toFixed(2)} s</b>${tm.prep ? `, kasete ilk yükleme dahil <b>${(opening+tm.prep).toFixed(2)} s</b>` : ""}. Hedef 10,40 s.</p>
${tm.prep ? `<p>İlk kart hazır kasetle ${Math.round(cyc[0]*1000)} ms sürer. Boş kasetten başlarsak ilk yüklemeyle birlikte <b>${Math.round((cyc[0]+tm.prep)*1000)} ms</b> sürer. Aşağıdaki süreler komut anından başlar.</p>` : ""}
<table class="tm"><tr><th>Kart</th><th>Süre</th><th>Hedef</th><th></th></tr>
${cyc.map((v,i)=>row((i+1)+(i===0?" · ilk komut":i===15?" · kapalı":i>15?" · talep":""),fmt(Math.round(v*1000)+" ms",v<.65),"&lt; 650 ms")).join("")}
</table><p>2–16 için ardışık bırakma aralıkları, diğerleri için komuttan bırakmaya geçen süre kullanılır. ${lift ? "İlk ve ek kartlara hazneden 250 ms besleme dahil." : "Sıradaki kart kapalı kasette bekler. Komut geldiğinde 130 ms'de yuvaya geçer."} Vakum 20 ms, bırakma 10 ms. Eksen hızları kataloğun en çok %90'ı. Uç ivmesi 84 m/s², katalogdaki 0,30 s çevrimden hesaplandı. Kontrolcü ve yük altında doğrulanmadı.</p>` : "";

const ui=readFileSync("src/viewer.css","utf8");
const passed=S.checks.filter(c=>c.ok).length;
let html = `<!doctype html>
<html lang="tr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Krupiye robotu uç aparatı — tek vakum + çevirme parmakları + faraş (MuJoCo kaydı)</title>
<style>
.labels{position:absolute;inset:0;pointer-events:none}.labels.hide .tag{display:none}
.tag{font-size:11.5px;color:#fff;background:rgba(14,17,22,.78);border:1px solid rgba(255,255,255,.18);padding:2px 7px;border-radius:5px;white-space:nowrap;transform:translateY(-14px)}
.tag small{color:var(--dim)}.tag.accent{border-color:#fff}.tag.card{border-color:#e9c46a}
.tag.vac{background:rgba(0,90,110,.85);border-color:var(--cy);color:#dffaff;font-weight:650}
.spot{font-size:11px;color:rgba(233,226,198,.75);font-weight:600}
#checks{list-style:none;margin:0;padding:0}#checks li{display:flex;gap:8px;padding:6px 0;border-bottom:1px solid var(--line)}
#checks li>span{font-weight:700;width:14px}#checks .ok>span{color:var(--ok)}#checks .bad>span{color:var(--bad)}
#checks b{font-weight:550;display:block}#checks small{color:var(--dim)}
#check-sum{font-weight:700}#check-sum.ok{color:var(--ok)}#check-sum.bad{color:var(--bad)}
#meta{color:var(--dim);font-size:12px;margin:2px 0 8px}
table{width:100%;border-collapse:collapse;font-size:12.5px}th{text-align:left;color:var(--dim);font-weight:550;padding:4px 0;border-bottom:1px solid var(--line)}.tm td{padding-right:6px}.tm td.ok{color:var(--ok);font-weight:700}.tm td.bad{color:var(--bad);font-weight:700}td{padding:4px 0;border-bottom:1px solid var(--line);vertical-align:top}td:first-child{color:var(--dim);padding-right:8px}
.note{color:var(--dim);font-size:12px;margin-top:8px}
.profile{width:100%;background:#11151a;border:1px solid var(--line);border-radius:8px;margin:4px 0 4px}
.profile .dim{fill:#cfd8e2;font-size:9px}
${ui}
</style></head><body>
<div id="app">
<header>
<div class="wordmark"><svg width="26" height="24" viewBox="0 0 26 24" fill="none" aria-hidden="true"><path d="M2 21L13 2l11 19h-6L13 12l-5 9Z" fill="#ff8038"/></svg>ASTRA</div>
<h1>Robotik krupiye · Epson GX10-C854S</h1>
<div class="metrics"><span>Dağıtım <b>${Math.round(Math.max(...cyc)*1000)} ms</b></span><span>Temizlik <b>${tm.cleanup_total.toFixed(2)} s</b></span><span>Hazne <b>${S.meta.shoe.capacity} kart</b></span></div>
<button id="report" aria-expanded="false" aria-controls="results">Fizik raporu <b class="${passed===S.checks.length?'ok':'bad'}">${passed}/${S.checks.length}</b> <span>↗</span></button>
</header>
<aside id="chapters"><h2>İşlem sırası</h2><ol id="steps"></ol>
<div id="cap"><div id="cap-title"></div><div id="cap-text"></div></div>
<div class="legend">Boşluk · Oynat / durdur<br>← → · Bir saniye ileri / geri<br>Fare · Döndür / yakınlaştır</div></aside>
<main><div id="view"></div>
<div id="views"><button id="auto">Otomatik</button><button data-view="genel">Genel</button><button data-view="ust">Üstten</button>${integrated?'<button data-view="kesit">Kesit</button>':""}<button data-view="oyuncu">Oyuncu</button><button data-view="arac">Takip</button></div>
<div id="layers"><button id="lab">Etiketler</button><button id="armt" class="on">Robot kolu</button></div>
<div id="round"><div id="house"></div><div id="players"></div></div>
<div id="inst"><div>Vakum<b id="i-vac"></b></div><div>Ped stroku<b id="i-pad"></b></div><div>Besleme<b id="i-feed"></b></div><div>Çevirme<b id="i-flip"></b></div><div>Parmaklar<b id="i-clamp"></b></div><div><span id="scoop-mode">Faraş açısı</span><b id="i-scoop"></b></div><div>Giriş silindiri<b id="i-roll"></b></div></div>
<div id="broadcast">
<div class="liveTop"><button id="leave" aria-label="Oyuncu görünümünden çık">×</button><div><strong>Blackjack 148 &nbsp; £5 – £1,000</strong><small>ASTRA LIVE &nbsp; · &nbsp; DEMO &nbsp; · &nbsp; <span id="elapsed"></span></small></div>
<button id="lobby">♛ &nbsp; Lobi</button><button id="slowmo" aria-pressed="false" aria-label="Ağır çekim" title="Ağır çekimi aç veya kapat">Ağır çekim</button><button id="replay" aria-label="Baştan oynat">↻</button><button id="pause" aria-label="Oynat veya durdur"></button><button id="wide" aria-label="Tam ekran">⛶</button></div>
<div id="liveHouse"></div><div id="liveSeats"></div><div id="bank"><small>NET POZİSYON &nbsp;<b id="net"></b></small><div><span>BAKİYE<b id="wallet"></b></span><span>TOPLAM BAHİS<b id="stake"></b></span></div></div>
</div></main>
<aside id="results" hidden><button id="close" aria-label="Raporu kapat">×</button>
<h2>Süreler ve hedefler</h2>${timing}${cycleReport}
<h2>Faraş kesiti</h2>${profile}
<h2>Fizik doğrulaması <span id="check-sum"></span></h2><div id="meta"></div><ul id="checks"></ul>
<h2 style="margin-top:14px">Tasarım değerleri</h2>
<table>
<tr><td>Kart</td><td>63 × 88 × 0,3 mm, 1,8 g</td></tr>
<tr><td>Vakum pedi</td><td>Ø25 mm tek vantuz, 50 mm Z stroku. −20 kPa ve model katsayılarıyla 3,14 N</td></tr>
<tr><td>Çevirme ünitesi</td><td>lineer besleme 12 mm (parmak kartın kenarını 10 mm kavrar), servo 180°, yaylı üst parmak 2 N ön yük, 25° pahlı uçlar, kam ile açılır</td></tr>
<tr><td>Kapalı kart</td><td>ped tutar → parmaklar kavrar → vakum kapanır, ped çekilir → servo 180° → ped iner, vakum açılır → parmaklar bırakır; masada açılış, 232 ms</td></tr>
<tr><td>Kol</td><td>Epson GX10-C854S · 450 + 400 mm, Z 420 mm, nominal yük 5 kg. Taşıyıcı 140 × 80 mm. Zamanlanmış dağıtımda uç hedefinin tepe hızı 13,44 m/s, tepe ivmesi 516,78 m/s². Bu hareketler kol üzerinde doğrulanmadı.</td></tr>
<tr><td>Faraş</td><td>R5 yuvarlak kılavuzlar, 150 mm ağız → 94 mm oturak (huni), rampa 17,7° → 0° düzleşir; oturak kartın %75'ini taşır, %25'i rampaya taşar</td></tr>
<tr><td>Faraş içi</td><td>Ø22 köpük giriş silindiri (1,65 m/s), yaylı bastırma silindiri, Ø12 alt besleme silindiri, yaylı baskı plakası (0,24 N ön yük, 15 mm strok, boşaltmada 2 N kaldırıcı)</td></tr>
<tr><td>Boşaltma</td><td>Tek servo alt kapağı 87° açar. Kartlar şeffaf kutudaki sönümlü tabana düşer.</td></tr>
<tr><td>Temizlik</td><td>krupiye kartları ortadan, sonra S1→S7 yayı (r 645 mm) + 0,30 m düz çıkış, 1,2 m/s; fren 6 m/s²</td></tr>
<tr><td>Sabit hazne</td><td>8 deste · 416 kart. İlk 19 kart ayrı, kalan 397 kart yaylı platform üzerinde tek blok. Manuel dolum süresi ölçülmedi.</td></tr>
<tr><td>Sürtünme (model)</td><td>kart–keçe 0,55 · kart–kart 0,30 · bıçak 0,10 · taban 0,15 · parmak 0,8</td></tr>
</table>
<p class="note">Değerler tasarım/model değerleridir; donanımda ölçülmedi. SCARA kolu, mil yatakları, yaylar ve bağlantı detayları görseldir. Simülasyonda aparat, kola bağlı kabul edilen bir hedefe kaynaklı serbest gövdedir. Kartlar rijit kutu olarak modellendi (bükülme ve hava direnci yok); yaylı platform kartları üst dayamaya bastırır. Her kart sırtı yukarı çıkar. Krupiyenin ikinci kartı masada çevrilir. Karar süreleri gösterim için kısaltılmıştır. Parmakları açan kam yalnızca itebilen bir aktüatörle temsil edildi. Faraşın kavisli dış yüzeyi görseldir. Temas modeli daralan parçalı rampa ve yuvarlak kılavuzlardan oluşur. Kart köşeleri ve parmak uçlarının kaplaması yalnızca görselde yuvarlatılmıştır.</p>
</aside>
<footer>
<button id="play" aria-label="Oynat veya durdur">▶</button>
<select id="speed" aria-label="Oynatma hızı"><option value="0.1">0,1×</option><option value="0.25" selected>0,25×</option><option value="0.5">0,5×</option><option value="1">1× (gerçek)</option></select>
<div id="tl"><div id="marks"></div><input id="scrub" aria-label="Zaman" type="range" min="0" step="0.01" value="0"></div>
<div class="clock"><b id="i-time"></b> / ${S.meta.duration.toFixed(2)} s</div>
<span class="record">MuJoCo · ${S.meta.fps} fps</span></footer></div>
<script>window.SCENARIO=${data};</script>
<script>${bundle}</script>
</body></html>`;

if(integrated){
  const name = lift ? "ASTRA 04-L · Asansörlü besleme" : "ASTRA 04-S · Mekik besleme";
  html=html.replace(/<title>.*?<\/title>/,`<title>${name}</title>`)
    .replace("Robotik krupiye · Epson GX10-C854S",`${name} · Stäubli TS2-80`)
    .replace("Fizik raporu","Deney raporu")
    .replace("Fizik doğrulaması","Kontroller")
    .replace('value="0.25" selected','value="0.25"').replace('value="1">1×','value="1" selected>1×')
    .replace('Ped stroku','Uç mesafesi').replace('Besleme<b',lift?'Asansör<b':'Mekik<b').replace('Çevirme<b','16. kart<b')
    .replace('<div>Parmaklar<b id="i-clamp"></b></div>','')
    .replace(/<tr><td>Vakum pedi[\s\S]*?(?=<tr><td>Faraş<)/,`<tr><td>Robot ucu</td><td>Tek Ø25 mm vantuz, teleskopik mil ve servo kapaklı faraş</td></tr>
    <tr><td>Robot</td><td>Stäubli TS2-80 · 380 + 420 mm kol, 400 mm Z seçeneği, taban Y = −100 mm.</td></tr>
    <tr><td>Besleme</td><td>${lift ? "Masa altında çift konum, bağımsız 180° kaset ve 82 mm asansör." : "Çift tırnaklı mekik, besleme ekseninde dönen 160 ms kaset, 38 mm kapalı kutu ve keçe hizasında açık yuva."}</td></tr>
    <tr><td>Açma</td><td>8. kartın açık kenarı kaldırılır. Bindirme 30 mm.</td></tr>`)
    .replace(/<tr><td>Sabit hazne[\s\S]*?<\/table>/,"</table>")
    .replace(/<p class="note">.*?<\/p>/,"<p class=\"note\">Hazırlama ve taşıma komutları masada açma ve önceki süpürme kayıtlarıyla birleştirildi. Kol rotaları, kart tekilleştirme ve teleskopik uzama kinematiktir. Veriler gerçek robot ölçümü değildir.</p>")
    .replace('MuJoCo ·','MuJoCo + IK ·');
  mkdirSync("../out/exports",{recursive:true});
  writeFileSync(lift ? "../out/exports/ASTRA-Blackjack-lift.html" : "../out/exports/ASTRA-Blackjack.html",html);
}
if(passive){
 const parts=readFileSync("../out/cad/parts.json","utf8");
 const page=html.replace("<script>window.SCENARIO=",()=>"<script>window.EOAT="+parts+";window.SCENARIO=")
   .replace("−20 kPa ve model katsayılarıyla 3,14 N","−35 kPa model eşiği 5,37 N")
   .replace("yaylı üst parmak 2 N ön yük, 25° pahlı uçlar, kam ile açılır","iki pasif pabuç, 2,2 mm giriş, 12,5 mm düz alan")
   .replace("parmak 0,8","parmak 0,48")
   .replace("Parmakları açan kam yalnızca itebilen bir aktüatörle temsil edildi.","Kartın kenarı pabuçları açar. Yaylar kart çıkarken kapanır.")
   .replace("parmaklar bırakır","kızak çekilir");
 mkdirSync("../out/exports",{recursive:true});
 writeFileSync("../out/exports/ASTRA-F3-reference.html",page);
} else if(!lift) {
mkdirSync("dist", { recursive: true });
writeFileSync("dist/gripper.html", html);
writeFileSync("dist/player.html", html.replace("<body>", '<body data-camera="player">'));
console.log(`dist/gripper.html ${(html.length / 1e6).toFixed(2)} MB, ${S.frames.length} frames, checks ${S.checks.filter((c) => c.ok).length}/${S.checks.length}`);

}
