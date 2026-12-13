"""t694u (t677u punto 3, t686u): línea «Desglose» en los 8 boletines. Identidad pieza 1 + pieza 2 = −Δcaja con tolerancia 0 por divisa,
pieza sin dato = «sin dato» con fecha (nunca 0), LGFA del NZD aparte y sin voto, CHF «no aplica». Fixtures en línea + datos de data/.
Ejecutar: python -m ingest.tests_t694u_desglose"""
import json
import os
import sys
import unittest

from . import desglose as D

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def H(dates, values, **kw):
    e = {"history": {"dates": dates, "values": values}, "date": dates[-1], "value": values[-1]}
    e.update(kw)
    return e


JPY_FI = {"derived": {"fiscal_flow_daily": H(["2026-12-09", "2026-12-10"], [-8900.0, 3600.0]),
                      "treasury_ex_issuance_daily": H(["2026-12-09", "2026-12-10"], [-4272.0, -8408.1]),
                      "net_issuance_private_daily": H(["2026-12-09", "2026-12-10"], [-4628.0, 12008.139])}}
JPY_CB = {"derived": {"boj_jgb_runoff_daily": {"value": 6800.0, "date": "2026-12-10"}}}


class Desglose(unittest.TestCase):
    def test_jpy_identity_and_sum_exact(self):
        self.assertTrue(D.identity("jpy", JPY_FI)["ok"])
        t = D.line("jpy", JPY_FI, JPY_CB, "es")
        self.assertIn("saldo fiscal puro −¥0,84 bill. · gestión de deuda +¥1,20 bill. (= −Δcaja +¥0,36 bill.)", t)

    def test_identity_breaks_stop_currency(self):
        bad = json.loads(json.dumps(JPY_FI))
        bad["derived"]["treasury_ex_issuance_daily"]["history"]["values"][-1] = -8000.0
        self.assertFalse(D.identity("jpy", bad)["ok"])
        t = D.line("jpy", bad, JPY_CB, "es")
        self.assertIn("Desglose detenido", t)
        self.assertNotIn("saldo fiscal puro", t)

    def test_missing_piece_says_sin_dato_never_zero(self):
        fi = {"derived": {"fiscal_flow_daily": H(["2026-12-10"], [3600.0])}}
        t = D.line("jpy", fi, {"derived": {"boj_jgb_runoff_daily": {"value": None, "date": "2026-12-03"}}}, "es")
        self.assertIn("saldo fiscal puro sin dato", t)
        self.assertIn("sin dato (último 3-dic)", t)
        self.assertNotIn("¥0,00", t)

    def test_chf_not_applicable_and_nzd_lgfa_apart(self):
        self.assertIn("no aplica (el SNB absorbe con repos y SNB Bills)", D.line("chf", {}, {}, "es"))
        cb = {"derived": {"lsap_sales_lgfa": {"value": 15.385, "date": "2026-12-07"}, "lsap_sales_nzdm": {"value": 415.0, "date": "2026-11-18"}}}
        self.assertIn("Ventas LGFA del RBNZ (aparte, sin voto)", D.lgfa_line(cb))
        self.assertNotIn("LGFA", D.line("nzd", {}, cb, "es"))  # LGFA nunca en la pieza 3

    def test_all_8_currencies_on_data(self):
        for c in ("usd", "eur", "gbp", "jpy", "cad", "aud", "nzd", "chf"):
            d = os.path.join(ROOT, "data", c)
            fi = json.load(open(os.path.join(d, "fiscal.json"), encoding="utf-8"))
            cb = json.load(open(os.path.join(d, "central_bank.json"), encoding="utf-8"))
            idc = D.identity(c, fi, cb)
            self.assertTrue(idc["ok"], "%s: identidad rota en %s" % (c, idc["failed"][:3]))
            self.assertTrue(D.line(c, fi, cb, "es").startswith(" Desglose"), c)


if __name__ == "__main__":
    r = unittest.main(exit=False, verbosity=1).result
    print("CHECK tests_t694u_desglose %d" % (len(r.failures) + len(r.errors)))
    sys.exit(1 if (r.failures or r.errors) else 0)
