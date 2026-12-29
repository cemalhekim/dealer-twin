"""Offline smoke test for the published English viewer."""

from pathlib import Path
from playwright.sync_api import sync_playwright
import re

viewer = Path(__file__).resolve().parents[2] / "out/exports/VINGT-Player.html"
source = viewer.read_text()
assert not re.search(r"astra|04-[sl]\b", source, re.I)
assert "VINGT LIVE" in source and '<body data-camera="player">' in source
with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="chrome", args=["--enable-unsafe-swiftshader"])
    page = browser.new_context(offline=True).new_page()
    failures = []
    page.on("pageerror", lambda e: failures.append(str(e)))
    page.on(
        "request",
        lambda r: failures.append(r.url) if r.url.startswith("http") else None,
    )
    page.goto(viewer.as_uri())
    page.wait_for_function("window.__viewer !== undefined")
    assert page.locator("html").get_attribute("lang") == "en"
    page.wait_for_function("window.__viewer.t > 0.1")
    assert page.locator("#slowmo").is_visible()
    assert page.locator("#slowmo").get_attribute("aria-pressed") == "false"
    page.locator("#pause").click()
    page.locator("#lobby").click()
    chapters = page.evaluate("window.SCENARIO.captions")
    assert len(chapters) == 12
    assert page.evaluate("""() => {
        const {meta, checks} = window.SCENARIO
        return meta.tabletop && meta.cards.length === 21 && meta.marks.split.total === 1374
            && checks.length === 6 && checks.every(check => check.ok)
    }""")
    for name in ("Overview", "Top", "Section", "Follow", "Labels", "Auto"):
        page.get_by_role("button", name=name, exact=True).click(timeout=3000)
    page.locator("#report").click()
    assert "timing and targets" in page.locator("#results").inner_text().lower()
    page.locator("#close").click()
    for live in (False, True):
        if live:
            page.get_by_role("button", name="Player", exact=True).click()
        for chapter in chapters:
            page.evaluate(
                "t=>window.__viewer.seek(t)", (chapter["t0"] + chapter["t1"]) / 2
            )
            page.wait_for_function(
                "title=>document.getElementById('cap-title').textContent===title",
                arg=chapter["title"],
                timeout=3000,
            )
            text = page.locator("body").inner_text()
            assert not re.search(
                r"[ıİşŞğĞçÇÖöÜü]|Krupiye|Oyuncu|Kart|Lobi|Kazand|Kaybetti|birim|Sen\b",
                text,
            ), text
    page.locator("#slowmo").click()
    page.locator("#replay").click()
    page.locator("#leave").click()
    assert not failures, failures
    browser.close()
    print("Both modes passed offline, 12 chapters each.")
