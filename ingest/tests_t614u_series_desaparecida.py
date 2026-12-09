"""t614u (orden de Sander 9-dic-2026, opción A) · series que desaparecen y calendario real del MoF. Archivo nuevo (no modifica ningún
test existente ni ningún golden). Cubre:
  1) una serie que estaba en history/ y la descarga no trae → se publica el último dato oficial con held_source_regression (nunca
     «fresh»), la serie NO se borra del JSON y se abre la incidencia (kind «disappeared») para /mesa/;
  2) lo que no es una desaparición no abre nada: la serie llega (con o sin filas nuevas), nunca se guardó, modo fixtures;
     la vuelta a la normalidad es automática (la descarga siguiente que la trae no deja evento);
  3) una serie ATRASADA (la descarga la trae, pero antes de su publicación) sigue la regla t514u: sale del JSON y va a «withheld»;
  4) foreign_jgb_flow_weekly usa el calendario real del MoF (t581u.portfolio.release_calendar): FRESCA hasta la publicación del
     10-dic 08:50 JST (00:50 WAT); a partir de ahí, si falta la semana publicada, retenida; con la semana, FRESCA. La regla genérica
     de antigüedad (7 d × 1,5) la daba por atrasada el 9-dic: es el caso que borró la serie y rompió tests_flows_jpy."""
from __future__ import annotations

import copy
import json
import os
import sys
import tempfile
import unittest
from datetime import datetime
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from ingest import source_regression as SR  # noqa: E402
from ingest import publish_clean as PC  # noqa: E402
from ingest import quality as Q  # noqa: E402
from ingest import blocks_jpy as BJ  # noqa: E402
from ingest.flows_jpy import apply_mof_calendar  # noqa: E402

CFG = json.load(open(os.path.join(ROOT, "config", "jpy.json"), encoding="utf-8"))
TOKYO = ZoneInfo("Asia/Tokyo")
NAME = "its_foreign_jgb_weekly"
KEY = "foreign_jgb_flow_weekly"
WEEKS = [("2026-11-14", 6501.0), ("2026-11-21", 2152.0), ("2026-11-28", 1286.0)]


def _hist(tmp, rows):
    with open(os.path.join(tmp, NAME + ".csv"), "w", encoding="utf-8", newline="") as f:
        f.write("date,%s\n" % NAME)
        for d, v in rows:
            f.write("%s,%s\n" % (d, v))


def _entry(**kw):
    e = {"source_id": "ITS: non-residents net acquisition of Japanese bonds", "label": KEY, "status": "fresh", "calendar_status": "fresh",
         "frequency": "weekly", "value": 1286.0, "date": "2026-11-28", "display_only": True, "confidence": 100}
    e.update(kw)
    return e


def _blocks(**kw):
    return {"fiscal": {"series": {KEY: _entry(**kw)}, "derived": {}, "signals": {"alerts": []}, "history": {"rows": {}}}}


