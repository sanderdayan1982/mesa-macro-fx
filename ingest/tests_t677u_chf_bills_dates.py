"""t677u punto 4 · orden de Sander 13-dic-2026: SNB Bills retenidas desde el 03-12 (snb_bills_28d_yield, snb_bills_long_yield,
bills_yield_minus_saron_bps). Causa nuestra: el SNB publicó la subasta del 10-dic-2026 en
https://www.snb.ch/public/asset/en/www-snb-ch/publications/financial-markets/snb_bills_res/publications0_en/snb_bills_res.n.pdf
(leído el 13-dic-2026: 28 días −0,054 %, 84 días −0,051 %) con vencimientos sin cero a la izquierda («11.1.2027», «8.3.2027») y
_date (date.fromisoformat) lanzaba ValueError: todo el informe caía. Fixture fija: ingest/fixtures/t677u/snb_bills_res_2026-12-13.txt (t634u)."""
from __future__ import annotations

import sys
import unittest
from datetime import date
from pathlib import Path

from .providers_chf import SnbDailyOperationsProvider as P

FIX = Path(__file__).resolve().parent / "fixtures" / "t677u" / "snb_bills_res_2026-12-13.txt"


class ChfBillsDates(unittest.TestCase):
    def test_unpadded_dates(self):
        self.assertEqual(P._date("11.1.2027"), date(2027, 1, 11))
        self.assertEqual(P._date("8.3.2027"), date(2027, 3, 8))
        self.assertEqual(P._date("04.01.2027"), date(2027, 1, 4))
        with self.assertRaises(ValueError):
            P._date("31.2.2027")

    def test_10_december_auctions_parse(self):
        rows = P.bills(FIX.read_text(encoding="utf-8"))
        dec10 = {(r["term_days"], r["yield_pct"], r["maturity_date"]) for r in rows if r["date"] == "2026-12-10"}
        self.assertEqual(dec10, {(28, -0.054, "2027-01-11"), (84, -0.051, "2027-03-08")})


def main() -> int:
    r = unittest.TextTestRunner(verbosity=1).run(unittest.defaultTestLoader.loadTestsFromTestCase(ChfBillsDates))
    return 0 if r.wasSuccessful() else 1


if __name__ == "__main__":
    sys.exit(main())
