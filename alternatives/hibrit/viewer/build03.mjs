import { build } from "esbuild";
import fs from "node:fs";
const root = "../../../";
const { rec } = JSON.parse(
  fs
    .readFileSync(root + "out/exports/Hibrit-02.html", "utf8")
    .match(/<script type="application\/json" id="data">(.*?)<\/script>/s)[1],
);
for (const k of ["round", "full"]) {
  rec[k] = JSON.parse(fs.readFileSync(root + "out/h03/rec_" + k + ".json"));
  rec[k].plan = JSON.parse(fs.readFileSync(root + "out/h03/" + k + ".json"));
}
const results = { h02: true, h03: true };
const bundle = await build({
  entryPoints: ["src/main.js"],
  bundle: true,
  format: "iife",
  minify: true,
  write: false,
  target: "es2022",
  define: { H02: "true", H03: "true" },
  plugins: [
    {
      name: "panels03",
      setup(b) {
        b.onResolve({ filter: /^\.\/panels\.js$/ }, () => ({
          path: process.cwd() + "/src/panels03.js",
        }));
      },
    },
  ],
});
const html = fs
  .readFileSync("src/index.html", "utf8")
  .replace("Hibrit – robot krupiye", "Hibrit 03 · Dealer Twin")
  .replace(
    "Hibrit<span>ORBIT başlığı, hazır SCARA robot, TAMBUR halkası",
    "Hibrit 03<span>Stäubli TS2-80 · Yön kontrollü tek kaset",
  )
  .replace("/*DATA*/", () =>
    JSON.stringify({ rec, results }).replace(/</g, "\\u003c"),
  )
  .replace("/*APP*/", () =>
    bundle.outputFiles[0].text.replace(/<\/(script)/gi, "<\\/$1"),
  );
fs.writeFileSync(root + "out/exports/Hibrit-03.html", html);
