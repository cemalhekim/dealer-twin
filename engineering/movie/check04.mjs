import { chromium } from "playwright-core";
import { pathToFileURL } from "node:url";
import assert from "node:assert/strict";
const b = await chromium.launch({
  executablePath:
    process.env.CHROME ||
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
  args: ["--enable-webgl", "--enable-unsafe-swiftshader"],
});
try {
  const p = await b.newPage({ viewport: { width: 1440, height: 880 } });
  const errors = [];
  p.on("pageerror", (e) => errors.push(e.message));
  await p.goto(pathToFileURL("out/exports/Hibrit-04.html").href + "#still");
  await p.waitForFunction(() => window.__world?.S);
  for (const s of ["cam", "jam", "belt", "packet", "cam"]) {
    await p.click('#scen button[data-k="' + s + '"]');
    const result = await p.evaluate((s) => {
      const S = window.__world.S;
      if (s !== S.k) throw Error("wrong mode");
      const sample = (t) => {
        window.__view({ t });
        return S.cards.map((c) => {
          if (!c.mesh.visible || !c.pos.every(Number.isFinite))
            throw Error("dropped mesh");
          const x = [],
            y = [];
          for (let i = 0; i < 16; i++) {
            x.push(1000 * c.pos[3 * i]);
            y.push(1000 * c.pos[3 * i + 1]);
          }
          return {
            x: (Math.min(...x) + Math.max(...x)) / 2,
            y: (Math.min(...y) + Math.max(...y)) / 2,
            w: Math.max(...x) - Math.min(...x),
            h: Math.max(...y) - Math.min(...y),
            z: 1000 * c.pos[2],
            up: c.nor[2] > 0.999,
          };
        });
      };
      const end = sample(S.T);
      sample(0.16);
      if (JSON.stringify(sample(S.T)) !== JSON.stringify(end))
        throw Error("unstable seek");
      const z = end.map((q) => q.z).sort((a, b) => a - b);
      return {
        count: end.length,
        inside: end.filter(
          (q) =>
            q.up &&
            q.w <= 91 &&
            q.h <= 67 &&
            Math.abs(q.x - (s === "packet" ? 530 : 535)) < 0.1 &&
            Math.abs(q.y - ({ packet: -125, belt: -390 }[s] ?? -147)) < 0.1,
        ).length,
        spacing: z.every((v, i) => !i || Math.abs(v - z[i - 1] - 0.3) < 0.001),
      };
    }, s);
    console.log(s, result);
    assert.equal(result.count, 33);
    assert.equal(result.inside, s === "jam" ? 1 : 33);
    assert.ok(result.spacing);
  }
  for (const s of ["belt", "packet", "cam", "jam"]) {
    await p.click('#tabs button[data-k="' + s + '"]');
    assert.equal(await p.evaluate(() => window.__world.S.k), s);
  }
  assert.deepEqual(errors, []);
} finally {
  await b.close();
}
