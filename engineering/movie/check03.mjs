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
  p.on("pageerror", (e) => {
    errors.push(e.message);
    console.log(e.message);
  });
  await p.goto(pathToFileURL("out/exports/Hibrit-03.html").href + "#still");
  for (const s of ["full", "round", "shoe", "split"]) {
    const info = await p.evaluate((s) => {
      window.__view({ s, t: 0 });
      let r = window.__world.S;
      return {
        end: r.T,
        start: r.jobs?.[0].begin,
        flip: r.jobs?.find((q) => q.flip)?.turn,
        last: r.jobs?.at(-1).stacked,
      };
    }, s);
    console.log(s, info);
    if (!info.start) continue;
    for (const [name, cam, t] of [
      ["pick", "istif", info.start + 0.73],
      ["stack", "kaset", info.end],
      ...(info.flip ? [["turn", "kaset", info.flip + 0.15]] : []),
    ]) {
      await p.evaluate((o) => window.__view(o), { cam, t });
      await p.screenshot({ path: "out/h03/" + s + name + ".jpg" });
    }
    const a = await p.evaluate(() => {
      const S = window.__world.S;
      window.__view({ t: S.T });
      const rows = S.cards
        .map((c) => {
          const pos = c.pos;
          for (let v = 0; v < 32; v++) {
            if (
              Math.abs(
                pos[v * 3] - (0.842 + (Math.floor((v % 16) / 2) - 3.5) * 0.009),
              ) > 1e-6 ||
              Math.abs(pos[v * 3 + 1] - (-0.228 + ((v % 2) - 0.5) * 0.088)) >
                1e-6 ||
              Math.abs(c.nor[v * 3 + 2] - (v >= 16 ? -1 : 1)) > 1e-5 ||
              !c.mesh.visible
            )
              throw Error(
                JSON.stringify([
                  v,
                  c.id,
                  pos[v * 3],
                  pos[v * 3 + 1],
                  c.nor[v * 3 + 2],
                  c.mesh.visible,
                ]),
              );
          }
          return pos[2];
        })
        .sort((a, b) => a - b);
      return rows.map((z, i) =>
        Math.abs(z - (-0.11515 - (rows.length - 1 - i) * 0.0003)),
      );
    });
    assert.equal(a.length, s === "full" ? 33 : 19);
    assert.ok(Math.max(...a) < 1e-6, Math.max(...a));
  }
  assert.deepEqual(errors, []);
} finally {
  await b.close();
}
