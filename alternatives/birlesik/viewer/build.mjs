// node build.mjs : packs out/birlesik/*.json and the viewer into dist/BIRLESIK-01.html
import { build } from "esbuild";
import fs from "node:fs";
const root = "../../../out/birlesik/", rec = {};
for (const k of ["round", "full"]) rec[k] = JSON.parse(fs.readFileSync(root + k + ".json"));
const read = (p) => JSON.parse(fs.readFileSync("../out/" + p + ".json"));
const results = { h02: true, h03: true, scan: read("tarama"), tumble: read("tumble"), clearance: read("aciklik") };
const b = await build({ entryPoints: ["src/main.js"], bundle: true, format: "iife", minify: true, write: false, target: "es2022", define: { H02: "true", H03: "true" } });
const html = fs.readFileSync("src/index.html", "utf8").replace("Hibrit – robot krupiye", "Model A · Robot krupiye")
  .replace("Hibrit<span>ORBIT başlığı, hazır SCARA robot, TAMBUR halkası", "Model A<span>Birleşik 01 · ASTRA 04-S dağıtımı · Hibrit 03 toplaması · kart ARRISE makinesinden")
  .replace("/*DATA*/", () => JSON.stringify({ rec, results }).replace(/</g, "\\u003c")).replace("/*APP*/", () => b.outputFiles[0].text.replace(/<\/(script)/gi, "<\\/$1"));
fs.mkdirSync("../dist", { recursive: true }); fs.writeFileSync("../dist/BIRLESIK-01.html", html); console.log((html.length / 1e6).toFixed(2), "MB");
