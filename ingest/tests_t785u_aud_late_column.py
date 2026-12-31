"""CORRECCION_10 · La columna AORRLFCRT rellenada tarde entra con su fecha; si sigue vacía, queda sin dato y nunca 0."""
import json
import unittest
from pathlib import Path

from ingest import blocks_aud
from ingest.providers import RbaProvider

ROOT = Path(__file__).resolve().parents[1]
# Extracto fijo de la copia del RBA del 31-dic-2026 guardada en el acta; no depende de los registros diarios.
SAMPLE = 'Series ID,AESAT,AORRLFCRT\n31-Aug-2026,168193,3868\n29-Sep-2026,188271,3867\n30-Sep-2026,190150,3864\n01-Oct-2026,188640,\n16-Nov-2026,191807,\n30-Dec-2026,171947,\n'
KEYS = ("sf_repos_surplus_rate", "sf_repos_margin", "omo_repos_absorb")


def cfg_subset():
    cfg = json.loads((ROOT / "config/aud.json").read_text(encoding="utf-8"))
    cb = cfg["blocks"]["central_bank"]
    cfg["blocks"] = {"central_bank": {"series": {k: cb["series"][k] for k in KEYS}}}
    return cfg, cb


class AudLateColumn(unittest.TestCase):
    def test_late_filled_column_keeps_its_date(self):
        text = SAMPLE
        short = RbaProvider.parse(text, ["AORRLFCRT"], since="2026-11-16")
        self.assertEqual(short.get("AORRLFCRT"), [])
        full = RbaProvider.parse(text, ["AORRLFCRT"], since=None)
        self.assertEqual(full["AORRLFCRT"][-1], ("2026-09-30", 3864.0))
        cfg, cb = cfg_subset()
        ids = [cfg["blocks"]["central_bank"]["series"][k]["id"] for k in KEYS]
        data = {"AESAT": [("2026-12-30", 10000.0)], "AORRLFCRT": full["AORRLFCRT"],
                ids[1]: [], ids[2]: [], "_rba_missing": set()}
        entry = blocks_aud._entries(cfg, "central_bank", data, "AUD millions", {}, cb["thresholds"], zero_if_empty=KEYS)[KEYS[0]]
        self.assertNotEqual(entry.get("value"), 0.0)
        self.assertIsNone(entry.get("value"))
        self.assertEqual(entry.get("status"), "unavailable")
        cause = entry.get("withheld_cause") or ""
        self.assertIn("2026-09-30", cause)
        self.assertIn("3864", cause)
        self.assertNotIn("2026-08-31", cause)

    def test_fetch_rereads_only_late_columns_from_same_file(self):
        src = (ROOT / "ingest" / "run.py").read_text(encoding="utf-8")
        self.assertIn('blank_policy") == "no_data"', src)
        self.assertIn("late_ids", src)
        self.assertIn("rba.last_text", src)

    def test_empty_column_stays_no_data(self):
        cfg, cb = cfg_subset()
        data = {"AESAT": [("2026-12-30", 10000.0)], "AORRLFCRT": [], "_rba_missing": set()}
        entry = blocks_aud._entries(cfg, "central_bank", data, "AUD millions", {}, cb["thresholds"], zero_if_empty=KEYS)[KEYS[0]]
        self.assertIsNone(entry.get("value"))
        self.assertNotEqual(entry.get("value"), 0)
        self.assertEqual(entry.get("status"), "unavailable")
        self.assertIn("sin dato", entry.get("withheld_cause") or "")


if __name__ == "__main__":
    unittest.main()
