"""t781u (31-dic-2026) · textos de festivos en AUD y NZD sin gemelo inglés en ingest/texts_en.py.

Reproduce las frases reales de logs/aud/refresh_gate.json (4 fallos) y logs/nzd/refresh_gate.json (27 fallos)
y comprueba que ahora tienen traducción inglesa sin palabras españolas, manteniendo cerrada la barrera para
frases desconocidas.
"""
from __future__ import annotations

import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from ingest.texts_en import looks_spanish, to_en  # noqa: E402


class TextsEnHolidaysAudNzd(unittest.TestCase):
    def test_aud_banking_no_signal_detail(self):
        es = "precio NO SIGNAL (1/5 válidos) · crédito y dinero (referencia mensual de noviembre de 2026): SIN DATO NUEVO · confianza baja"
        en, ok = to_en(es)
        self.assertTrue(ok, en)
        self.assertEqual(
            en,
            "price NO SIGNAL (1/5 valid) · credit and money (monthly reference for November 2026): NO NEW DATA · confidence low",
        )
        self.assertFalse(looks_spanish(en), en)

    def test_nzd_b2_pipeline_calendar_minimum_error(self):
        es = "nzd_b2_pipeline: NZD_BILL_30D.csv: último dato 2026-12-23 anterior al mínimo por calendario 2026-12-29 (hoy en Auckland 2026-12-31)"
        en, ok = to_en(es)
        self.assertTrue(ok, en)
        self.assertEqual(
            en,
            "nzd_b2_pipeline: NZD_BILL_30D.csv: latest observation 2026-12-23 is earlier than calendar minimum 2026-12-29 (today in Auckland 2026-12-31)",
        )
        self.assertFalse(looks_spanish(en), en)

    def test_nzd_and_aud_monthly_references_bare_sin_dato_nuevo(self):
        cases = {
            "referencias fiscales mensuales (D10, R3, D30, Treasury, noviembre de 2026): SIN DATO NUEVO":
                "monthly fiscal references (D10, R3, D30, Treasury, November 2026): NO NEW DATA",
            "balance y flujos mensuales del RBNZ (R1/R3/D10, noviembre de 2026): SIN DATO NUEVO":
                "RBNZ monthly balance sheet and flows (R1/R3/D10, November 2026): NO NEW DATA",
            "transacciones de divisas del RBA (A4, noviembre de 2026): SIN DATO NUEVO":
                "RBA foreign-exchange transactions (A4, November 2026): NO NEW DATA",
            "saldo de caja headline del Commonwealth (Finance MFS, noviembre de 2026): SIN DATO NUEVO":
                "Commonwealth headline cash balance (Finance MFS, November 2026): NO NEW DATA",
        }
        for es, expected in cases.items():
            en, ok = to_en(es)
            self.assertTrue(ok, es)
            self.assertEqual(en, expected)
            self.assertFalse(looks_spanish(en), en)

    def test_nzd_sin_dato_nuevo_complete_weeks_labels(self):
        cases = {
            "Flujo fiscal implícito semanal (+ inyecta / − drena) · aproximación":
                "Implied weekly fiscal flow (+ injects / − drains) · approximation",
            "Flujo fiscal implícito, suma de 4 semanas completas · aproximación":
                "Implied fiscal flow, 4 complete weeks · approximation",
            "Flujo fiscal implícito, suma de 13 semanas completas · aproximación":
                "Implied fiscal flow, 13 complete weeks · approximation",
        }
        for es, expected in cases.items():
            en, ok = to_en(es)
            self.assertTrue(ok, es)
            self.assertEqual(en, expected)
            self.assertFalse(looks_spanish(en), en)

    def test_unknown_spanish_phrase_still_rejected(self):
        _, ok = to_en("texto inventado sin traducción (noviembre de 2026): SIN DATO NUEVO")
        self.assertFalse(ok)


if __name__ == "__main__":
    unittest.main(verbosity=1)
