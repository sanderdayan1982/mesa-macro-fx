"""t677u punto 1 · orden de Sander 13-dic-2026: atribución MMT de la línea del banco central (USD, EUR, GBP, CAD, AUD, CHF).

Las reservas cambian por el BC, el Tesoro y los factores autónomos: su subida no significa que el BC inyecte. Con el régimen de la capa
BC en DRAIN y las reservas al alza, el texto no puede decir «inyecta» (ni «injects» en la gemela inglesa). Sin régimen, el verbo sale
solo de las operaciones propias del BC. El cambio total va como hecho neutro «(CB + Tesoro + autónomos)». Votos, regímenes y cb_direction
no cambian (cb_direction sigue saliendo de _bulletin). Entradas fijas: ingest/fixtures/t677u/cb_attribution.json (t634u)."""
from __future__ import annotations

import copy
import json
import os
import re
import sys
import unittest

from . import liquidity_reporter as L

FIX = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures", "t677u", "cb_attribution.json"), encoding="utf-8"))
ES = {"usd": L._build_usd, "eur": L._build_eur, "gbp": L._build_gbp, "cad": L._build_cad, "aud": L._build_aud, "chf": L._build_chf}
EN = {"cad": L._build_cad_en, "aud": L._build_aud_en}
INJECT_ES = re.compile(r"\binyect|\binyecta", re.I)
INJECT_EN = re.compile(r"\binject", re.I)


class CbAttribution(unittest.TestCase):
    def _io(self, c):
        return copy.deepcopy(FIX[c]["cb"]), copy.deepcopy(FIX[c]["fi"])

    def test_drain_regime_reserves_up_never_inyecta_es(self):
        for c, build in ES.items():
            cb, fi = self._io(c)
            out = build(cb, fi, copy.deepcopy(FIX["reg_drain"]))
            with self.subTest(ccy=c):
                self.assertNotRegex(out["cb_message"], INJECT_ES, out["cb_message"])
                self.assertIn("(régimen confirmado de la capa BC: DRAIN", out["cb_message"])
                self.assertIn("CB + Tesoro + autónomos", out["cb_message"])
                self.assertEqual(out["cb_direction"], "DRAIN")  # _bulletin, sin cambios
                self.assertEqual(out["cb_direction_source"], "regime_confirmed")

    def test_drain_regime_reserves_up_never_injects_en(self):
        for c, build in EN.items():
            cb, fi = self._io(c)
            out = build(cb, fi, copy.deepcopy(FIX["reg_drain"]))
            with self.subTest(ccy=c):
                self.assertNotRegex(out["cb_message"], INJECT_EN, out["cb_message"])
                self.assertIn("confirmed central-bank layer regime: DRAIN", out["cb_message"])
                self.assertIn("CB + Treasury + autonomous factors", out["cb_message"])
        # GBP en vivo (t597u): el verbo ya sale solo del régimen; con DRAIN dice «drains»/«drena», nunca «inject»/«inyecta»
        cb = {"series": {"str_net_flow": {"value": 4800.0, "date": "2026-12-10", "status": "fresh", "frequency": "daily", "unit": "GBP millions",
                                          "label_en": "STR net flow"}}, "derived": {}}
        for en, rx in ((True, INJECT_EN), (False, INJECT_ES)):
            out = L._build_gbp_t597u(cb, {"series": {}, "derived": {}}, {}, {}, copy.deepcopy(FIX["reg_drain"]), en=en)
            with self.subTest(ccy="gbp_t597u", en=en):
                self.assertNotRegex(out["cb_message"], rx, out["cb_message"])
                self.assertIn("drains" if en else "drena", out["cb_message"])

    def test_no_regime_verb_from_own_operations_only(self):
        """Sin régimen: las operaciones propias del fixture drenan y las reservas suben → nunca «inyecta»."""
        for c, build in ES.items():
            cb, fi = self._io(c)
            out = build(cb, fi, {})
            with self.subTest(ccy=c):
                self.assertNotRegex(out["cb_message"], INJECT_ES, out["cb_message"])
                self.assertRegex(out["cb_message"], r"(drena|absorbe) liquidez con sus operaciones propias")
                self.assertEqual(out["cb_direction_source"], "flow_fallback_no_regime")
        for c, build in EN.items():
            cb, fi = self._io(c)
            out = build(cb, fi, {})
            with self.subTest(ccy=c, lang="en"):
                self.assertNotRegex(out["cb_message"], INJECT_EN, out["cb_message"])
                self.assertIn("drains liquidity through its own operations", out["cb_message"])

    def test_missing_ops_is_not_zero(self):
        out = L._build_usd({"series": {"reserves": {"value": 1.0, "date": "2026-12-09", "change_abs": 5.0}}, "derived": {}},
                           {"series": {}, "derived": {}}, {})
        self.assertIn("sin dato de sus operaciones propias", out["cb_message"])
        self.assertNotIn("mantiene estables", out["cb_message"])


def main() -> int:
    r = unittest.TextTestRunner(verbosity=1).run(unittest.defaultTestLoader.loadTestsFromTestCase(CbAttribution))
    return 0 if r.wasSuccessful() else 1


if __name__ == "__main__":
    sys.exit(main())
