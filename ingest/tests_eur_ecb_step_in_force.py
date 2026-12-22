"""EUR · tipos oficiales BCE: el valor vigente es la última observación con fecha <= la de ejecución.
La serie FM de cambios ya incluye el escalón anunciado (p. ej. 2026-12-23 = 2,75) antes de su fecha efectiva;
el 22-dic-2026 el tipo en vigor sigue siendo 2026-09-16 = 2,50. Fixture fija, sin dato vivo."""
from __future__ import annotations

import json
import os
import sys
import unittest

from . import blocks_eur as B

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CFG = json.load(open(os.path.join(ROOT, "config", "eur.json"), encoding="utf-8"))
RATES = CFG["blocks"]["rates"]["series"]

# Secuencia oficial de cambios (FM.B … date of changes), incluido el escalón con efecto 23-dic-2026.
DFR = [("2026-06-17", 2.25), ("2026-09-16", 2.5), ("2026-12-23", 2.75)]
MRO = [("2026-06-17", 2.4), ("2026-09-16", 2.65), ("2026-12-23", 2.9)]
MLF = [("2026-06-17", 2.65), ("2026-09-16", 2.9), ("2026-12-23", 3.15)]
ESTR = [("2026-12-17", 2.443), ("2026-12-18", 2.447), ("2026-12-22", 2.447)]


def _rates_data():
    data = {sc["id"]: [] for sc in RATES.values() if sc.get("id")}
    data[RATES["dfr"]["id"]] = list(DFR)
    data[RATES["mro_rate"]["id"]] = list(MRO)
    data[RATES["mlf_rate"]["id"]] = list(MLF)
    data[RATES["estr"]["id"]] = list(ESTR)
    data[CFG["blocks"]["central_bank"]["series"]["excess_liquidity"]["id"]] = [("2026-12-18", 2_000_000.0)]
    return data


class EurEcbStepInForce(unittest.TestCase):
    def _assert_in_force(self, as_of, dfr, mro, mlf):
        E = B._entries(CFG, "rates", _rates_data(), "percent", {}, {}, as_of=as_of)
        for key, (val, dt, prev, prev_dt) in (
            ("dfr", dfr),
            ("mro_rate", mro),
            ("mlf_rate", mlf),
        ):
            e = E[key]
            self.assertEqual((e["value"], e["date"]), (val, dt), key)
            self.assertEqual((e["prev_value"], e["prev_date"]), (prev, prev_dt), key)
            self.assertEqual(e["sparkline"][-1], val, key)
            self.assertIsNotNone(e["age_days"], key)
            self.assertGreaterEqual(e["age_days"], 0, key)
            self.assertLessEqual(e["date"], as_of, key)

    def test_22_dic_sigue_el_tipo_del_16_sep(self):
        self._assert_in_force(
            "2026-12-22",
            (2.5, "2026-09-16", 2.25, "2026-06-17"),
            (2.65, "2026-09-16", 2.4, "2026-06-17"),
            (2.9, "2026-09-16", 2.65, "2026-06-17"),
        )
        E = B._entries(CFG, "rates", _rates_data(), "percent", {}, {}, as_of="2026-12-22")
        self.assertEqual(E["dfr"]["next_effective_date"], "2026-12-23")
        self.assertEqual(E["dfr"]["next_value"], 2.75)
        self.assertEqual(E["mro_rate"]["next_value"], 2.9)
        self.assertEqual(E["mlf_rate"]["next_value"], 3.15)
        self.assertNotIn(2.75, E["dfr"]["sparkline"])

    def test_23_dic_entra_el_escalon(self):
        self._assert_in_force(
            "2026-12-23",
            (2.75, "2026-12-23", 2.5, "2026-09-16"),
            (2.9, "2026-12-23", 2.65, "2026-09-16"),
            (3.15, "2026-12-23", 2.9, "2026-09-16"),
        )
        E = B._entries(CFG, "rates", _rates_data(), "percent", {}, {}, as_of="2026-12-23")
        self.assertNotIn("next_effective_date", E["dfr"])
        self.assertEqual(E["dfr"]["age_days"], 0)

    def test_build_rates_publica_el_vigente_y_el_spread_no_cambia(self):
        data = _rates_data()
        out = B.build_rates(CFG, data, as_of="2026-12-22")
        dfr = out["series"]["dfr"]
        self.assertEqual((dfr["value"], dfr["date"], dfr["effective_since"]), (2.5, "2026-09-16", "2026-09-16"))
        self.assertGreaterEqual(dfr["age_days"], 0)
        self.assertEqual(out["series"]["mro_rate"]["value"], 2.65)
        self.assertEqual(out["series"]["mlf_rate"]["value"], 2.9)
        # €STR − DFR empareja por fecha: el 22-dic el DFR en vigor es 2,50, no el 2,75 anunciado
        sp = out["derived"]["estr_minus_dfr_bps"]
        self.assertEqual(sp["date"], "2026-12-22")
        self.assertEqual(sp["value"], round((2.447 - 2.5) * 100, 1))
        out23 = B.build_rates(CFG, data, as_of="2026-12-23")
        self.assertEqual((out23["series"]["dfr"]["value"], out23["series"]["dfr"]["date"]), (2.75, "2026-12-23"))
        # el spread histórico del 22-dic no se reescribe al entrar el escalón el 23
        self.assertEqual(B._spread(ESTR, DFR)[-1], ("2026-12-22", round((2.447 - 2.5) * 100, 1)))


def main() -> int:
    s = unittest.defaultTestLoader.loadTestsFromTestCase(EurEcbStepInForce)
    return 0 if unittest.TextTestRunner(verbosity=1).run(s).wasSuccessful() else 1


if __name__ == "__main__":
    sys.exit(main())
