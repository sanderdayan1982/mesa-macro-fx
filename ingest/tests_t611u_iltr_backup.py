"""t611u §1.1.5 (orden de Sander t618u, 8-dic-2026) · respaldo oficial del ILTR por resultados de operación del BoE.
Archivo nuevo (no modifica ningún test existente). Cubre:
  1) la página oficial (fixture del 8-dic) se lee: 4.233 M£ adjudicados, cobertura 1, vencimiento 10-jun-2027, niveles y diferenciales;
  2) dominio oficial obligatorio; fecha que no casa con el anuncio, con el calendario oficial o totales que no cuadran → no se usa;
  3) orden de fuentes: el fichero manda; si retrocede se rellena con los resultados; mismo día → tolerancia 0 y aviso si no cuadra;
  4) hoy: archivo oficial (hasta el 1-dic, boe_xlsx) + resultado del 8-dic (boe_operation_results) → al día; el estado
     held_source_regression desaparece solo (resolve) y la serie lleva la fuente de cada día;
  5) sin el resultado del día debido, ILTR no está al día y la regresión sigue retenida."""
from __future__ import annotations

import copy
import json
import os
import sys
import tempfile
import unittest
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from ingest import iltr_results_gbp as R  # noqa: E402
from ingest import ops_gbp as O  # noqa: E402
from ingest import source_regression as SR  # noqa: E402
from ingest.run import BOE_ROWS_GUARD  # noqa: E402

CFG = json.load(open(os.path.join(ROOT, "config", "gbp.json"), encoding="utf-8"))
CAL = CFG["t597u"]["calendar"]["iltr"]
PAGE = open(os.path.join(ROOT, "ingest", "fixtures", "t611u", "boe_moneyops2_2026-12-08.html"), encoding="iso-8859-1").read()
# El escenario del 8-dic parte del archivo oficial hasta el 1-dic; las operaciones posteriores del BoE no cambian ese caso.
SEED = [r for r in json.load(open(os.path.join(ROOT, "history", "gbp", "_boe_ops_rows", "iltr.json"), encoding="utf-8"))["rows"]
        if r["operation_date"] <= "2026-12-01"]
NIGHT = datetime(2026, 12, 8, 22, 0, tzinfo=timezone.utc)


class Parse(unittest.TestCase):
    def test_official_page_of_8_dec(self):
        rows, problems = R.parse(PAGE, R.URL, CAL)
        self.assertEqual(problems, [])
        self.assertEqual(len(rows), 1)
        r = rows[0]
        self.assertEqual((r["operation_date"], r["maturity_date"], r["term"], r["settlement_date"]), ("2026-12-08", "2027-06-10", "06 Month", "2026-12-10"))
        self.assertEqual([float(r[k]) for k in ("allocated_m", "alloc_a", "alloc_b", "alloc_c")], [4233.0, 1969.0, 965.0, 1299.0])
        self.assertEqual([float(r[k]) for k in ("spread_a", "spread_b", "spread_c")], [3.0, 5.0, 15.0])
        self.assertEqual(r["source"], R.RESULTS)
        cover = dict(O.repo_series([], [r], [], O.business_days("2026-12-01", "2026-12-08"))["iltr_cover"])
        self.assertEqual(cover["2026-12-08"], 1.0)

    def test_only_the_official_domain(self):
        with self.assertRaises(R.ResultsError):
            R.parse(PAGE, "https://example.org/boeapps/mvcs/moneyops2.html", CAL)
        with self.assertRaises(R.ResultsError):
            R.check_official("http://www.bankofengland.co.uk/boeapps/mvcs/moneyops2.html")

    def test_date_and_totals_must_reconcile(self):
        bad_date = PAGE.replace("Date of operation                 08/12/26", "Date of operation                 09/12/26")
        rows, problems = R.parse(bad_date, R.URL, CAL)
        self.assertEqual(rows, [])
        self.assertIn("no matching announcement", problems[0])
        not_in_calendar = {k: v for k, v in CAL.items() if k != "2026-12-08"}
        rows, problems = R.parse(PAGE, R.URL, not_in_calendar)
        self.assertEqual(rows, [])
        self.assertIn("official ILTR calendar", problems[0])
        bad_total = PAGE.replace("Total amount allotted     Stg 4,233mn", "Total amount allotted     Stg 4,234mn")
        rows, problems = R.parse(bad_total, R.URL, CAL)
        self.assertEqual(rows, [])
        self.assertIn("do not reconcile", problems[0])


