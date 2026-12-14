// Inline the bundle and the MuJoCo recording into one self-contained HTML (works from file://).
import { readFileSync, writeFileSync, mkdirSync } from "node:fs";

const bundle = readFileSync("dist/bundle.js", "utf8");
const data = readFileSync("data/scenario.json", "utf8");
const S = JSON.parse(data);

// side profile of the scoop, tool frame in mm (x right = towards the hinge side, z up)
const lip = [-270, -85];
const hinge = [-145, -45];
const roller = [-256, -69.5];
const felt = lip[1] + 0.6;
const profile = `
<svg viewBox="-300 -40 470 140" class="profile" aria-label="Faraş kesiti">
  <defs><marker id="ar" viewBox="0 0 6 6" refX="5" refY="3" markerWidth="5" markerHeight="5" orient="auto"><path d="M0,0 L6,3 L0,6 z" fill="#9fb3c8"/></marker></defs>
  <rect x="-300" y="${-felt}" width="470" height="14" fill="#0d5c3b"/>
  <line x1="-300" y1="${-felt}" x2="170" y2="${-felt}" stroke="#3fa476" stroke-width="0.8"/>
  <rect x="-145" y="-2" width="290" height="4" fill="#3a3d45"/>
  <rect x="-139" y="-25" width="78" height="4" fill="#2a2c31"/><rect x="-139" y="-21.5" width="78" height="1.5" fill="#ff7a1a"/>
  <rect x="-39" y="-25" width="78" height="4" fill="#2a2c31"/><rect x="61" y="-25" width="78" height="4" fill="#2a2c31"/>
  <rect x="-151" y="-2" width="7" height="47" fill="#b8bcc4"/>
  <polygon points="${hinge[0]},${-hinge[1]} ${lip[0]},${-lip[1]} ${lip[0] + 2},${-lip[1] + 4} ${hinge[0]},${-hinge[1] + 4}" fill="#d98a2b"/>
  <line x1="${lip[0]}" y1="${-lip[1]}" x2="${lip[0] + 14}" y2="${-lip[1] - 4.5}" stroke="#fff" stroke-width="1.6"/>
  <rect x="${hinge[0] - 5}" y="${-hinge[1] - 25}" width="4" height="29" fill="#d98a2b"/>
  <circle cx="${roller[0]}" cy="${-roller[1]}" r="11" fill="#f2d33c" stroke="#b89818"/>
  <line x1="${roller[0]}" y1="${-roller[1]}" x2="${roller[0] + 10}" y2="${-roller[1] - 16}" stroke="#9aa2ad" stroke-width="1.5"/>
  <circle cx="${hinge[0]}" cy="${-hinge[1]}" r="4" fill="#22252b" stroke="#9aa2ad"/>
  <path d="M ${hinge[0] - 40} ${-hinge[1]} A 40 40 0 0 0 ${hinge[0] - 38.1} ${-hinge[1] + 12.2}" fill="none" stroke="#9fb3c8" stroke-width="0.8"/>
  <text x="${hinge[0] - 62}" y="${-hinge[1] + 20}" class="dim">17,7°</text>
  <text x="${lip[0] - 4}" y="${-lip[1] + 12}" class="dim" text-anchor="start">bıçak keçede −0,6 mm</text>
  <text x="${roller[0] - 18}" y="${-roller[1] - 16}" class="dim">yaylı silindir Ø22</text>
  <text x="${hinge[0] + 6}" y="${-hinge[1] - 4}" class="dim">servo menteşe</text>
  <text x="-100" y="-28" class="dim">vakum pedleri (voice-coil Z)</text>
  <text x="-215" y="-8" class="dim">125 mm</text>
  <line x1="-270" y1="-14" x2="-145" y2="-14" stroke="#9fb3c8" stroke-width="0.6" marker-start="url(#ar)" marker-end="url(#ar)"/>
</svg>`;

