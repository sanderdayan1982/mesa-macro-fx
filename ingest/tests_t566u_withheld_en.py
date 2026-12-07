"""Bilingual retention records produced even without an English panel."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from . import blocks_aud, funding_nzd
from . import publish_clean as PC
from . import texts_en as TE
from .blocks import target_coherence


ROOT = Path(__file__).resolve().parents[1]


def _funding_entry():
    cfg = json.loads((ROOT / "config/nzd.json").read_text())
    spec = cfg["blocks"]["rates"]["funding_stress"]
    rows = [
        {"date": "2026-12-03", "mean5_bps": 0.0, "obs_in_window": 5, "level": "SAFE"},
        {"date": "2026-12-04", "mean5_bps": None},
    ]
    return funding_nzd.entry(spec, rows)


def _open_repo(data):
    cfg = json.loads((ROOT / "config/aud.json").read_text())
    block = blocks_aud.build_central_bank(cfg, {"AESAT": [("2026-12-04", 80)]} | data)
    return block["series"]["sf_repos_surplus_rate"]


class WithheldEnglishTest(unittest.TestCase):
    def test_publication(self):
        cases = [
            ({"status": "stale", "date": "2026-11-30"}, "latest observation 2026-11-30"),
            ({"status": "fresh", "calendar_status": "stale", "next_publication": "2026-12-07"},
             "next release expected 2026-12-07"),
            ({"status": "unavailable"}, "no data from the source"),
            ({"status": "degraded"}, "source failure"),
            ({"status": "incoherent"}, "inconsistent with the target"),
            ({"status": "incoherent", "coherence": target_coherence(
                {"spread_bps": 200}, [("2026-12-02", 4.45)], [("2026-12-01", 2.50)])},
             "4.45 with target 2.50"),
            ({"status": "proxy"}, "unapproved proxy"),
            ({"status": "pending"}, "status pending"),
            (_funding_entry(), "overnight observations"),
            (_open_repo({}), "column AORRLFCRT was missing"),
            (_open_repo({"AORRLFCRT": [("2026-08-31", 3868)]}), "the cell has been empty"),
            (_open_repo({"AORRLFCRT": []}), "is blank throughout the window"),
        ]
        cfg = {"publish_rule": {"vote_inputs": {"rates": ["absent"]}}}
        blocks = {"rates": {"series": {
            str(i): {"label": "Funding rate", **entry} for i, (entry, _) in enumerate(cases)
        }, "signals": {"label": "NORMAL"}}}
        quality = {"generated_at": "2026-12-07"}
        with TemporaryDirectory() as root:
            PC.publish(cfg, blocks, quality, root, "usd", PC.vote_gate(cfg, blocks))

        self.assertEqual(len(quality["withheld"]), len(cases))
        self.assertEqual(len(quality["retenidas"]), len(cases) + 1)
        for withheld, retained, (_, expected) in zip(quality["withheld"], quality["retenidas"], cases):
            with self.subTest(key=withheld["key"]):
                reason = withheld["cause_en"]
                self.assertTrue(reason.strip())
                self.assertIn(expected, reason)
                self.assertFalse(TE.looks_spanish(reason))
                self.assertEqual(retained["causa_en"], reason)
                self.assertTrue(withheld["label_en"].strip())
                self.assertFalse(TE.looks_spanish(withheld["label_en"]))
                self.assertEqual(retained["serie_en"], withheld["label_en"])
                self.assertEqual(retained["capa_en"], "4 · Rates")
        self.assertIn("no data from the source", quality["retenidas"][-1]["causa_en"])
        self.assertEqual(quality["retenidas"][-1]["serie_en"], "absent")


if __name__ == "__main__":
    unittest.main()
