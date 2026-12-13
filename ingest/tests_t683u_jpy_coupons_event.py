"""t683u (JPY) · coupons_jgb_net es una serie de eventos (solo hay dato los días de pago de cupón): marcada «daily» salía stale/retenida entre pagos
(último dato 2026-12-01 el 13-dic) aunque el próximo pago ya consta en jgb_coupons_net_ahead. Con próximo pago conocido está al día; sin él
no se fuerza nada (sigue la regla de antes). Entradas fijas (t634u), fechas dentro del fixture, sin dato vivo."""
from __future__ import annotations

import copy
import json
import os
import sys
import unittest

from . import blocks_jpy_v04 as B

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CFG = json.load(open(os.path.join(ROOT, "config", "jpy.json"), encoding="utf-8"))
NI = {"coupons_jgb_net": [("2026-11-20", 50.0), ("2026-12-01", 120.0)], "jgb_coupons_net_ahead": [("2026-12-21", 80.0)],
      "net_issuance_private_daily": [("2026-12-10", 1.0)]}


def _run(ni):
    blk = {"derived": {}, "series": {}, "signals": {}}
    B.enrich_fiscal(blk, copy.deepcopy(CFG), {}, copy.deepcopy(ni), None, None, {})
    return blk["derived"]["coupons_jgb_net"]


class JpyCouponsEvent(unittest.TestCase):
    def test_con_proximo_pago_esta_al_dia(self):
        e = _run(NI)
        self.assertEqual((e["status"], e["calendar_status"]), ("fresh", "fresh"))
        self.assertEqual(e["next_publication"], "2026-12-21")
        self.assertEqual(e["date"], "2026-12-01")
        self.assertEqual(e["value"], 120.0)  # el dato no cambia

    def test_sin_proximo_pago_no_se_fuerza(self):
        ni = dict(NI)
        ni["jgb_coupons_net_ahead"] = []
        e = _run(ni)
        self.assertNotEqual(e["calendar_status"], "fresh")


def main() -> int:
    r = unittest.TextTestRunner(verbosity=1).run(unittest.defaultTestLoader.loadTestsFromTestCase(JpyCouponsEvent))
    return 0 if r.wasSuccessful() else 1


if __name__ == "__main__":
    sys.exit(main())
