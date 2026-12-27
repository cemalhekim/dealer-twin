import { chromium } from "playwright-core";
import { pathToFileURL } from "node:url";
import { spawn } from "node:child_process";
import { once } from "node:events";
import assert from "node:assert/strict";
const browser = await chromium.launch({
  executablePath:
    process.env.CHROME ||
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
  args: ["--enable-webgl", "--enable-unsafe-swiftshader"],
});
const dest = "out/exports/Hibrit-03.mp4";
const encoder = spawn(
  "ffmpeg",
  [
    "-y",
    "-v",
    "error",
    "-f",
    "image2pipe",
    "-framerate",
    "24",
    "-i",
    "-",
    "-c:v",
    "libx264",
    "-pix_fmt",
    "yuv420p",
    "-crf",
    "17",
    "-movflags",
    "+faststart",
    dest,
  ],
  { stdio: ["pipe", "ignore", "inherit"] },
);
const done = once(encoder, "close");
try {
  const p = await browser.newPage({ viewport: { width: 1280, height: 720 } });
  await p.goto(pathToFileURL("out/exports/Hibrit-03.html").href + "#still");
  const r = await p.evaluate(() => {
    const stage = document.querySelector(".stage");
    stage.style.cssText = "position:fixed;inset:0;width:1280px;height:720px";
    const o = document.createElement("canvas");
    o.width = 1280;
    o.height = 720;
    window.out = o;
    const j = window.__world.S.jobs;
    return {
      start: j[0].begin,
      flip: j.find((q) => q.flip).turn,
      last: j.at(-1).stacked,
    };
  });
  const shots = [
    [
      "full",
      "kutu",
      0,
      r.start,
      1,
      "01   /   Süpürme",
      "33 kart   ·   Masa 2,35 sn içinde boş",
    ],
    [
      "full",
      "istif",
      r.start,
      r.flip - r.start - 0.65,
      1,
      "02   /   Al ve hizala",
      "İki vakum ucu   ·   Hareket planı",
    ],
    [
      "full",
      "kaset",
      r.flip - 0.65,
      4.8,
      0.25,
      "03   /   Ters kart",
      "180° dönüş   ·   ¼ hız",
    ],
    [
      "full",
      "istif",
      r.flip + 0.55,
      (r.last - r.flip - 0.55) / 8,
      8,
      "04   /   İstifleme",
      "8× hız   ·   Hareket planı",
    ],
    [
      "full",
      "kaset",
      r.last - 1.6,
      2.4,
      1,
      "05   /   Tek sütun",
      "33 kart   ·   Komuttan itibaren 56,76 sn",
    ],
  ];
  for (const [s, cam, start, dur, speed, label, sub] of shots) {
    for (let i = 0; i < Math.round(dur * 24); i++) {
      const b = await p.evaluate(
        ({ o, label, sub }) => {
          window.__view(o);
          const c = window.out,
            x = c.getContext("2d");
          x.drawImage(document.querySelector("#c"), 0, 0, 1280, 720);
          x.fillStyle = "#10171fed";
          x.fillRect(0, 648, 1280, 72);
          x.textAlign = "left";
          x.font = "bold 24px Arial";
          x.fillStyle = "#5de2c4";
          x.fillText("HİBRİT 03", 32, 692);
          x.fillStyle = "#fff";
          x.fillText(label, 205, 692);
          x.textAlign = "right";
          x.font = "22px Arial";
          x.fillStyle = "#d5dee9";
          x.fillText(sub, 1240, 692);
          x.font = "bold 15px Arial";
          x.fillText("3D SİMÜLASYON", 1240, 38);
          return c.toDataURL("image/jpeg", 0.93).split(",")[1];
        },
        {
          o: { s: i === 0 ? s : undefined, cam, t: start + (i * speed) / 24 },
          label,
          sub,
        },
      );
      if (!encoder.stdin.write(Buffer.from(b, "base64")))
        await once(encoder.stdin, "drain");
    }
  }
} finally {
  encoder.stdin.end();
  await browser.close();
}
assert.equal((await done)[0], 0);
