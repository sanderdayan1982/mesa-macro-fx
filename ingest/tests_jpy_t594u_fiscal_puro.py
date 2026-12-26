"""t594u (orden de Sander, 8-dic-2026): saldo fiscal puro = flujo del Tesoro hacia las reservas − emisión neta al sector privado,
las dos con el signo de la mesa (− = drena). Conciliación: factor Tesoro = saldo puro + emisión neta, 0 sin explicar, en todas las
fechas con dato. fiscal_ex_debt_daily (factor + emisión) queda retirada por contar la emisión dos veces."""
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _hist(entry):
    h = entry.get("history") or {}
    return dict(zip(h.get("dates", []), h.get("values", [])))


class PureFiscalBalance(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fi = json.loads((ROOT / "data" / "jpy" / "fiscal.json").read_text(encoding="utf-8"))["derived"]

    def test_treasury_factor_equals_pure_plus_net_issuance(self):
        T, P, N = (_hist(self.fi[k]) for k in ("treasury_realized_daily", "treasury_ex_issuance_daily", "net_issuance_private_daily"))
        dates = sorted(d for d in P if d in T and d in N)
        self.assertIn("2026-12-04", dates)
        bad = [(d, T[d], P[d], N[d]) for d in dates if abs(T[d] - (P[d] + N[d])) > 0.05]
        self.assertEqual(bad, [], "factor Tesoro ≠ saldo puro + emisión neta")
        self.assertGreater(len(dates), 100)
        # orden expresa de Sander, 26-dic-2026: «Sí, publica» (actualizar la cifra vieja de Japón en esta prueba y publicar las horas).
        # Emisión del 4-dic (JGB 10 años, subasta del 3-dic): 19.998 aceptado + 5.983 no competitivo = 25.981. Antes faltaba lo segundo.
        self.assertEqual((T["2026-12-04"], P["2026-12-04"], N["2026-12-04"]), (-37400.0, -11419.0, -25981.0))

    def test_pure_balance_keeps_its_label_and_does_not_vote(self):
        e = self.fi["treasury_ex_issuance_daily"]
        self.assertEqual(e["label_en"], "Fiscal flow ex financing (receipts − payments, excl. debt issuance and redemptions)")
        self.assertFalse(e["votes"])
        fi = json.loads((ROOT / "data" / "jpy" / "fiscal.json").read_text(encoding="utf-8"))
        self.assertEqual(fi["signals"]["vote_inputs"], ["net_issuance_private_weekly"])

    def test_double_counted_series_is_retired(self):
        fi = json.loads((ROOT / "data" / "jpy" / "fiscal.json").read_text(encoding="utf-8"))
        for sec in ("series", "derived"):
            self.assertNotIn("fiscal_ex_debt_daily", fi.get(sec, {}))
        for name in ("agent", "regime", "quality"):
            self.assertNotIn("fiscal_ex_debt_daily", (ROOT / "data" / "jpy" / ("%s.json" % name)).read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
