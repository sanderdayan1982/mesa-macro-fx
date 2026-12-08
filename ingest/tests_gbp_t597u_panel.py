"""Chromium coverage of the generated English GBP command center."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import re
import unittest

from .tests_nzd_t557u_panel import RAW, TABS, scan
from tools.panel_src.build_gbp_panel import build

ROOT = Path(__file__).resolve().parents[1]


class Panel(unittest.TestCase):
    def test_builder_is_idempotent(self):
        panel = (ROOT / "gbp/index.html").read_text(encoding="utf-8")
        self.assertEqual(panel, build())
        self.assertNotIn("CALIDAD", panel)
        self.assertNotIn("⌂ MESA", panel)

    def test_all_tabs_and_funding_chart(self):
        from playwright.sync_api import sync_playwright

        handler = partial(SimpleHTTPRequestHandler, directory=ROOT)
        with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server, sync_playwright() as driver:
            thread = Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                browser = driver.chromium.launch(headless=True)
                page = browser.new_page(viewport={"width": 1440, "height": 950})
                errors = []
                page.on("pageerror", lambda error: errors.append(str(error)))

                def reply(route):
                    suffix = route.request.url.split("/main/", 1)[1].split("?", 1)[0]
                    path = ROOT / suffix
                    if path.is_file():
                        route.fulfill(path=path, headers={"content-type": "application/json", "access-control-allow-origin": "*"})
                    else:
                        route.fulfill(status=404)

                page.route(RAW + "**", reply)
                page.goto(f"http://127.0.0.1:{server.server_address[1]}/gbp/index.html")
                page.wait_for_function("() => document.getElementById('regimePill').textContent !== 'LOADING'")
                rendered = {}
                for tab in TABS:
                    page.locator(f'[data-tab="{tab}"]').click()
                    pane = page.locator(f"#sec-{tab}")
                    self.assertTrue(pane.is_visible(), tab)
                    rendered[tab] = pane.inner_text()
                    self.assertTrue(rendered[tab].strip(), tab)
                self.assertFalse(errors, errors)
                self.assertEqual(scan(rendered), [])
                self.assertIsNone(re.search(r"\b(STALE|DEGRADED|PROXY|SAFE)\b", "\n".join(rendered.values()), re.I))
                page.locator('[data-tab="command"]').click()
                funding = page.locator('[data-metric="rates.funding_stress_5d"]')
                self.assertGreater(funding.locator(".last5pt").count(), 0)
                self.assertGreaterEqual(funding.locator(".hc-t").first.evaluate("(x) => parseFloat(getComputedStyle(x).fontSize)"), 10)
                band = page.locator('[data-metric="rates.band_position"]')
                self.assertEqual(band.locator(".band-low").count(), 2)
                self.assertEqual(band.locator(".band[data-level=watch]").count(), 1)
                self.assertEqual(band.locator(".band[data-level=stress]").count(), 1)
                self.assertIn("Price transmission", rendered["command"])
                self.assertIn("WITHHELD SERIES", rendered["system"].upper())
                self.assertIn("No operations scheduled (paused", rendered["calendar"])
                sonia = page.locator('[data-metric="rates.overnight_rate"]')
                self.assertIn("Reference date", sonia.inner_text())
                for tab in TABS:
                    print("GBP " + tab.upper())
                browser.close()
            finally:
                server.shutdown()
                thread.join()


if __name__ == "__main__":
    unittest.main()
