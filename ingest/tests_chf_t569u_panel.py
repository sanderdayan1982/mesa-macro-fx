"""Browser coverage for the seven published CHF tabs."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import re
import unittest

from .tests_nzd_t557u_panel import RAW, TABS, scan
from tools.panel_src.build_chf_panel import build

ROOT = Path(__file__).resolve().parents[1]


class Panel(unittest.TestCase):
    def test_generated_html_is_reproducible(self):
        html = (ROOT / "chf/index.html").read_text(encoding="utf-8")
        self.assertEqual(html, build())
        self.assertNotIn("intervention", html.lower())

    def test_all_tabs_in_chromium(self):
        from playwright.sync_api import sync_playwright

        handler = partial(SimpleHTTPRequestHandler, directory=ROOT)
        handler.func.log_message = lambda *args: None
        with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server, sync_playwright() as driver:
            thread = Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                browser = driver.chromium.launch(headless=True)
                page = browser.new_page(viewport={"width": 1500, "height": 1000})
                errors = []
                page.on("pageerror", lambda error: errors.append(str(error)))

                def route(request):
                    relative = request.request.url.split("/main/", 1)[1].split("?", 1)[0]
                    path = ROOT / relative
                    if path.is_file():
                        request.fulfill(path=path, headers={"content-type": "application/json", "access-control-allow-origin": "*"})
                    else:
                        request.fulfill(status=404)

                page.route(RAW + "**", route)
                page.goto(f"http://127.0.0.1:{server.server_address[1]}/chf/index.html")
                page.wait_for_function("() => document.getElementById('regimePill').textContent !== 'LOADING'")
                rendered = {}
                for tab in TABS:
                    page.locator(f'[data-tab="{tab}"]').click()
                    pane = page.locator(f"#sec-{tab}")
                    self.assertTrue(pane.is_visible(), tab)
                    rendered[tab] = pane.inner_text()
                    self.assertTrue(rendered[tab].strip(), tab)
                    print(f"CHF {tab.upper()}")
                self.assertEqual(scan(rendered), [])
                self.assertFalse(errors, errors)
                self.assertIsNone(re.search(r"\b(STALE|DEGRADED|PROXY|SAFE)\b", "\n".join(rendered.values()), re.I))
                page.locator('[data-tab="command"]').click()
                market = page.locator('[data-metric="rates.funding_stress"]')
                self.assertGreater(market.locator(".hchart .last5pt").count(), 0)
                self.assertGreaterEqual(market.locator(".hc-t").first.evaluate("(x) => parseFloat(getComputedStyle(x).fontSize)"), 10)
                self.assertEqual(market.locator(".era-marker").count(), 3)
                self.assertIn("approximation", rendered["command"])
                probe = page.evaluate("""() => {
                    const h={dates:['2026-01-01','2026-01-02','2026-02-19','2026-02-20','2026-02-23'],values:[1,null,2,3,4]};
                    const own={history:h,chart:{momentum:'GAINING'},thresholds:{levels:{range_low:'text',range_high:'text'}}};
                    const regular=hchart(own), event=hchart({...own,chart:{event_series:true}});
                    return [regular.includes('data-gaps="2"'),event.includes('data-gaps="1"'),!/NaN/.test(regular)];
                }""")
                self.assertEqual(probe, [True, True, True])
                browser.close()
            finally:
                server.shutdown()
                thread.join()


if __name__ == "__main__":
    unittest.main()