const html = `<!doctype html>
<html lang="tr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Krupiye robotu uç aparatı — vakum + faraş (MuJoCo kaydı)</title>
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
table{width:100%;border-collapse:collapse;font-size:12.5px}td{padding:4px 0;border-bottom:1px solid var(--line);vertical-align:top}td:first-child{color:var(--dim);padding-right:8px}
.note{color:var(--dim);font-size:12px;margin-top:8px}
.profile{width:100%;background:#11151a;border:1px solid var(--line);border-radius:8px;margin:4px 0 4px}
.profile .dim{fill:#cfd8e2;font-size:9px}
.legend{font-size:12px;color:var(--dim);margin-top:10px}
</style></head><body>
<div id="app">
<header><h1>Krupiye robotu uç aparatı: vakum pedi + faraş + çekme silindiri</h1><span>MuJoCo fizik kaydının 3D oynatımı · masa değişmeden</span></header>
<aside><h2>Adımlar</h2><ol id="steps"></ol>
<p class="legend">Boşluk: oynat/durdur · ←/→: 1 s ileri/geri · fareyle döndür, kaydır ile yakınlaş. Bir adıma tıklayınca otomatik kamera o adıma gider.</p></aside>
<main><div id="view"></div>
<div id="inst"><div>Vakum<b id="i-vac">kapalı</b></div><div>Ped B stroku<b id="i-pad"></b></div><div>Faraş açısı<b id="i-scoop"></b></div><div>Silindir<b id="i-roll"></b></div><div>Gerçek zaman<b id="i-time"></b></div></div>
<div id="cap"><div id="cap-title"></div><div id="cap-text"></div></div></main>
<aside>
<h2>Faraş kesiti</h2>${profile}
<h2 style="margin-top:14px">Fizik doğrulaması <span id="check-sum"></span></h2><div id="meta"></div><ul id="checks"></ul>
<h2 style="margin-top:14px">Tasarım değerleri</h2>
<table>
<tr><td>Kart</td><td>63 × 88 × 0,3 mm, 1,8 g</td></tr>
<tr><td>Vakum pedi</td><td>3 × 50 × 70 mm köpük dudaklı (kartın içinde sızdırmaz), üstte 72 × 98 mm kapak; aralık 100 mm, voice-coil strok 40 mm</td></tr>
<tr><td>Vakum</td><td>−20 kPa; sızdırmaz alanda %40 emniyetle 22 N, gereken &lt; 0,1 N</td></tr>
<tr><td>Faraş</td><td>125 mm derin, 150 mm ağız, taban 17,7°, yan duvar 30 mm, menteşe 40 mm braket; taşırken 14° geri yatar ve silindir kartları tutar</td></tr>
<tr><td>Bıçak</td><td>PTFE kaplı yay çeliği 0,2 mm; keçede 0,6 mm</td></tr>
<tr><td>Çekme silindiri</td><td>Ø22 PU köpük, 140 mm, yaylı 0–6 mm, en fazla 0,55 N çekiş</td></tr>
<tr><td>Temizlik</td><td>ortadaki krupiye kartları, sonra S1→S7 yayı (r 645 mm, 1,8 m) 0,30 m/s</td></tr>
<tr><td>Sürtünme (model)</td><td>kart–keçe 0,55 · kart–kart 0,30 · bıçak 0,10 · taban 0,15</td></tr>
</table>
<p class="note">Değerler tasarım/model değerleridir; donanımda ölçülmedi. Robot kolu (SCARA) yalnızca görsel bağlamdır; simülasyonda aparat, kola bağlı kabul edilen bir hedefe kaynaklı serbest gövdedir. Kartlar, faraş, pedler ve silindir MuJoCo'da temasla simüle edildi; bu sayfa o kaydı oynatır. Görünürlük için 0,2 mm bıçak 1,2 mm kalınlıkta çizildi. Deste kutusundaki kalan kartlar sabit bir yığın olarak modellendi (yaylı besleyici ve çift kart alma modelde yok).</p>
</aside>
<footer>
<button id="play">▶</button>
<select id="speed"><option value="0.25">0,25×</option><option value="0.5">0,5×</option><option value="1" selected>1×</option><option value="2">2×</option></select>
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
