"""t611u (orden de Sander, 8-dic-2026) · GBP: regla común de regresión de fuente, SONIA D+2, etiquetas 2.1–2.4 y
gilt_redeemed_apf como serie de evento. Archivo nuevo (no modifica ningún test existente). Cubre:
  1) el caso de hoy: el fichero ILTR del BoE pasa de 468 a 464 filas (hasta el 3-nov) → no se publica; se mantiene el 1-dic = 4.184
     con held_source_regression y la nota «fuente retrocedió (BoE re-publicó hasta el 3-nov) · se mantiene el último dato oficial del 1-dic»;
  2) una revisión de valores sin perder filas → se acepta (se usa la descarga, se anota la revisión, se actualiza el archivo);
  3) la vuelta a la normalidad: en cuanto la fuente trae otra vez el tramo completo (o un dato nuevo), estado normal sin tocar nada;
  4) la regla a nivel de serie (append_history_csv, común a las 8 monedas): regresión no escrita, revisión aceptada y anotada,
     series calculadas y modo fixtures sin cambios;
  5) apply_held: nunca «fresh», y publish_clean lo conserva; /mesa/ y /gbp/ pintan la incidencia y el estado;
  6) SONIA: la del día D sale en la fuente gratuita a las 10:00 de Londres del 2.º día hábil (8-dic → 4-dic) y la tarjeta lo dice;
  7) 2.1 contexto sin voto ni banderas; 2.2, 2.3 etiquetas; 2.4 estado por nivel y cambio en 5 sesiones, descriptivo;
  8) gilt_redeemed_apf: serie de evento con el próximo vencimiento oficial del APF (estado de serie de evento, orden t618u)."""
from __future__ import annotations

import copy
import csv
import json
import os
import sys
import tempfile
import unittest
from datetime import date, datetime
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from ingest import source_regression as SR  # noqa: E402
from ingest import ops_gbp as O  # noqa: E402
from ingest import publish_clean as PC  # noqa: E402
from ingest import gbp_t611u as G  # noqa: E402
from ingest.run import append_history_csv, BOE_ROWS_GUARD  # noqa: E402

CFG = json.load(open(os.path.join(ROOT, "config", "gbp.json"), encoding="utf-8"))
SEED = os.path.join(ROOT, "history", "gbp", "_boe_ops_rows", "iltr.json")
def _seed_rows():
    return json.load(open(SEED, encoding="utf-8"))["rows"]


