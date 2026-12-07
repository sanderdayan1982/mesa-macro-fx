"""JPY t581u checks against saved primary-source inputs."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from . import ops_jpy as J
from .providers_jpy import BojDailyCabProvider, xlsx_cells

ROOT = Path(__file__).resolve().parents[1]
FIX = ROOT / "ingest" / "fixtures" / "t581u"
CONFIG = json.loads((ROOT / "config" / "jpy.json").read_text())


class DailyReleaseTests(unittest.TestCase):
    def test_definitive_signs(self):
        fixture = FIX / "jd20261203.xlsx"
        parsed = J.parse_daily_file(fixture.read_bytes(), fixture.name)
        selected, missing, _ = BojDailyCabProvider.extract(xlsx_cells(fixture.read_bytes()), "H")
        self.assertEqual(parsed["date"], "2026-12-03")
        self.assertEqual(missing, [])
        for key, expected in {"banknotes": -700, "treasury": 6300, "net_change": 7800, "mbase": 5140000}.items():
            self.assertEqual(parsed["final"][key], expected)
            self.assertEqual(selected[key], expected)
        self.assertIsNone(parsed["proj"]["mbase"])
        self.assertIsNone(parsed["prov"]["mbase"])

    def test_archive_accepts_only_definitive_observations(self):
        jd = J.parse_daily_file((FIX / "jd20261203.xlsx").read_bytes(), "jd20261203.xlsx")
        old_fixtures = ROOT / "fixtures" / "jpy_hist"
        previews = [J.parse_daily_file((old_fixtures / name).read_bytes(), name)
                    for name in ("jx20260910.xlsx", "jp20260911.xlsx")]
        with tempfile.TemporaryDirectory() as tmp:
            archive = str(Path(tmp) / "archive.csv")
            J.merge_daily_archive(archive, previews)
            rows = J.merge_daily_archive(archive, [jd, *previews], final_only=True)
            self.assertEqual([(r["date"], r["version"]) for r in rows], [("2026-12-03", "final")])
            self.assertEqual(J.merge_daily_archive(archive, [jd], final_only=True), rows)

    def test_release_clock_handles_weekend_holiday_and_month_end(self):
        self.assertEqual(J.daily_release_at("2026-11-02", "jd", CONFIG), "2026-11-04T10:00:00+09:00")
        self.assertEqual(J.daily_release_at("2026-11-30", "jx", CONFIG), "2026-11-30T19:00:00+09:00")
        self.assertEqual(J.daily_release_at("2026-12-01", "jp", CONFIG), "2026-11-30T19:00:00+09:00")
        self.assertEqual(J.daily_release_at("2027-01-04", "jp", CONFIG), "2026-12-30T18:00:00+09:00")

    def test_only_live_boj_urls(self):
        source = CONFIG["sources"]["boj_daily_cab"]
        for kind in ("jd", "jx", "jp"):
            fetched = BojDailyCabProvider(source["url_final"].split("jd/")[0]).url(kind, "2026-12-03")
            self.assertTrue(fetched.startswith(source["index"].replace("index.htm", "d_release/")))
        obsolete = "www" + "3.boj.or.jp"
        code_roots = (ROOT / "ingest", ROOT / "tools", ROOT / ".github")
        for directory in code_roots:
            for path in directory.rglob("*"):
                if path.suffix in {".py", ".sh", ".js", ".yml", ".yaml"}:
                    self.assertNotIn(obsolete, path.read_text(encoding="utf-8"), str(path))
        self.assertNotIn(obsolete, json.dumps(source))


if __name__ == "__main__":
    unittest.main()
