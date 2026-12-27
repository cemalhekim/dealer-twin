import { build } from "esbuild";
import fs from "node:fs";
const root = "../../../";
const read = (p) =>
  JSON.parse(fs.readFileSync(root + "out/h04/" + p + ".json"));
const data = read("demo");
const rec = { full: read("16/rec_full") };
const results = { h02: true, h04: true };
const bundle = await build({
  entryPoints: ["src/main.js"],
  bundle: true,
  format: "iife",
  minify: true,
  write: false,
  target: "es2022",
  define: { H02: "true", H04: "true" },
  plugins: [
    {
      name: "panels04",
      setup(b) {
        b.onResolve({ filter: /^\.\/panels\.js$/ }, () => ({
          path: process.cwd() + "/src/panels04.js",
        }));
      },
    },
  ],
});
const html = fs
  .readFileSync("src/index.html", "utf8")
  .replace("Hibrit – robot krupiye", "Hibrit 04 · Dealer Twin")
  .replace(
    "Hibrit<span>ORBIT başlığı, hazır SCARA robot, TAMBUR halkası",
    "Hibrit 04<span>Stäubli TS2-80 · Toplama laboratuvarı",
  )
  .replace("/*DATA*/", () =>
    JSON.stringify({ rec, results, data }).replace(/</g, "\\u003c"),
  )
  .replace("/*APP*/", () =>
    bundle.outputFiles[0].text.replace(/<\/(script)/gi, "<\\/$1"),
  );
fs.writeFileSync(root + "out/exports/Hibrit-04.html", html);