class Disappeared(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        _hist(self.tmp, WEEKS)
        SR.configure("jpy", True, set())

    def tearDown(self):
        SR.configure(None, False, set())

    def guard(self, got):
        return SR.guard_missing(self.tmp, got, {NAME: [KEY]}, "MoF ITS semanal (week.csv)")

    def test_disappeared_series_is_held_never_fresh_and_never_dropped(self):
        opened = self.guard({"its_foreign_tbill_weekly": [("2026-11-28", 1.0)]})
        self.assertEqual(len(opened), 1)
        ev = opened[0]
        self.assertEqual((ev["kind"], ev["rows_before"], ev["rows_after"], ev["stored_last"], ev["new_last"]),
                         ("disappeared", 3, 0, "2026-11-28", None))
        # the entry as a late-by-age fresh/stale entry would reach apply_held: the series stays in the JSON with the last official datum
        blocks = _blocks(status="stale", calendar_status="stale")
        incidents = SR.apply_held(blocks, "2026-12-09")
        e = blocks["fiscal"]["series"][KEY]
        self.assertEqual((e["status"], e["calendar_status"], e["value"], e["date"]), ("held_source_regression", "held_source_regression", 1286.0, "2026-11-28"))
        self.assertEqual(e["source_regression"]["kind"], "disappeared")
        self.assertIn("la serie no llegó en la descarga", e["note_es"])
        self.assertIn("1286", json.dumps(e["value"]))
        self.assertEqual(len(incidents), 1)
        self.assertEqual(incidents[0]["entries"], ["fiscal.series." + KEY])
        self.assertNotIn("stored_value", incidents[0])
        self.assertEqual(incidents[0]["detected_at"], "2026-12-09")
        # t514u keeps it: a held series is published, not withheld, with its own state label
        withheld = PC.clean_block("fiscal", blocks["fiscal"])
        self.assertEqual(withheld, [])
        e = blocks["fiscal"]["series"][KEY]
        self.assertEqual((e["status"], e["estado"]), ("held_source_regression", "MANTENIDA (SERIE NO LLEGÓ)"))

    def test_series_that_arrive_never_open_an_incident(self):
        self.assertEqual(self.guard({NAME: [("2026-11-28", 1286.0)]}), [])      # arrives, no new rows
        self.assertEqual(self.guard({NAME: WEEKS + [("2026-12-05", 5.0)]}), [])  # arrives with a new week
        self.assertEqual(SR.events(), [])

    def test_never_stored_series_is_not_disappeared(self):
        os.remove(os.path.join(self.tmp, NAME + ".csv"))
        self.assertEqual(self.guard({}), [])
        _hist(self.tmp, [])
        self.assertEqual(self.guard({}), [])

    def test_fixtures_mode_is_off(self):
        SR.configure("jpy", False, set())
        self.assertEqual(self.guard({}), [])

    def test_recovery_is_automatic(self):
        self.assertEqual(len(self.guard({})), 1)
        SR.configure("jpy", True, set())            # next refresh starts clean
        self.assertEqual(self.guard({NAME: WEEKS}), [])
        blocks = _blocks()
        self.assertEqual(SR.apply_held(blocks, "2026-12-10"), [])
        self.assertEqual(blocks["fiscal"]["series"][KEY]["status"], "fresh")

    def test_event_without_a_published_entry_opens_no_incident(self):
        self.guard({})
        self.assertEqual(SR.apply_held({"fiscal": {"series": {}, "derived": {}}}, "2026-12-09"), [])

    def test_late_series_still_follows_t514u(self):
        # the download carries the series (old rows only): not a disappearance, no event; the late rule withholds it from the JSON
        self.assertEqual(self.guard({NAME: WEEKS}), [])
        blocks = _blocks(status="stale", calendar_status="stale", next_publication=None)
        self.assertEqual(SR.apply_held(blocks, "2026-12-09"), [])
        withheld = PC.clean_block("fiscal", blocks["fiscal"])
        self.assertEqual([w["key"] for w in withheld], [KEY])
        self.assertNotIn(KEY, blocks["fiscal"]["series"])
        self.assertIn(KEY, " ".join(str(x) for x in blocks["fiscal"]["sin_dato_nuevo"]))
        self.assertIn("la fuente no ha publicado según su calendario real", withheld[0]["cause"])


class MofCalendar(unittest.TestCase):
    def apply(self, rows, now):
        e = _entry(status="stale", calendar_status="stale", confidence=85)
        return apply_mof_calendar(e, rows, CFG, now)

    def test_generic_age_rule_called_it_stale_on_9_dec(self):
        now = datetime(2026, 12, 9, 22, 0, tzinfo=TOKYO)
        self.assertEqual(Q.freshness("2026-11-28", "weekly", CFG, now.astimezone(ZoneInfo("UTC")))["status"], "stale")

    def test_fresh_until_the_10_dec_publication(self):
        e = self.apply(WEEKS, datetime(2026, 12, 9, 22, 0, tzinfo=TOKYO))
        self.assertEqual((e["status"], e["calendar_status"], e["next_publication"], e["published"]),
                         ("fresh", "fresh", "2026-12-10", "2026-12-03T08:50:00+09:00"))
        self.assertEqual(e["calendar"], "mof_its_weekly")
        self.assertEqual(e["confidence"], 100)  # the generic-age penalty is undone
        e = self.apply(WEEKS, datetime(2026, 12, 10, 8, 49, tzinfo=TOKYO))
        self.assertEqual(e["status"], "fresh")

    def test_after_the_publication_a_missing_week_is_stale_and_a_present_week_is_fresh(self):
        now = datetime(2026, 12, 10, 8, 50, tzinfo=TOKYO)
        e = self.apply(WEEKS, now)
        self.assertEqual((e["status"], e["calendar_status"], e["next_publication"]), ("stale", "stale", "2026-12-10"))
        e = self.apply(WEEKS + [("2026-12-05", 99.0)], now)
        self.assertEqual((e["status"], e["next_publication"], e["published"]), ("fresh", "2026-12-17", "2026-12-10T08:50:00+09:00"))

    def test_holiday_gap_follows_the_calendar_not_the_age(self):
        # week to 26-dic is published 7-ene: on 5-ene the last published week is 19-dic (24-dic), so a series ending there is current
        e = self.apply([("2026-12-19", 7.0)], datetime(2027, 1, 5, 12, 0, tzinfo=TOKYO))
        self.assertEqual((e["status"], e["next_publication"]), ("fresh", "2027-01-07"))

    def test_build_fiscal_applies_it_only_on_live_runs(self):
        data = {NAME: WEEKS}
        replay = BJ.build_fiscal(CFG, data, None)["series"][KEY]
        self.assertNotIn("calendar", replay)  # calibration replays keep the old behaviour untouched
        live = BJ.build_fiscal(CFG, data, None, datetime(2026, 12, 9, 22, 0, tzinfo=TOKYO))["series"][KEY]
        self.assertEqual((live["status"], live["calendar"], live["next_publication"]), ("fresh", "mof_its_weekly", "2026-12-10"))
        self.assertTrue(live["display_only"])  # context only: no vote either way


if __name__ == "__main__":
    unittest.main(verbosity=1)