class Merge(unittest.TestCase):
    def setUp(self):
        self.result = R.parse(PAGE, R.URL, CAL)[0][0]

    def test_workbook_rules_and_gaps_are_filled(self):
        rows, filled, mismatches = R.merge(SEED, [self.result])
        self.assertEqual((len(rows), filled, mismatches), (469, ["2026-12-08"], []))
        self.assertEqual({r["source"] for r in rows if r["operation_date"] <= "2026-12-01"}, {R.XLSX})

    def test_same_day_tolerance_zero(self):
        xlsx_day = dict(self.result, source=R.XLSX)
        rows, filled, mismatches = R.merge(SEED + [xlsx_day], [self.result])
        self.assertEqual((filled, mismatches), ([], []))
        other = dict(xlsx_day, allocated_m="4233.5")
        rows, filled, mismatches = R.merge(SEED + [other], [self.result])
        self.assertEqual(filled, [])
        self.assertEqual(len(mismatches), 1)
        self.assertIn("tolerance 0", mismatches[0])
        self.assertEqual(next(r for r in rows if r["operation_date"] == "2026-12-08")["allocated_m"], "4233.5")  # the workbook stays


class Today(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.archive = os.path.join(self.tmp, "_boe_ops_rows", "iltr.json")
        os.makedirs(os.path.dirname(self.archive))
        with open(self.archive, "w", encoding="utf-8") as f:
            json.dump({"rows": SEED}, f)
        SR.configure("gbp", True, set())

    def tearDown(self):
        SR.configure(None, False, set())

    def _regressed(self):
        field, value, keys = BOE_ROWS_GUARD["iltr"]
        return SR.guard_rows(self.archive, "iltr", [r for r in SEED if r["operation_date"] <= "2026-11-03"], field, value,
                             "indexed-long-term-repo-omos-by-operation.xlsx", keys, "BoE", "BoE")

    def test_backup_brings_ilt_up_to_date_and_clears_held(self):
        rows = self._regressed()
        self.assertEqual(len(SR.events()), 1)
        out = R.backup(CFG, self.tmp, rows, live=False, now=NIGHT, page=(PAGE, R.URL))
        self.assertEqual((out["filled"], out["last_operation"], out["latest_due"], out["up_to_date"]), (["2026-12-08"], "2026-12-08", "2026-12-08", True))
        self.assertFalse(os.path.exists(os.path.join(self.tmp, "_boe_iltr_results.json")))  # tests never write the archive
        self.assertEqual(len(SR.resolve("iltr")), 1)
        blocks = {"central_bank": {"derived": {"iltr_net_daily": {"status": "fresh", "date": "2026-12-08", "value": 4233.0}}}}
        self.assertEqual(SR.apply_held(blocks), [])
        self.assertEqual(blocks["central_bank"]["derived"]["iltr_net_daily"]["status"], "fresh")
        days = O.business_days("2026-10-01", "2026-12-08")
        ops = O.repo_series([], out["rows"], [], days)
        net = dict(ops["iltr_net_daily"])
        self.assertEqual(max(net), "2026-12-08")
        src = R.day_sources(out["rows"], ["2026-11-10", "2026-11-17", "2026-11-24", "2026-12-01", "2026-12-08"])
        self.assertEqual(src, {"2026-11-10": R.XLSX, "2026-11-17": R.XLSX, "2026-11-24": R.XLSX, "2026-12-01": R.XLSX, "2026-12-08": R.RESULTS})

    def test_without_the_due_result_it_stays_held(self):
        rows = self._regressed()
        out = R.backup(CFG, self.tmp, rows, live=False, now=NIGHT, page=None)
        self.assertEqual((out["last_operation"], out["latest_due"], out["up_to_date"]), ("2026-12-01", "2026-12-08", False))
        self.assertEqual(len(SR.events()), 1)
        early = datetime(2026, 12, 8, 9, 0, tzinfo=timezone.utc)  # before 10:40 London the 8-dic result is not due yet
        self.assertIsNone(R.latest_due(CAL, early))  # the saved official calendar starts with the 8-dic operation


if __name__ == "__main__":
    unittest.main(verbosity=1)
