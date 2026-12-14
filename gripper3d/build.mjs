// Inline the bundle and the MuJoCo recording into one self-contained HTML (works from file://).
import { readFileSync, writeFileSync, mkdirSync } from "node:fs";

const bundle = readFileSync("dist/bundle.js", "utf8");
const data = readFileSync("data/scenario.json", "utf8");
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
${row("Kart başına dağıtım (ortalama)", fmt(`${Math.round((cyc.reduce((a, b) => a + b, 0) / cyc.length) * 1000)} ms`, true), "—")}
${row("Masa temizliği (16 kart faraşta)", fmt(`${tm.clear.toFixed(2)} s`, tm.clear < tg.cleanup), `&lt; ${tg.cleanup} s`)}
${row("Temizlik + boşaltma", fmt(`${tm.cleanup_total.toFixed(2)} s`, tm.cleanup_total < tg.cleanup), `&lt; ${tg.cleanup} s`)}
${row("Deste (kaset) değişimi", fmt(`${tm.shoe.toFixed(2)} s`, tm.shoe < tg.shoe), `&lt; ${tg.shoe} s`)}
</table>`;

const html = `<!doctype html>
<html lang="tr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Krupiye robotu uç aparatı — tek vakum + çevirme parmakları + faraş (MuJoCo kaydı)</title>
<style>
:root{--bg:#0f1216;--panel:#171b21;--line:#262c35;--ink:#e7ebf0;--dim:#9aa5b1;--acc:#ff9a3c;--ok:#47c98a;--bad:#ff5d5d;--cy:#38e1ff}
*{box-sizing:border-box}html,body{margin:0;height:100%;background:var(--bg);color:var(--ink);font:14px/1.45 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif}
#app{display:grid;grid-template-columns:250px 1fr 330px;grid-template-rows:auto 1fr auto;height:100vh}
header{grid-column:1/4;display:flex;align-items:baseline;gap:14px;padding:10px 16px;border-bottom:1px solid var(--line)}
header h1{font-size:16px;margin:0;font-weight:650}header span{color:var(--dim);font-size:13px}
aside{background:var(--panel);overflow:auto;padding:12px}
aside h2{font-size:12px;letter-spacing:.06em;text-transform:uppercase;color:var(--dim);margin:6px 0 8px;font-weight:600}
#steps{list-style:none;margin:0;padding:0}#steps li{padding:7px 9px;border-radius:7px;cursor:pointer;color:var(--dim);margin-bottom:2px}
#steps li:hover{background:#1f252d}#steps li.active{background:#24303d;color:var(--ink);box-shadow:inset 3px 0 0 var(--acc)}
#steps b{font-weight:550}
main{position:relative;overflow:hidden}#view{position:absolute;inset:0}
.labels{position:absolute;inset:0;pointer-events:none}.labels.hide .tag{display:none}
.tag{font-size:11.5px;color:#fff;background:rgba(14,17,22,.78);border:1px solid rgba(255,255,255,.18);padding:2px 7px;border-radius:5px;white-space:nowrap;transform:translateY(-14px)}
.tag small{color:var(--dim)}.tag.accent{border-color:#fff}.tag.card{border-color:#e9c46a}
.tag.vac{background:rgba(0,90,110,.85);border-color:var(--cy);color:#dffaff;font-weight:650}
.spot{font-size:11px;color:rgba(233,226,198,.75);font-weight:600}
#cap{position:absolute;left:50%;bottom:16px;transform:translateX(-50%);width:min(760px,92%);background:rgba(13,16,20,.86);border:1px solid var(--line);border-radius:12px;padding:12px 16px;backdrop-filter:blur(6px)}
#cap-title{font-weight:650;color:var(--acc);font-size:15px}#cap-text{margin-top:3px;font-size:15px}
#inst{position:absolute;left:12px;top:12px;display:flex;gap:6px;flex-wrap:wrap}
#inst div{background:rgba(13,16,20,.82);border:1px solid var(--line);border-radius:8px;padding:5px 9px;font-size:12px;color:var(--dim)}
#inst b{color:var(--ink);font-variant-numeric:tabular-nums;margin-left:4px}#inst b.on{color:var(--cy)}
footer{grid-column:1/4;display:flex;align-items:center;gap:10px;padding:8px 14px;border-top:1px solid var(--line);background:var(--panel)}
button,select{background:#222831;color:var(--ink);border:1px solid #333b46;border-radius:7px;padding:6px 10px;font:inherit;font-size:13px;cursor:pointer}
button.on{border-color:var(--acc);color:var(--acc)}#play{width:44px}
#tl{position:relative;flex:1}#scrub{width:100%;accent-color:var(--acc)}#marks{position:absolute;left:0;right:0;top:-3px;height:6px;pointer-events:none}
#marks span{position:absolute;width:2px;height:6px;background:#56606c}
.grp{display:flex;gap:4px}
#checks{list-style:none;margin:0;padding:0}#checks li{display:flex;gap:8px;padding:6px 0;border-bottom:1px solid var(--line)}
#checks li>span{font-weight:700;width:14px}#checks .ok>span{color:var(--ok)}#checks .bad>span{color:var(--bad)}
#checks b{font-weight:550;display:block}#checks small{color:var(--dim)}
#check-sum{font-weight:700}#check-sum.ok{color:var(--ok)}#check-sum.bad{color:var(--bad)}
#meta{color:var(--dim);font-size:12px;margin:2px 0 8px}
table{width:100%;border-collapse:collapse;font-size:12.5px}th{text-align:left;color:var(--dim);font-weight:550;padding:4px 0;border-bottom:1px solid var(--line)}.tm td{padding-right:6px}.tm td.ok{color:var(--ok);font-weight:700}.tm td.bad{color:var(--bad);font-weight:700}td{padding:4px 0;border-bottom:1px solid var(--line);vertical-align:top}td:first-child{color:var(--dim);padding-right:8px}
.note{color:var(--dim);font-size:12px;margin-top:8px}
.profile{width:100%;background:#11151a;border:1px solid var(--line);border-radius:8px;margin:4px 0 4px}
.profile .dim{fill:#cfd8e2;font-size:9px}
.legend{font-size:12px;color:var(--dim);margin-top:10px}
</style></head><body>
<div id="app">
<header><h1>Krupiye robotu uç aparatı: tek vakum pedi + yaylı çevirme parmakları + faraş</h1><span>MuJoCo fizik kaydının 3D oynatımı · dağıtım → temizlik → deste değişimi</span></header>
<aside><h2>Adımlar</h2><ol id="steps"></ol>
<p class="legend">Boşluk: oynat/durdur · ←/→: 1 s ileri/geri · fareyle döndür, kaydır ile yakınlaş. Bir adıma tıklayınca otomatik kamera o adıma gider.</p></aside>
<main><div id="view"></div>
<div id="inst"><div>Vakum<b id="i-vac">kapalı</b></div><div>Ped stroku<b id="i-pad"></b></div><div>Parmak beslemesi<b id="i-feed"></b></div><div>Çevirme<b id="i-flip"></b></div><div>Parmaklar<b id="i-clamp"></b></div><div>Faraş açısı<b id="i-scoop"></b></div><div>Giriş silindiri<b id="i-roll"></b></div><div>Gerçek zaman<b id="i-time"></b></div></div>
<div id="cap"><div id="cap-title"></div><div id="cap-text"></div></div></main>
<aside>
<h2>Süreler ve hedefler</h2>${timing}
<h2 style="margin-top:14px">Faraş kesiti</h2>${profile}
<h2 style="margin-top:14px">Fizik doğrulaması <span id="check-sum"></span></h2><div id="meta"></div><ul id="checks"></ul>
<h2 style="margin-top:14px">Tasarım değerleri</h2>
<table>
<tr><td>Kart</td><td>63 × 88 × 0,3 mm, 1,8 g</td></tr>
<tr><td>Vakum pedi</td><td>tek ped 50 × 64 mm köpük dudaklı, voice-coil Z strok 50 mm; −20 kPa, %40 emniyetle 20,5 N</td></tr>
<tr><td>Çevirme ünitesi</td><td>lineer besleme 12 mm (parmak kartın kenarını 10 mm kavrar), servo 180°, yaylı üst parmak 2 N ön yük, 25° pahlı uçlar, kam ile açılır</td></tr>
<tr><td>Hole card akışı</td><td>ped tutar → parmaklar kavrar → vakum kapanır, ped çekilir → servo 180° → ped iner, vakum açılır → parmaklar bırakır; uçuş sırasında, 232 ms</td></tr>
<tr><td>Kol</td><td>SCARA sınıfı, 4 m/s, 45 m/s² (dağıtım); kart taşırken 10 m/s²</td></tr>
<tr><td>Faraş</td><td>150 mm ağız → 94 mm oturak (huni), rampa 17,7° → 0° düzleşir; oturak kartın %75'ini taşır, %25'i rampaya taşar</td></tr>
<tr><td>Faraş içi</td><td>Ø22 köpük giriş silindiri (1,65 m/s), yaylı bastırma silindiri, Ø12 alt besleme silindiri, yaylı baskı plakası (0,24 N ön yük, 15 mm strok)</td></tr>
<tr><td>Temizlik</td><td>krupiye kartları ortadan, sonra S1→S7 yayı (r 645 mm) + 0,30 m düz çıkış, 1,2 m/s; fren 6 m/s²</td></tr>
<tr><td>Deste değişimi</td><td>iki kasetli mekik, 105 mm kayar</td></tr>
<tr><td>Sürtünme (model)</td><td>kart–keçe 0,55 · kart–kart 0,30 · bıçak 0,10 · taban 0,15 · parmak 0,8</td></tr>
</table>
<p class="note">Değerler tasarım/model değerleridir; donanımda ölçülmedi. Robot kolu (SCARA) yalnızca görsel bağlamdır; simülasyonda aparat, kola bağlı kabul edilen bir hedefe kaynaklı serbest gövdedir. Kartlar rijit kutu olarak modellendi (bükülme ve hava direnci yok); kasetlerdeki kalan kartlar sabit yığındır. Parmakları açan kam yalnızca itebilen bir aktüatörle temsil edildi. Faraş taban parçaları görüntüde sınır kutuları olarak çizildi; fizikte dışbükey mesh'tir. Görünürlük için 0,2 mm bıçak 1,2 mm kalınlıkta çizildi.</p>
</aside>
<footer>
<button id="play">▶</button>
<select id="speed"><option value="0.1">0,1×</option><option value="0.25" selected>0,25×</option><option value="0.5">0,5×</option><option value="1">1× (gerçek)</option></select>
<div id="tl"><div id="marks"></div><input id="scrub" type="range" min="0" step="0.01" value="0"></div>
<button id="auto">Otomatik kamera</button>
<div class="grp"><button data-view="genel">Genel</button><button data-view="ust">Üstten</button><button data-view="oyuncu">Oyuncu tarafı</button><button data-view="arac">Aparatı takip</button></div>
<button id="lab">Etiketler</button><button id="armt" class="on">Robot kolu</button>
</footer></div>
<script>window.SCENARIO=${data};</script>
<script>${bundle}</script>
</body></html>`;

mkdirSync("dist", { recursive: true });
writeFileSync("dist/gripper.html", html);
console.log(`dist/gripper.html ${(html.length / 1e6).toFixed(2)} MB, ${S.frames.length} frames, checks ${S.checks.filter((c) => c.ok).length}/${S.checks.length}`);
