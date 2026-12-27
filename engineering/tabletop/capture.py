"""Rebuild report views using the recorded 04-S replay and the report-only feed model."""

import base64, subprocess, sys
from pathlib import Path
from playwright.sync_api import sync_playwright

here = Path(__file__).resolve().parent
root = here.parents[1]
src = root / "gripper3d/src"
html = (root / "out/exports/ASTRA-Blackjack.html").read_text().rsplit("<script>", 1)[0]
js = (
    (src / "main.js").read_text().replace("requestAnimationFrame(loop);", "")
    + "\n"
    + (here / "views.js").read_text()
)
bundle = subprocess.check_output(
    ["../node_modules/.bin/esbuild", "--bundle", "--minify"], input=js.encode(), cwd=src
).decode()
dest = root / "output/pdf/views"
dest.mkdir(exist_ok=True)
with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="chrome", args=["--enable-unsafe-swiftshader"])
    page = browser.new_page()
    page.on("pageerror", lambda e: print(e))
    page.set_content(html + "</body></html>")
    page.evaluate(bundle)
    for name in page.evaluate("Object.keys(views)"):
        if len(sys.argv) > 1 and name not in sys.argv[1:]:
            continue
        data = page.evaluate("name=>views[name]()", name)
        (dest / (name + ".jpg")).write_bytes(base64.b64decode(data.split(",")[1]))
    if len(sys.argv) == 1 or "player" in sys.argv[1:]:
        live = browser.new_page(
            viewport={"width": 840, "height": 560}, device_scale_factor=2
        )
        replay = root / "out/exports/ASTRA-Blackjack.html"
        live.goto(replay.as_uri() + "?cam=player&t=10.6")
        live.wait_for_function("window.__viewer?.t === 10.6")
        live.evaluate("document.fonts.ready")
        live.evaluate(
            "new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>r(true))))"
        )
        live.screenshot(path=dest / "player.jpg", quality=95)
    browser.close()
