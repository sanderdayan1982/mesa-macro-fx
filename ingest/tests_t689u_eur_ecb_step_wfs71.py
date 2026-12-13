"""t689u (EUR) · tipos BCE como serie escalonada (calendario ecb_step) y WFS71:RECON_ILM calculado con reconcile_weekly_vs_ilm.
Entradas fijas (t634u): fechas y cifras dentro del fixture, sin dato vivo. Cifras de la WFS del 08-12-2026 (posición 04-12) e ILM A070100."""
from __future__ import annotations

import json
import os
import sys
import unittest
from datetime import datetime, timezone

from . import blocks_eur as B
from . import quality as Q

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CFG = json.load(open(os.path.join(ROOT, "config", "eur.json"), encoding="utf-8"))
NOW = datetime(2026, 12, 13, 12, 0, tzinfo=timezone.utc)
STEP = [("2026-06-17", 2.25), ("2026-09-16", 2.5)]


class EurEcbStep(unittest.TestCase):
    def test_config_usa_ecb_step(self):
        s = CFG["blocks"]["rates"]["series"]
        self.assertEqual({s[k].get("calendar") for k in ("dfr", "mro_rate", "mlf_rate")}, {"ecb_step"})

    def test_nivel_vigente_no_sale_stale(self):
        fr = Q.freshness("2026-09-16", "daily", CFG, NOW, calendar="ecb_step")
        self.assertEqual(fr["status"], "fresh")
        self.assertEqual(fr["calendar"], "ecb_step")
        self.assertIn("ecb.europa.eu", fr["calendar_url"])
        self.assertEqual(Q.freshness("2026-09-16", "daily", CFG, NOW)["status"], "stale")  # sin calendario: el falso stale de antes

    def test_entries_rates(self):
        data = {CFG["blocks"]["rates"]["series"][k]["id"]: STEP for k in ("dfr", "mro_rate", "mlf_rate")}
        E = B._entries(CFG, "rates", data, "percent", {}, {})
        for k in ("dfr", "mro_rate", "mlf_rate"):
            self.assertIn(E[k]["calendar_status"], ("fresh",))
            self.assertEqual((E[k]["value"], E[k]["date"]), (2.5, "2026-09-16"))  # el dato no cambia


class EurWfs71Recon(unittest.TestCase):
    B_CB = CFG["blocks"]["central_bank"]

    def test_misma_semana(self):
        data = {"WFS71:TOTAL": [("2026-11-27", 3244700.0), ("2026-12-04", 3233800.0)],
                "ILM.W.U2.C.A070100.U2.EUR": [("2026-11-27", 3244683.0), ("2026-12-04", 3233883.0)]}
        out = B._with_wfs71_recon(data, self.B_CB)
        self.assertEqual(out["WFS71:RECON_ILM"], [("2026-11-27", 17.0), ("2026-12-04", -83.0)])
        self.assertNotIn("WFS71:RECON_ILM", data)  # no muta la entrada

    def test_falta_una_pata_sin_dato_nunca_cero(self):
        data = {"WFS71:TOTAL": [("2026-12-04", 3233800.0)], "ILM.W.U2.C.A070100.U2.EUR": [("2026-11-27", 3244683.0)]}
        out = B._with_wfs71_recon(data, self.B_CB)
        self.assertNotIn("WFS71:RECON_ILM", out)
        out = B._with_wfs71_recon({"ILM.W.U2.C.A070100.U2.EUR": [("2026-12-04", 1.0)]}, self.B_CB)
        self.assertNotIn("WFS71:RECON_ILM", out)


def main() -> int:
    s = unittest.TestSuite()
    for c in (EurEcbStep, EurWfs71Recon):
        s.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(c))
    return 0 if unittest.TextTestRunner(verbosity=1).run(s).wasSuccessful() else 1


if __name__ == "__main__":
    sys.exit(main())
