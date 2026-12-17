"""t17dic (orden de Rumi, 17-dic-2026) · CAD · la banda operativa (serie escalón de Valet) queda igual que la fuente oficial.

1 · Una fila fantasma reciente que Valet ya no publica (2026-12-14 con la banda anterior) se quita del history.
2 · Una descarga truncada (faltan muchas filas o filas antiguas) nunca borra historia.
3 · El history en el repo no tiene la fila fantasma: depósito vigente 2.70 / Bank Rate 3.00 desde el 10-dic."""
from __future__ import annotations

import csv
import json
import os
import tempfile
from datetime import date, timedelta

from . import run as R

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CFG = json.load(open(os.path.join(ROOT, "config", "cad.json"), encoding="utf-8"))


class FakeValet:
    def __init__(self, data):
        self.data = data

    def fetch(self, ids, start_date=None, recent=None):
        return {i: list(self.data.get(i, [])) for i in ids}


def _write(p, name, rows):
    with open(p, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["date", name])
        for d, v in rows:
            w.writerow([d, v])


def _read(p):
    return [(r[0], float(r[1])) for r in csv.reader(open(p, encoding="utf-8")) if r and r[0] != "date"]


def test_phantom_recent_row_removed():
    recent = (date.today() - timedelta(days=3)).isoformat()
    prev = (date.today() - timedelta(days=7)).isoformat()
    src = {"OPERATING.BAND.LO": [("2026-10-29", 2.45), (prev, 2.7)], "OPERATING.BAND.HI": [("2026-10-29", 2.75), (prev, 3.0)]}
    with tempfile.TemporaryDirectory() as h:
        _write(os.path.join(h, "OPERATING.BAND.LO.csv"), "OPERATING.BAND.LO", src["OPERATING.BAND.LO"] + [(recent, 2.45)])
        _write(os.path.join(h, "OPERATING.BAND.HI.csv"), "OPERATING.BAND.HI", src["OPERATING.BAND.HI"] + [(recent, 2.75)])
        raw = {}
        gone = R._reconcile_step_history(FakeValet(src), CFG, h, raw, os.path.join(h, "oplog.json"), "2005-01-01")
        assert sorted(gone) == sorted(["OPERATING.BAND.LO:" + recent, "OPERATING.BAND.HI:" + recent])
        assert _read(os.path.join(h, "OPERATING.BAND.LO.csv")) == src["OPERATING.BAND.LO"]
        assert raw["OPERATING.BAND.HI"][-1] == (prev, 3.0)


def test_truncated_download_never_deletes_history():
    old = [("2020-03-27", 0.25), ("2022-03-02", 0.5), ("2022-04-13", 1.0), ("2022-06-01", 1.5), ("2022-07-13", 2.5)]
    with tempfile.TemporaryDirectory() as h:
        _write(os.path.join(h, "OPERATING.BAND.LO.csv"), "OPERATING.BAND.LO", old)
        gone = R._reconcile_step_history(FakeValet({"OPERATING.BAND.LO": old[-1:]}), CFG, h, {}, os.path.join(h, "oplog.json"), "2005-01-01")
        assert gone == []
        assert _read(os.path.join(h, "OPERATING.BAND.LO.csv")) == old


def test_repo_history_has_no_phantom_row():
    lo = dict(_read(os.path.join(ROOT, "history", "cad", "OPERATING.BAND.LO.csv")))
    hi = dict(_read(os.path.join(ROOT, "history", "cad", "OPERATING.BAND.HI.csv")))
    assert "2026-12-14" not in lo and "2026-12-14" not in hi
    assert lo["2026-12-10"] == 2.7 and hi["2026-12-10"] == 3.0


if __name__ == "__main__":
    test_phantom_recent_row_removed()
    test_truncated_download_never_deletes_history()
    test_repo_history_has_no_phantom_row()
    print("tests_cad_t17dic_step_band OK")
