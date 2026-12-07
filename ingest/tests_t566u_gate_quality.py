"""Exercise the publication gate CLI on synthetic quality files."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


class GateQualityTest(unittest.TestCase):
    def test_required_english(self):
        gate = Path(__file__).resolve().parents[1] / "tools/t563u_refresh_gate.py"
        quality = {
            "withheld": [{"cause_en": "source unavailable", "label_en": "Funding rate"}],
            "retenidas": [{"causa_en": "source unavailable", "serie_en": "Funding rate",
                           "capa_en": "4 · Rates"}],
        }
        with TemporaryDirectory() as directory:
            path = Path(directory) / "quality.json"

            def run_gate():
                path.write_text(json.dumps(quality), encoding="utf-8")
                return subprocess.run(
                    [sys.executable, str(gate), "--ccy", "usd", "--data-dir", directory, "--no-log"],
                    capture_output=True, text=True,
                )

            result = run_gate()
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            for section, rows in quality.items():
                row = rows[0]
                for key, original in list(row.items()):
                    for invalid in (None, "", "  ", "la fuente no ha publicado según su calendario real"):
                        with self.subTest(section=section, key=key, value=invalid):
                            row[key] = invalid
                            result = run_gate()
                            self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
                            self.assertIn(f"{section}[0]", result.stdout)
                    del row[key]
                    self.assertEqual(run_gate().returncode, 1)
                    row[key] = original


if __name__ == "__main__":
    unittest.main()
