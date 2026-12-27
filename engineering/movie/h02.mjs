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
const dest = "out/exports/Hibrit-02.mp4";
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
  await p.goto(pathToFileURL("out/exports/Hibrit-02.html").href + "#still");
  const r = await p.evaluate(() => {
    const stage = document.querySelector(".stage");
    stage.style.cssText = "position:fixed;inset:0;width:1280px;height:720px";
    const o = document.createElement("canvas");
    o.width = 1280;
    o.height = 720;
    window.out = o;
    return window.__world.S.r.t_reveal;
  });
  const shots = [
    [
      "round",
      "genel",
      0,
      6.25,
      1,
      "01   /   Yedi oyuncu",
      "16 kart     •     5,596 sn",
    ],
    [
      "round",
      "kanat",
      r - 0.12,
      3,
      0.25,
      "02   /   Kapalı kart",
      "Kanat ve kol     •     ¼ hız",
    ],
    [
      "round",
      "kutu",
      11.1,
      4,
      1,
      "03   /   Masa dışı kutu",
      "Bağımsız arka konsol",
    ],
    [
      "shoe",
      "krupiye",
      0,
      3.25,
      1,
      "04   /   Hazne değişimi",
      "İki yuva     •     2,202 sn",
    ],
    [
      "split",
      "ust",
      0,
      3.67,
      1,
      "05   /   El bölme",
      "Kartları ayırma ve dağıtım",
    ],
    [
      "full",
      "kutu",
      0,
      4,
      0.85,
      "06   /   33 kart",
      "Yarım halka     •     0,85×",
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
          x.fillText("HİBRİT 02", 32, 692);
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
