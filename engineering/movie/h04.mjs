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
const dest = "out/exports/Hibrit-04.mp4";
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
  await p.goto(pathToFileURL("out/exports/Hibrit-04.html").href + "#still");
  const r = await p.evaluate(() => {
    const stage = document.querySelector(".stage");
    stage.style.cssText = "position:fixed;inset:0;width:1280px;height:720px";
    const o = document.createElement("canvas");
    o.width = 1280;
    o.height = 720;
    window.out = o;
    return window.__world.S.stop;
  });
  const shots = [
    ["cam", "kutu", 0, r, 1, "A   /   Sığ tepsi", "16 mm düşüş   ·   MuJoCo"],
    [
      "cam",
      "tepsi",
      r,
      5.25,
      0.5,
      "A   /   Çeneler",
      "İdeal hizalama   ·   ½ hız",
    ],
    [
      "jam",
      "agiz",
      r + 0.15,
      3,
      0.8,
      "A   /   Sıkışma",
      "μ = 0,05   ·   Yalnız 1 kart sığıyor",
    ],
    [
      "belt",
      "tepsi",
      r,
      3.8,
      0.85,
      "B   /   Geniş bant",
      "Şematik tekilleştirme",
    ],
    [
      "belt",
      "agiz",
      r + 1.9,
      3.5,
      0.4,
      "B   /   Çıkış",
      "Baskı merdanesi ve kaset",
    ],
    [
      "packet",
      "genel",
      0,
      4.55,
      1,
      "C   /   Tek SCARA",
      "9 durak   ·   Varsayım 300 ms / durak",
    ],
    [
      "packet",
      "yakin",
      0.11,
      3.8,
      0.11,
      "C   /   Paket alma",
      "Kavrama şeması   ·   0,11×",
    ],
    [
      "packet",
      "el",
      4.26,
      3.5,
      0.32,
      "C   /   Tek boşaltma",
      "4,544 sn   ·   Hareket tahmini",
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
          x.fillText("HİBRİT 04", 32, 692);
          x.fillStyle = "#fff";
          x.fillText(label, 205, 692);
          x.textAlign = "right";
          x.font = "22px Arial";
          x.fillStyle = "#d5dee9";
          x.fillText(sub, 1240, 692);
          x.font = "bold 15px Arial";
          x.fillText("KAVRAM ÇALIŞMASI", 1240, 38);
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
