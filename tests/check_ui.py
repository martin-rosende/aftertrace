"""Run against the installed package with Playwright and Chrome."""

from pathlib import Path
from tempfile import TemporaryDirectory

from playwright.sync_api import sync_playwright

from aftertrace.cli import demo, render

with TemporaryDirectory() as folder, sync_playwright() as pw:
    path = Path(folder) / "replay.html"
    path.write_text(render(demo()), encoding="utf-8")
    browser = pw.chromium.launch(channel="chrome")
    for width in (1440, 1024, 820, 768, 390, 320):
        page = browser.new_page(
            viewport={"width": width, "height": 900}, reduced_motion="reduce"
        )
        errors = []
        page.on("pageerror", lambda e, errors=errors: errors.append(str(e)))
        page.on(
            "request",
            lambda r, errors=errors: (
                errors.append("network request")
                if not r.url.startswith("file:")
                else None
            ),
        )
        page.goto(path.as_uri())
        assert page.locator(".track").count() == 3
        assert page.locator(".plot svg").count() == 2
        assert page.evaluate("document.documentElement.scrollWidth") <= width
        assert page.locator("#state").inner_text() == "running"
        page.locator("#jump").click()
        assert page.locator("#clock").inner_text() == "2.00s"
        page.locator("#metric").click()
        page.locator(".track").nth(1).click()
        assert page.locator("#inspect").inner_text() == "Worker 01"
        assert page.locator("#state").inner_text() == "ended"
        page.locator("#play").click()
        page.wait_for_function("document.querySelector('#clock').value !== '2.00s'")
        page.locator("#play").click()
        assert not errors, errors
        print("PASS", width)
        page.close()
    browser.close()
