import { build } from "esbuild";
import fs from "node:fs";
const root = "../../../";
const rec = Object.fromEntries(
  ["round", "shoe", "split", "full"].map((k) => [
    k,
    JSON.parse(fs.readFileSync(root + "out/h02/rec_" + k + ".json")),
  ]),
);
const rows = fs
  .readFileSync(root + "engineering/review/occupancy.csv", "utf8")
  .trim()
  .split("\n")
  .slice(1)
  .map((l) => l.split(","))
  .filter((r) => r[0] === "H02");
if (rows.length !== 127) throw new Error("Run hibrit.screen02 first");
const results = {
  h02: true,
  slow: Math.max(...rows.map((r) => Number(r[4]))),
  failed: rows.filter((r) => Number(r[5])).length,
};
const bundle = await build({
  entryPoints: ["src/main.js"],
  bundle: true,
  format: "iife",
  minify: true,
  write: false,
  target: "es2022",
  define: { H02: "true" },
  plugins: [
    {
      name: "panels02",
      setup(b) {
        b.onResolve({ filter: /^\.\/panels\.js$/ }, () => ({
          path: process.cwd() + "/src/panels02.js",
        }));
      },
    },
  ],
});
const html = fs
  .readFileSync("src/index.html", "utf8")
  .replace("Hibrit – robot krupiye", "Hibrit 02 · Dealer Twin")
  .replace(
    "Hibrit<span>ORBIT başlığı, hazır SCARA robot, TAMBUR halkası",
    "Hibrit 02<span>Stäubli TS2-80 · Sökülebilir masa üstü",
  )
  .replace("/*DATA*/", () =>
    JSON.stringify({ rec, results }).replace(/</g, "\\u003c"),
  )
  .replace("/*APP*/", () =>
    bundle.outputFiles[0].text.replace(/<\/(script)/gi, "<\\/$1"),
  );
fs.writeFileSync(root + "out/exports/Hibrit-02.html", html);
