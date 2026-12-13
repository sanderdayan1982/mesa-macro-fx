"""t677u punto 4 (AUD) · segundo bloqueo de la barrera t563u en el AUD: «data/aud/central_bank.json/signals/etiqueta_es: ruta dependiente esperada ausente».
Causa: signals.etiqueta sale de REG_ES; INJECTION → «INYECCIÓN» y NO SIGNAL → «SIN SEÑAL» no son «código» (tilde / minúsculas) y el anotador no escribía etiqueta_es.
Arreglo: si la etiqueta ya está en español (vocabulario conocido) etiqueta_es es el mismo texto. Entradas fijas (t634u)."""
from __future__ import annotations

import sys
import unittest

from . import narrative as N


class EtiquetaEs(unittest.TestCase):

    def test_regimenes(self):
        import json, os, tempfile
        for lab in ("INJECTION", "DRAIN", "NEUTRAL", "NO SIGNAL"):
            es = N.REG_ES[lab]
            with tempfile.TemporaryDirectory() as d:
                cb = {"signals": {"label": lab, "etiqueta": es}, "derived": {}, "series": {}}
                for fn in ("central_bank.json", "fiscal.json", "banking.json", "rates.json"):
                    json.dump(cb if fn == "central_bank.json" else {"signals": {}, "derived": {}, "series": {}}, open(os.path.join(d, fn), "w"))
                N.annotate_data_dir(d, lang="es")
                out = json.load(open(os.path.join(d, "central_bank.json")))
                self.assertEqual(out["signals"].get("etiqueta_es"), es, lab)


def main() -> int:
    r = unittest.TextTestRunner(verbosity=1).run(unittest.defaultTestLoader.loadTestsFromTestCase(EtiquetaEs))
    return 0 if r.wasSuccessful() else 1


if __name__ == "__main__":
    sys.exit(main())
