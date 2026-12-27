import { execFileSync } from "node:child_process";
import { chromium } from "playwright-core";
import fs from "node:fs";
import { resolve } from "node:path";
import { pathToFileURL } from "node:url";
fs.mkdirSync("out/movie", { recursive: true });
fs.mkdirSync("out/exports", { recursive: true });
const root = "alternatives/hibrit/",
  data = JSON.parse(fs.readFileSync(root + "ana-goruntuleyici/designs.json"));
const browser = await chromium.launch({
  executablePath:
    process.env.CHROME ||
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
  args: [
    "--enable-webgl",
    "--enable-unsafe-swiftshader",
    "--ignore-gpu-blocklist",
  ],
});
const chapters = [
  [
    "astra02",
    "ASTRA 02",
    "Kanatlı çevirici",
    "Kanat, krupiyenin ikinci kartını ters çevirir.",
  ],
  [
    "astra03",
    "ASTRA 03",
    "Merkezî besleme",
    "Masa altındaki kaset kartı çevirir. Asansör kartı vantuza taşır.",
  ],
  [
    "astra04s",
    "ASTRA 04-S",
    "Mekik",
    "Mekik bir kartı alma yerine iterken sıradakini kasete yükler.",
  ],
  [
    "astra04l",
    "ASTRA 04-L",
    "Asansör",
    "Robot geri dönerken asansör bir sonraki kartı hazırlar.",
  ],
  [
    "orbit",
    "ORBIT 01",
    "Hareketli hazne",
    "Hazne kolla birlikte gider. Merdaneler kartı keçeye serer.",
  ],
  [
    "tambur",
    "TAMBUR 8",
    "Sekiz vakum pedi",
    "Tambur sekiz kartı birlikte alır ve sırayla bırakır.",
  ],
  [
    "akis",
    "AKIŞ 01",
    "Masa altı kanalları",
    "Merdaneler kartları masanın altından oyunculara yönlendirir.",
  ],
  [
    "hibrit",
    "HİBRİT",
    "SCARA ve hareketli hazne",
    "Epson kolu hazneyi taşır. Merdaneler hareket sırasında kartı bırakır.",
  ],
];
async function chapter(n) {
  const [id, name, title, desc] = chapters[n],
    src = resolve(root, data.find((d) => d.id === id).src);
  const p = await browser.newPage({ viewport: { width: 1280, height: 720 } });
  p.on("pageerror", (e) => console.log(id, e.message.slice(0, 120)));
  await p.addInitScript(() => {
    window.q = [];
    window.requestAnimationFrame = (f) => q.push(f);
    window.next = () => q.splice(0).forEach((f) => f(performance.now()));
  });
  await p.goto(pathToFileURL(src).href + "#still");
  const meta = await p.evaluate(() => {
    const canvas =
      document.querySelector("#view canvas") || document.getElementById("c");
    const host = canvas.parentElement;
    host.style.cssText =
      "position:fixed!important;inset:0!important;width:1280px!important;height:720px!important;display:block!important;max-width:none!important";
    window.dispatchEvent(new Event("resize"));
    window.next();
    if (window.__viewer) {
      const scrub = document.getElementById("scrub");
      scrub.dispatchEvent(new Event("input"));
    }
    window.art = canvas;
    return [
      canvas.width,
      canvas.height,
      window.SCENARIO?.meta.marks.half_start,
      window.SCENARIO?.meta.marks.deal_start,
      window.SCENARIO?.meta.marks.cleanup_start,
      !!window.__view,
    ];
  });
  console.log(id, meta);
  const frames = process.argv[2] === "preview" ? 1 : 144;
  const start = Date.now();
  for (let i = 0; i < frames; i++) {
    const img = await p.evaluate(
      ({ n, i, meta, name, title, desc }) => {
        const u = i / 24,
          close = u >= 3;
        if (window.__viewer) {
          let t = close
            ? meta[2] + 0.01 + (u - 3) * [0.34, 0.31, 0.235, 0.31][n]
            : meta[3] + 0.1 + u * 0.72;
          window.__viewer.seek(t);
          window.next();
        } else {
          let a = [0.5, 0.4, 0.3, 0.5][n - 4];
          let o = close
            ? [
                { cam: "kesit", shell: true, t: 0.62 + (u - 3) * 0.25 },
                { cam: "takip", shell: true, t: 1.55 + (u - 3) * 0.23 },
                { cam: "alt", x: true, t: 0.3 + (u - 3) * 0.64 },
                { cam: "ust", t: 11.42 + (u - 3) * 0.85 },
              ][n - 4]
            : { cam: "genel", t: a + u * (n === 5 ? 0.63 : 0.9) };
          window.__view(o);
        }
        const c = (window.output ??= document.createElement("canvas"));
        c.width = 1280;
        c.height = 720;
        const x = c.getContext("2d");
        const g = x.createRadialGradient(640, 320, 0, 640, 320, 760);
        g.addColorStop(0, "#3b4855");
        g.addColorStop(1, "#111923");
        x.fillStyle = g;
        x.fillRect(0, 0, 1280, 720);
        x.drawImage(window.art, 0, -38, 1280, 720);
        x.fillStyle = "#0c1522ed";
        x.fillRect(0, 620, 1280, 100);
        x.fillRect(24, 22, 195, 40);
        x.fillStyle = "#f9b665";
        x.font = "bold 17px Arial";
        x.fillText("DEALER TWIN    0" + (n + 1) + " / 08", 38, 48);
        x.font = "bold 28px Arial";
        x.fillText(name, 34, 662);
        x.fillStyle = "white";
        x.fillText(
          "  /  " + (n === 7 && close ? "Yarım halka" : title),
          34 + x.measureText(name).width,
          662,
        );
        x.fillStyle = "#d2dde8";
        x.font = "22px Arial";
        x.fillText(
          n === 7 && close
            ? "Halka keçeye iner ve kartları tek geçişte sağdaki açıklığa sürer."
            : desc,
          34,
          697,
        );
        x.font = "bold 15px Arial";
        x.fillStyle = "#aec3d6";
        x.textAlign = "right";
        x.fillText(
          "3D SİMÜLASYON   /   " + (close ? "DETAY" : "GENEL"),
          1244,
          663,
        );
        x.fillStyle = "#f9b665";
        x.fillRect(0, 618, (1280 * (i + 1)) / 144, 3);
        return c.toDataURL("image/jpeg", 0.93).split(",")[1];
      },
      { n, i: frames === 1 ? 101 : i, meta, name, title, desc },
    );
    fs.writeFileSync(
      "out/movie/" +
        (frames === 1
          ? "prev" + n
          : "f" + String(144 * n + i).padStart(4, "0")) +
        ".jpg",
      Buffer.from(img, "base64"),
    );
  }
  console.log(id, Date.now() - start);
  await p.close();
}
try {
  for (const n of chapters.keys()) await chapter(n);
} finally {
  await browser.close();
}
if (process.argv[2] !== "preview") {
  const tags = chapters.map(
    ([, name, title], i) =>
      "[CHAPTER]\nTIMEBASE=1/1000\nSTART=" +
      6000 * i +
      "\nEND=" +
      6000 * (i + 1) +
      "\ntitle=" +
      name +
      " · " +
      title +
      "\n",
  );
  fs.writeFileSync(
    "out/movie/chapters.ffmeta",
    ";FFMETADATA1\ntitle=Dealer Twin • Sekiz tasarım\n" + tags.join(""),
  );
  execFileSync("ffmpeg", [
    "-y",
    "-v",
    "error",
    "-framerate",
    "24",
    "-i",
    "out/movie/f%04d.jpg",
    "-i",
    "out/movie/chapters.ffmeta",
    "-map_metadata",
    "1",
    "-map_chapters",
    "1",
    "-frames:v",
    "1152",
    "-c:v",
    "libx264",
    "-pix_fmt",
    "yuv420p",
    "-crf",
    "17",
    "-movflags",
    "+faststart",
    "out/exports/Dealer-Twin-8-Tasarim.mp4",
  ]);
}
