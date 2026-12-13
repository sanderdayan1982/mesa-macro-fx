"""t686u (AUD) · omo_matured_daily salía stale con «próxima publicación esperada 2026-12-10» sin que venciera ningún repo ese día.
Causa: el calendario rba_maturity salía del fichero de unwinds (proyección revisable) y el archivo de anuncios (history/aud/_operation_schedules.json)
guardaba todos los días hábiles de una versión anterior. Ahora el calendario son los vencimientos por operación (fecha + plazo, la misma fuente
de la serie) y es «authoritative»: no se mezcla con días archivados que la fuente ya no tiene. Entradas fijas (t634u)."""
from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile
import unittest
from datetime import date

from . import event_freshness as EF
from . import ops_aud as O

CFG = {"currency": "AUD", "event_freshness": {"margin": {"business_days": 1},
       "series": {"central_bank.derived.omo_matured_daily": {"schedule": "rba_maturity", "origin": "t567u"}}}}
# repos reales del RBA (a3-omo-repo-transaction-details, publicado el 11-dic-2026): miércoles 7 y 28 días
OPS = [{"date": "2026-11-11", "term": 28, "value": 6564.0}, {"date": "2026-11-18", "term": 28, "value": 5303.0},
       {"date": "2026-12-02", "term": 7, "value": 3138.0}, {"date": "2026-12-09", "term": 7, "value": 3013.0}]


class AudOmoMaturityCalendar(unittest.TestCase):
    def test_vencimientos_por_operacion(self):
        days = ["2026-12-%02d" % d for d in range(1, 12)]
        omo = O.omo_flows(OPS, [], days)
        implied = [d for d, v in omo["omo_matured_daily"] if v] + [d for d, v in omo["omo_maturities_implied_ahead"] if v]
        self.assertIn("2026-12-09", implied)
        self.assertNotIn("2026-12-10", implied)
        self.assertIn("2026-12-16", implied)

    def test_archivo_no_reintroduce_dias_cancelados(self):
        d = tempfile.mkdtemp()
        try:
            path = os.path.join(d, "_operation_schedules.json")
            json.dump({"rba_maturity": ["2026-12-07", "2026-12-08", "2026-12-09", "2026-12-10", "2026-12-11"]}, open(path, "w"))
            snap = {"rba_maturity": dict(EF.schedule([{"date": x} for x in ("2026-12-09", "2026-12-16")], "date"), authoritative=True)}
            merged = EF.keep_announcements(path, snap, date(2026, 12, 13))
            self.assertEqual(merged["rba_maturity"]["dates"], ["2026-12-09", "2026-12-16"])
            self.assertEqual(json.load(open(path))["rba_maturity"], ["2026-12-16"])
            blocks = {"central_bank": {"derived": {"omo_matured_daily": {"date": "2026-12-09", "value": -9702.0, "status": "stale",
                                                                           "calendar_status": "stale", "next_publication": "2026-12-10"}}}}
            EF.apply(CFG, blocks, merged, date(2026, 12, 13))
            e = blocks["central_bank"]["derived"]["omo_matured_daily"]
            self.assertEqual((e["status"], e["calendar_status"]), ("fresh", "fresh"))
            # sin «authoritative» (otras series): el archivo se sigue mezclando como antes
            json.dump({"x": ["2026-12-10"]}, open(path, "w"))
            merged = EF.keep_announcements(path, {"x": EF.schedule([{"date": "2026-12-16"}], "date")}, date(2026, 12, 13))
            self.assertEqual(merged["x"]["dates"], ["2026-12-10", "2026-12-16"])
        finally:
            shutil.rmtree(d, ignore_errors=True)


def main() -> int:
    r = unittest.TextTestRunner(verbosity=1).run(unittest.defaultTestLoader.loadTestsFromTestCase(AudOmoMaturityCalendar))
    return 0 if r.wasSuccessful() else 1


if __name__ == "__main__":
    sys.exit(main())
