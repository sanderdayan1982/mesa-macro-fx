"""t677u punto 4 (AUD) · el refresco del AUD está retenido por la barrera t563u desde el 11-dic-2026 (runs 48740953871, 48909188997 y 49106040911):
la señal de banda de net_liquidity_wow_pct salió «NEUTRAL», que no estaba en SIGNAL_ES / SIGNAL_EN, y el anotador la reportaba como texto sin
traducción (labels_en_missing / labels_es_missing). Etiqueta añadida (NEUTRAL → NEUTRAL, mismo texto que REG_ES/REG_EN); no cambia ningún cálculo.
Entradas fijas (t634u): se construye un data_dir mínimo en un directorio temporal."""
from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest

from . import narrative as N


class SignalNeutral(unittest.TestCase):
    def test_vocabulary(self):
        self.assertEqual(N.SIGNAL_ES["NEUTRAL"], "NEUTRAL")
        self.assertEqual(N.SIGNAL_EN["NEUTRAL"], "NEUTRAL")
        for code in ("BAND_LOW", "BAND_HIGH", "BAND_MID"):
            self.assertIn(code, N.SIGNAL_ES)
            self.assertIn(code, N.SIGNAL_EN)

    def test_annotator_has_no_missing_for_neutral(self):
        obj = {"derived": {"net_liquidity_wow_pct": {"value": 0.1, "signal": "NEUTRAL"}}, "series": {}}
        for lang in ("es", "en"):
            with tempfile.TemporaryDirectory() as d:
                for fn in ("central_bank.json", "fiscal.json", "banking.json", "rates.json"):
                    json.dump(obj if fn == "central_bank.json" else {"series": {}, "derived": {}}, open(os.path.join(d, fn), "w"))
                miss = N.annotate_data_dir(d, lang=lang)
                self.assertFalse([m for m in miss if "signal=NEUTRAL" in m], miss)
                out = json.load(open(os.path.join(d, "central_bank.json")))
                self.assertEqual(out["derived"]["net_liquidity_wow_pct"]["signal_" + lang], "NEUTRAL")


def main() -> int:
    r = unittest.TextTestRunner(verbosity=1).run(unittest.defaultTestLoader.loadTestsFromTestCase(SignalNeutral))
    return 0 if r.wasSuccessful() else 1


if __name__ == "__main__":
    sys.exit(main())
