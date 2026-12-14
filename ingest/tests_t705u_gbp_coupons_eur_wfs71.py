"""t705u · (1) GBP coupons_private_paid es una serie de eventos (solo hay fila en las fechas de pago): como «daily» salía stale/retenida entre pagos
(último pago 2026-12-07 el 14-dic) sin que el calendario debiera ningún pago. Con el calendario «step» (dmo_coupon_event) está al día con su fecha real.
(2) EUR: fetch_eur._ids() descarta los ids con «:»; WFS71:APP/PEPP/TOTAL no se recargaban del historial en las lanes que no son weekly_tue y las 3 series
semanales salían «unavailable». Entradas fijas (t634u), sin dato vivo."""
from __future__ import annotations

import copy
import json
import os
import re
import sys
import unittest

from . import blocks_gbp_v04 as B
from . import run as R

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CFG = json.load(open(os.path.join(ROOT, "config", "gbp.json"), encoding="utf-8"))
ISS = {"coupons_private_paid": [("2026-10-07", 4407.473), ("2026-12-07", 5157.583)],
       "net_issuance_private_daily": [("2026-12-10", 1.0), ("2026-12-11", 1.0)]}


class GbpCouponsEvent(unittest.TestCase):
    def test_entre_pagos_esta_al_dia(self):
        blk = {"derived": {}, "series": {}, "signals": {}, "source_health": {}}
        B.enrich_fiscal(blk, copy.deepcopy(CFG), copy.deepcopy(ISS), {}, {}, [])
        e = blk["derived"]["coupons_private_paid"]
        self.assertEqual((e["status"], e["calendar_status"], e["frequency"]), ("fresh", "fresh", "event"))
        self.assertEqual((e["date"], e["value"]), ("2026-12-07", 5157.583))  # el dato no cambia

    def test_el_resto_de_derivadas_sigue_diaria(self):
        blk = {"derived": {}, "series": {}, "signals": {}, "source_health": {}}
        B.enrich_fiscal(blk, copy.deepcopy(CFG), copy.deepcopy(ISS), {}, {}, [])
        self.assertEqual(blk["derived"]["net_issuance_private_daily"]["frequency"], "daily")


class EurWfs71FromHistory(unittest.TestCase):
    def test_historial_recarga_las_tres_patas(self):
        import tempfile
        d = tempfile.mkdtemp()
        for n, v in (("WFS71_APP", 1988700.0), ("WFS71_PEPP", 1245100.0), ("WFS71_TOTAL", 3233800.0)):
            open(os.path.join(d, n + ".csv"), "w").write("date,%s\n2026-12-04,%s\n" % (n.replace("_", ":", 1), v))
        got = R._merge_hist_named(d, {}, ["WFS71:APP", "WFS71:PEPP", "WFS71:TOTAL"])
        self.assertEqual({k: v[-1] for k, v in got.items()},
                         {"WFS71:APP": ("2026-12-04", 1988700.0), "WFS71:PEPP": ("2026-12-04", 1245100.0), "WFS71:TOTAL": ("2026-12-04", 3233800.0)})

    def test_fetch_eur_pide_las_tres_patas_al_historial(self):
        src = open(os.path.join(ROOT, "ingest", "run.py"), encoding="utf-8").read()
        m = re.search(r'for i in \("WFS71:APP", "WFS71:PEPP", "WFS71:TOTAL"\) if i not in data', src)
        self.assertIsNotNone(m)


def main() -> int:
    s = unittest.TestSuite()
    for c in (GbpCouponsEvent, EurWfs71FromHistory):
        s.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(c))
    return 0 if unittest.TextTestRunner(verbosity=1).run(s).wasSuccessful() else 1


if __name__ == "__main__":
    sys.exit(main())
