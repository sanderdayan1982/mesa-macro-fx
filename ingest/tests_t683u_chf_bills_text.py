"""t683u (Sander 13-dic-2026) · texto CHF del boletín: sin dato de vencimientos → «sin dato de vencimientos semanales de SNB Bills»
(antes «vencimientos semanales de SNB Bills por sin dato»). Con dato el texto no cambia. Entradas fijas: ingest/fixtures/t677u/cb_attribution.json (t634u).
El boletín inglés solo existe para CAD y AUD (BUILDERS_EN); CHF no tiene gemelo inglés en el código, así que no hay twin que cambiar."""
from __future__ import annotations

import copy
import json
import os
import sys
import unittest

from . import liquidity_reporter as L

FIX = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures", "t677u", "cb_attribution.json"), encoding="utf-8"))


class ChfBillsText(unittest.TestCase):
    def _out(self, value):
        cb, fi = copy.deepcopy(FIX["chf"]["cb"]), copy.deepcopy(FIX["chf"]["fi"])
        cb["derived"]["bills_maturing_week"] = {"value": value} if value is not None else {"value": None, "status": "unavailable"}
        return L._build_chf(cb, fi, copy.deepcopy(FIX["reg_drain"]))["cb_message"]

    def test_sin_dato(self):
        m = self._out(None)
        self.assertIn("sin dato de vencimientos semanales de SNB Bills", m)
        self.assertNotIn("por sin dato", m)
        self.assertNotIn("SNB Bills por CHF", m)

    def test_con_dato_igual_que_antes(self):
        m = self._out(1500)
        self.assertIn("vencimientos semanales de SNB Bills por CHF 1,50 mm", m)
        self.assertNotIn("sin dato de vencimientos", m)


def main() -> int:
    r = unittest.TextTestRunner(verbosity=1).run(unittest.defaultTestLoader.loadTestsFromTestCase(ChfBillsText))
    return 0 if r.wasSuccessful() else 1


if __name__ == "__main__":
    sys.exit(main())
