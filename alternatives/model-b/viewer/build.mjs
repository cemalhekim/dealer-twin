// Model B viewer: the Hibrit 02 scene (../../hibrit/viewer/src) with the 3.7 kg recordings.
import { build } from "esbuild";
import fs from "node:fs";
import path from "node:path";
process.chdir(import.meta.dirname);
const src = path.resolve("../../hibrit/viewer/src"), root = "../../../";
const swap = (s, a, b) => { if (!s.includes(a)) throw new Error("Text not found: " + a); return s.replace(a, () => b); };
const rec = Object.fromEntries(["round", "shoe", "split", "full"].map((k) => [k, JSON.parse(fs.readFileSync(`${root}out/model-b/rec_${k}.json`))]));
const rows = fs.readFileSync("../out/oturma-duzenleri.csv", "utf8").trim().split("\n").map((l) => l.split(",")).filter((r) => r[0] === "B 3.7 kg");
if (rows.length !== 127) throw new Error("Run sim/run.py seats first");
const results = { h02: true, slow: Math.max(...rows.map((r) => Number(r[4]))), failed: rows.filter((r) => Number(r[5])).length };
const stress = JSON.parse(fs.readFileSync("../out/zorlu-kosullar.json")), at = (n) => stress.find((r) => r.case === n);
const nf = (v) => String(v).replace(".", ",");
const limits = `Sekiz zorlu koşulun ${stress.filter((r) => r.passed).length} tanesi geçti. 0,15 mm dudak boşluğunda ${at("Lip gap 0.15 mm").left} kart masada kaldı. Çok sert kartta ${nf(at("High stiffness").error_mm)} mm sapma görüldü (sınır 10 mm). Merdane kaygan olunca kapalı kartın yüzü bir an göründü.`;
const bundle = await build({
  entryPoints: [src + "/main.js"], bundle: true, format: "iife", minify: true, write: false, target: "es2022", define: { H02: "true" }, nodePaths: [path.resolve("node_modules")],
  plugins: [{ name: "panels", setup(b) {
    b.onResolve({ filter: /^\.\/panels\.js$/ }, () => ({ path: src + "/panels02.js" }));
    b.onLoad({ filter: /panels02\.js$/ }, (a) => {
      const s = swap(fs.readFileSync(a.path, "utf8"), "0,15 mm dudak boşluğunda 16 kart masada kaldı. Çok sert kartta 19,56 mm sapma görüldü.", limits);
      return { contents: swap(s, "Dört sahne MuJoCo kayıtlarıdır.", "Dört sahne MuJoCo kayıtlarıdır. Robot hareketi uçta 3,7 kg yük (hesap) ile planlandı."), loader: "js" };
    });
  } }],
});
let html = fs.readFileSync(src + "/index.html", "utf8");
html = swap(html, "Hibrit – robot krupiye", "Model B · Robot krupiye");
html = swap(html, "Hibrit<span>ORBIT başlığı, hazır SCARA robot, TAMBUR halkası", "Model B<span>Hazne robotun ucunda · Stäubli TS2-80");
html = swap(html, "/*DATA*/", JSON.stringify({ rec, results }).replace(/</g, "\\u003c"));
html = swap(html, "/*APP*/", bundle.outputFiles[0].text.replace(/<\/(script)/gi, "<\\/$1"));
fs.mkdirSync("../dist", { recursive: true });
fs.writeFileSync("../dist/MODEL-B.html", html);
console.log((html.length / 1e6).toFixed(2), "MB", results);