class RowsGuard(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.archive = os.path.join(self.tmp, "_boe_ops_rows", "iltr.json")
        os.makedirs(os.path.dirname(self.archive))
        with open(SEED, encoding="utf-8") as f, open(self.archive, "w", encoding="utf-8") as g:
            g.write(f.read())
        SR.configure("gbp", True, set())

    def guard(self, rows):
        field, value, keys = BOE_ROWS_GUARD["iltr"]
        return SR.guard_rows(self.archive, "iltr", rows, field, value, "indexed-long-term-repo-omos-by-operation.xlsx", keys, "BoE", "BoE")

    def test_seed_is_the_official_file(self):
        rows = _seed_rows()
        dates = [r["operation_date"] for r in rows]
        self.assertEqual(dates, sorted(dates))
        self.assertEqual(len(dates), len(set(dates)))
        self.assertGreaterEqual(len(rows), 468)
        self.assertGreaterEqual(rows[-1]["operation_date"], "2026-12-01")
        self.assertTrue(float(rows[-1]["allocated_m"]) > 0)

    def test_today_468_to_464_keeps_1_dec(self):
        rows = _seed_rows()
        regressed = [r for r in rows if r["operation_date"] <= "2026-11-03"]
        missing = [r["operation_date"] for r in rows if r["operation_date"] > "2026-11-03"]
        last, last_m = rows[-1]["operation_date"], float(rows[-1]["allocated_m"])
        self.assertEqual(len(regressed), len(rows) - len(missing))
        used = self.guard(regressed)
        self.assertEqual(len(used), len(rows))
        ev = SR.events()
        self.assertEqual(len(ev), 1)
        self.assertEqual((ev[0]["rows_before"], ev[0]["rows_after"], ev[0]["stored_last"], ev[0]["new_last"]),
                         (len(rows), len(regressed), last, "2026-11-03"))
        self.assertEqual(ev[0]["missing_after_new_last"], missing)
        self.assertIn("último dato oficial", ev[0]["note_es"])
        self.assertEqual(len(json.load(open(self.archive))["rows"]), len(rows))  # the archive is not overwritten
        days = O.business_days("2026-10-01", last)
        ops = O.repo_series([], used, [], days)
        self.assertEqual(dict(ops["iltr_net_daily"]).get(last), last_m)
        self.assertEqual(max(d for d, _ in ops["iltr_net_daily"]), last)
        blocks = {"central_bank": {"derived": {k: {"status": "fresh", "calendar_status": "fresh", "date": last, "value": last_m}
                                               for k in ("iltr_net_daily", "iltr_cover")} | {"str_net_daily": {"status": "fresh", "date": "2026-12-03", "value": 1.0}}}}
        inc = SR.apply_held(blocks, last)
        d = blocks["central_bank"]["derived"]
        self.assertEqual(d["iltr_net_daily"]["status"], SR.HELD)
        self.assertEqual(d["iltr_net_daily"]["calendar_status"], SR.HELD)
        self.assertEqual(d["iltr_net_daily"]["value"], last_m)
        self.assertEqual(d["iltr_net_daily"]["note_es"], ev[0]["note_es"])
        self.assertEqual(d["str_net_daily"]["status"], "fresh")
        self.assertEqual(inc[0]["entries"], ["central_bank.derived.iltr_net_daily", "central_bank.derived.iltr_cover"])
        self.assertEqual(PC.classify(d["iltr_net_daily"]), SR.HELD)  # published with its own state, never «fresh»

    def test_lost_row_in_common_range_is_a_regression(self):
        seed = _seed_rows()
        gone = seed[400]["operation_date"]
        rows = [r for r in seed if r["operation_date"] != gone]
        self.assertEqual(len(self.guard(rows)), len(seed))
        self.assertEqual(SR.events()[0]["lost_dates"], [gone])

    def test_value_revision_is_accepted(self):
        rows = copy.deepcopy(_seed_rows())
        rows[-2]["allocated_m"] = str(float(rows[-2]["allocated_m"]) + 10.0)
        used = self.guard(rows)
        self.assertEqual(used, rows)
        self.assertEqual(SR.events(), [])
        rev = SR.revisions()
        self.assertEqual(len(rev), 1)
        self.assertEqual(rev[0]["date"], rows[-2]["operation_date"])
        self.assertEqual(rev[0]["delta"], 10.0)
        self.assertEqual(json.load(open(self.archive))["rows"], rows)

    def test_recovery_returns_to_normal(self):
        rows = _seed_rows()
        self.guard([r for r in rows if r["operation_date"] <= "2026-11-03"])
        self.assertEqual(len(SR.events()), 1)
        SR.configure("gbp", True, set())  # next refresh
        nxt = (date.fromisoformat(rows[-1]["operation_date"]) + __import__("datetime").timedelta(days=7)).isoformat()
        new = rows + [dict(rows[-1], operation_date=nxt, maturity_date="2027-06-10", allocated_m="4000.0")]
        used = self.guard(new)
        self.assertEqual(used, new)
        self.assertEqual(SR.events(), [])
        blocks = {"central_bank": {"derived": {"iltr_net_daily": {"status": "fresh", "date": nxt, "value": 4000.0}}}}
        self.assertEqual(SR.apply_held(blocks), [])
        self.assertEqual(blocks["central_bank"]["derived"]["iltr_net_daily"]["status"], "fresh")
        self.assertEqual(len(json.load(open(self.archive))["rows"]), len(rows) + 1)

    def test_fixtures_mode_is_untouched(self):
        SR.configure("gbp", False, set())
        rows = [r for r in _seed_rows() if r["operation_date"] <= "2026-11-03"]
        self.assertEqual(self.guard(rows), rows)
        self.assertEqual(SR.events(), [])


class SeriesGuard(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.path = os.path.join(self.tmp, "RAW1.csv")
        append_history_csv(self.path, "RAW1", [("2026-12-01", 1.0), ("2026-12-02", 2.0), ("2026-12-03", 3.0)])

    def read(self):
        with open(self.path) as f:
            return {r[0]: float(r[1]) for r in csv.reader(f) if r and r[0] != "date"}

    def test_regression_not_written_and_held(self):
        SR.configure("eur", True, {"RAW1"})
        append_history_csv(self.path, "RAW1", [("2026-12-01", 1.0), ("2026-12-02", 9.0)])
        self.assertEqual(self.read(), {"2026-12-01": 1.0, "2026-12-02": 2.0, "2026-12-03": 3.0})
        ev = SR.events()
        self.assertEqual((ev[0]["stored_last"], ev[0]["new_last"], ev[0]["rows_before"], ev[0]["rows_after"]), ("2026-12-03", "2026-12-02", 3, 2))
        blocks = {"rates": {"series": {"x": {"source_id": "RAW1", "status": "fresh", "date": "2026-12-02", "value": 9.0}}}}
        SR.apply_held(blocks)
        e = blocks["rates"]["series"]["x"]
        self.assertEqual((e["status"], e["date"], e["value"]), (SR.HELD, "2026-12-03", 3.0))

    def test_revision_accepted_and_noted(self):
        SR.configure("eur", True, {"RAW1"})
        append_history_csv(self.path, "RAW1", [("2026-12-02", 2.5), ("2026-12-03", 3.0), ("2026-12-04", 4.0)])
        self.assertEqual(self.read()["2026-12-02"], 2.5)
        self.assertEqual(SR.events(), [])
        self.assertEqual([(r["series"], r["date"], r["old_value"], r["new_value"]) for r in SR.revisions()], [("RAW1", "2026-12-02", 2.0, 2.5)])

    def test_computed_series_and_fixtures_untouched(self):
        SR.configure("eur", True, set())  # not a downloaded series id
        append_history_csv(self.path, "RAW1", [("2026-12-01", 1.0), ("2026-12-02", 7.0)])
        self.assertEqual(self.read()["2026-12-02"], 7.0)
        SR.configure("eur", False, {"RAW1"})
        append_history_csv(self.path, "RAW1", [("2026-12-01", 1.0), ("2026-12-02", 8.0)])
        self.assertEqual(self.read()["2026-12-02"], 8.0)
        self.assertEqual(SR.events(), [])

    def tearDown(self):
        SR.configure(None, False, set())


class SoniaAndLabels(unittest.TestCase):
    def test_sonia_d_plus_2(self):
        from ingest.calendar_gbp import sonia_reference_for, sonia_freshness, upcoming
        self.assertEqual(sonia_reference_for(date(2026, 12, 8), CFG), date(2026, 12, 4))
        self.assertEqual(sonia_reference_for(date(2026, 12, 9), CFG), date(2026, 12, 7))
        f = sonia_freshness(date(2026, 12, 4), datetime(2026, 12, 8, 22, 0, tzinfo=ZoneInfo("Europe/London")), CFG)
        self.assertEqual((f["status"], f["published"], f["next_publication"]), ("fresh", "2026-12-08", "2026-12-09"))
        rows, _ = upcoming(CFG, {}, datetime(2026, 12, 8, 8, 0, tzinfo=ZoneInfo("Europe/London")))
        today = [r for r in rows if r["date"] == "2026-12-08" and "SONIA" in r["title"]]
        self.assertEqual(len(today), 1)
        self.assertEqual(today[0]["reference_date"], "2026-12-04")
        self.assertEqual(today[0]["time_local"], "10:00 London")
        self.assertFalse(any("benchmark publication" in r["title"] for r in rows))

    def _blocks(self):
        bank = {"signals": {"flags": [], "score": 0.85, "traffic_light": "GREEN", "label": "INJECTION",
                            "alerts": [{"metric": "repo_dependence_ratio", "level": "STRESS"}]},
                "derived": {"repo_dependence_ratio": {"value": 0.3683, "level": "STRESS", "percentile": 100.0, "window": "156w", "thresholds": {"n": 156}},
                            "repo_maturities_next_4w": {"value": -162055.0, "label": "old"},
                            "qt_pace": {"value": -1528.8, "label": "old"},
                            "qt_pace_weekly_raw": {"value": 0.0, "date": "2026-12-02", "unit": "GBP millions"}}}
        rates = {"signals": {"detail": "SONIA less Bank Rate -1.35 bps (NORMAL) · 10Y−5Y STEEPENING · Bank Rate−5Y -86.22"},
                 "series": {"overnight_rate": {"value": 3.9865}},
                 "derived": {"curve_10y_5y_bps": {"value": 28.79, "level": "SAFE", "date": "2026-12-04", "history": {
                     "dates": ["2026-11-26", "2026-11-27", "2026-11-30", "2026-12-01", "2026-12-02", "2026-12-03", "2026-12-04"],
                     "values": [32.89, 30.64, 29.56, 32.19, 32.14, 33.17, 28.79]}}}}
        return {"central_bank": bank, "rates": rates}

    def test_labels_and_context_do_not_vote(self):
        b = self._blocks()
        before = copy.deepcopy({k: {x: v["signals"].get(x) for x in ("flags", "score", "traffic_light", "label")} for k, v in b.items()})
        G.apply(CFG, b)
        after = {k: {x: v["signals"].get(x) for x in ("flags", "score", "traffic_light", "label")} for k, v in b.items()}
        self.assertEqual(before, after)
        d = b["central_bank"]["derived"]
        self.assertEqual(d["repo_dependence_ratio"]["context_es"], "HIGH (p100 de 156 semanas) · contexto, no tensión")
        self.assertEqual(b["central_bank"]["signals"]["context_flags"], ["REPO_DEPENDENCE_HIGH"])
        self.assertNotIn("REPO_DEPENDENCE_STRESS", json.dumps(b))
        self.assertEqual(d["repo_maturities_next_4w"]["label_es"], "STR/ILTR/CTRF que vencen en 4 semanas (bruto; se renueva por diseño, no es drenaje)")
        self.assertEqual(d["repo_maturities_next_4w"]["value"], -162055.0)
        self.assertIn("media de 26 semanas, no el ritmo actual", d["qt_pace"]["label_es"])
        self.assertEqual(d["qt_pace"]["last_week_change"], {"date": "2026-12-02", "value": 0.0, "unit": "GBP millions"})
        self.assertEqual(b["rates"]["series"]["overnight_rate"]["context_es"], "fuente gratuita: D+2 días hábiles (la publicación de D+1 es de pago)")

    def test_curve_level_state_and_5_session_move(self):
        b = self._blocks()
        G.apply(CFG, b)
        c = b["rates"]["derived"]["curve_10y_5y_bps"]
        self.assertEqual(c["curve_state"], CFG["t611u"]["curve_states"]["by_level"]["SAFE"]["en"])
        self.assertNotIn("STEEPENING", b["rates"]["signals"]["detail"])
        m = c["move_5s"]
        self.assertEqual((m["from_date"], m["to_date"], m["sessions"], m["votes"]), ("2026-11-27", "2026-12-04", 5, False))
        self.assertEqual(m["direction_es"], "se aplana")
        self.assertAlmostEqual(m["change_bps"], 28.79 - 30.64, places=2)
        self.assertEqual(c["state_text_es"], "STEEP · se aplana −1,9 pb (28,79 frente a 30,64 del 27-nov)")
        self.assertEqual(c["state_text_en"], "STEEP · flattening −1.9 bp (28.79 vs 30.64 on 27 Nov)")
        self.assertIn("10Y−5Y STEEP · flattening −1.9 bp (28.79 vs 30.64 on 27 Nov) ·", b["rates"]["signals"]["detail"])
        for level, name in (("SAFE", "STEEP"), ("WATCH", "FLAT"), ("STRESS", "INVERTED"), ("CRISIS", "DEEPLY_INVERTED")):
            self.assertEqual(CFG["t611u"]["curve_states"]["by_level"][level]["en"], name)
        self.assertNotIn("NORMAL", json.dumps(CFG["t611u"]["curve_states"]["by_level"]))

    def test_curve_states_one_line_config(self):
        th = CFG["blocks"]["rates"]["thresholds"]["curve_10y_5y_bps"]
        self.assertEqual((th["flat_below"], th["inverted_below"], th["deep_inversion_below"]), (25, 0, -50))  # today's thresholds
        self.assertEqual(set(CFG["t611u"]["curve_states"]["by_level"]), {"SAFE", "WATCH", "STRESS", "CRISIS"})


class EventSeriesAndPanels(unittest.TestCase):
    def test_gilt_redeemed_apf_reference_with_next_official_maturity(self):
        from ingest import event_freshness as EF
        cfg = {"currency": "GBP", "event_freshness": {"holidays": "uk_bank_holidays", "margin": {"business_days": 1},
               "series": {"fiscal.derived.gilt_redeemed_apf": CFG["event_freshness"]["series"]["fiscal.derived.gilt_redeemed_apf"]}},
               "calendar": CFG["calendar"]}
        blocks = {"fiscal": {"derived": {"gilt_redeemed_apf": {"status": "fresh", "calendar_status": "fresh", "date": "2026-10-22", "value": 5742.8,
                                                               "history": {"dates": ["2026-10-22"], "values": [5742.8]}}}}}
        sched = {"apf_maturities": {"dates": ["2026-10-22", "2027-07-22", "2027-12-07"], "verified": True}}
        EF.apply(cfg, blocks, sched, date(2026, 12, 8))
        e = blocks["fiscal"]["derived"]["gilt_redeemed_apf"]
        self.assertEqual((e["status"], e["frequency"], e["event_series"], e["next_event_date"], e["next_publication"]),
                         ("reference", "event", True, "2027-07-22", "2027-07-22"))
        self.assertEqual(e["next_event_en"], "Next official APF maturity: 2027-07-22 (BoE APF maturity profile)")

    def test_panels_render_the_held_state_and_the_incident(self):
        js = open(os.path.join(ROOT, "tools", "panel_src", "gbp_layers.js"), encoding="utf-8").read()
        self.assertIn("held_source_regression", js)
        self.assertIn("HELD · SOURCE REGRESSED", js)
        html = open(os.path.join(ROOT, "gbp", "index.html"), encoding="utf-8").read()
        self.assertIn("HELD · SOURCE REGRESSED", html)
        mesa = open(os.path.join(ROOT, "mesa", "index.html"), encoding="utf-8").read()
        self.assertIn("source_regressions", mesa)
        # Orden de Sander, 26-dic-2026: «Sí, publica», a la pregunta «¿Publico Mesa Macro y paso al inglés esas dos pruebas?». Solo cambia el idioma del texto buscado
        self.assertIn("source went backwards", mesa)
        import jsonschema
        schema = json.load(open(os.path.join(ROOT, "schema", "block.schema.json")))
        doc = json.load(open(os.path.join(ROOT, "data", "gbp", "central_bank.json"), encoding="utf-8"))
        entry = next(iter(doc["derived"].values()))
        entry["status"] = "held_source_regression"
        self.assertEqual(list(jsonschema.Draft202012Validator(schema).iter_errors(doc)), [])
        entry["status"] = "invented"
        self.assertNotEqual(list(jsonschema.Draft202012Validator(schema).iter_errors(doc)), [])


if __name__ == "__main__":
    unittest.main(verbosity=1)
