import { build } from "esbuild";
import {
  readFileSync as read,
  writeFileSync as write,
  mkdirSync,
} from "node:fs";
const js = (
  await build({
    entryPoints: ["src/slider.js"],
    bundle: true,
    format: "iife",
    write: false,
    minify: true,
  })
).outputFiles[0].text;
const data = read("../out/slider/slider.json", "utf8");
mkdirSync("../out/exports", { recursive: true });
write(
  "../out/exports/ASTRA-Slider.html",
  read("slider.html", "utf8")
    .replace("/*DATA*/", () => data)
    .replace("/*CODE*/", () => js),
);
