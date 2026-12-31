"""t782u · La cabecera pinta heartbeat.errors_en, que ya escribe ingest; la barrera t563u no cambia.
Ejecuta con Node el código real de la cabecera de cada panel. Archivo nuevo."""
import copy
import json
import os
import subprocess
import unittest

from ingest import narrative as N
from ingest import tests_nzd_t557u_panel as PANEL

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# Texto real del refresco NZD 53021315795 (31-dic-2026 20:03 WAT).
ES = ("nzd_b2_pipeline: NZD_BILL_30D.csv: último dato 2026-12-23 anterior al mínimo por calendario "
      "2026-12-29 (hoy en Auckland 2027-01-01)")
EN = ("nzd_b2_pipeline: NZD_BILL_30D.csv: latest observation 2026-12-23 is earlier than calendar minimum "
      "2026-12-29 (today in Auckland 2027-01-01)")
ENGLISH_HEADERS = ("nzd", "aud", "cad")


def annotated(errors):
    obj = {"generated_at": None, "regime": "NO SIGNAL", "heartbeat": {"lane": "all", "backfill": False, "errors": list(errors)}}
    missing = []
    N.annotate_free_en(obj, {}, missing, "regime.json")
    return obj, missing


def lines(c):
    with open(os.path.join(ROOT, c, "index.html"), encoding="utf-8") as f:
        return f.read().splitlines()


def render(c, regime):
    ls = lines(c)
    if c == "mesa":
        clean = next(l for l in ls if "const cleanErr=" in l)
        start = clean.index("const cleanErr=")
        end = clean.index("};", start) + 2
        body = next(l for l in ls if "const hb=r.heartbeat||{}" in l)
        code = clean[start:end] + "\n" + body + "\nreturn issues.map(i=>i.t).join('\\n');"
    else:
        start = next(i for i, l in enumerate(ls) if "const errs=(R.heartbeat||{}).errors" in l)
        end = next(i for i in range(start, len(ls)) if "$('msg').textContent=" in ls[i])
        code = "\n".join(ls[start:end + 1]) + "\nreturn el.textContent||'';"
    script = (
        "const R=" + json.dumps(regime) + ";const r=R;const C='NZD';const issues=[];const el={};"
        "const $=(id)=>el;const regimeTxt=(a,b)=>a||b;"
        "const out=(function(){" + code + "})();"
        "process.stdout.write(out);"
    )
    res = subprocess.run(["node", "-e", script], capture_output=True, text=True, timeout=20)
    if res.returncode:
        raise AssertionError(c + ": " + res.stderr)
    return res.stdout


class HeaderErrorsEn(unittest.TestCase):
    def test_real_nzd_error_is_shown_in_english(self):
        regime, missing = annotated([ES])
        self.assertEqual(missing, [])
        self.assertEqual(regime["heartbeat"]["errors"], [ES])
        self.assertEqual(regime["heartbeat"]["errors_en"], [EN])
        for c in ENGLISH_HEADERS:
            with self.subTest(panel=c):
                out = render(c, copy.deepcopy(regime))
                self.assertIn("source errors: " + EN, out)
                self.assertNotIn("último dato", out)
                self.assertEqual(PANEL.scan({"header": out}), [])
        mesa = render("mesa", copy.deepcopy(regime))
        self.assertIn("latest observation 2026-12-23 is earlier than calendar minimum 2026-12-29", mesa)
        self.assertNotIn("último dato", mesa)

    def test_old_data_without_english_keeps_the_error_visible_and_rejected(self):
        regime = {"generated_at": None, "heartbeat": {"errors": [ES, "rbnz_last_good_copy: cached"]}}
        for c in ENGLISH_HEADERS + ("usd", "eur"):
            with self.subTest(panel=c):
                out = render(c, copy.deepcopy(regime))
                self.assertIn(ES, out)
                self.assertIn("last good copy: rbnz_last_good_copy: cached", out)
                self.assertTrue(PANEL.scan({"header": out}))

    def test_unknown_spanish_error_is_still_missing_english(self):
        unknown = "texto inventado sin traducción (noviembre de 2026): SIN DATO NUEVO"
        regime, missing = annotated([unknown])
        self.assertTrue(missing)
        self.assertNotIn("errors_en", regime["heartbeat"])
        self.assertTrue(PANEL.scan({"header": render("nzd", regime)}))

    def test_no_errors_and_translated_last_good_copy(self):
        for c in ENGLISH_HEADERS:
            with self.subTest(panel=c):
                self.assertIn("All blocks loaded", render(c, {"heartbeat": {"errors": []}}))
                regime = {"heartbeat": {
                    "errors": [ES, "rbnz_last_good_copy: datos guardados"],
                    "errors_en": [EN, "rbnz_last_good_copy: stored data"],
                }}
                out = render(c, regime)
                self.assertIn("source errors: " + EN, out)
                self.assertIn("last good copy: rbnz_last_good_copy: stored data", out)

    def test_nzd_and_aud_share_the_same_header(self):
        headers = {c: [l for l in lines(c) if "const errorText=" in l] for c in ("aud", "nzd")}
        self.assertEqual(len(headers["nzd"]), 1)
        self.assertEqual(headers["aud"], headers["nzd"])


if __name__ == "__main__":
    unittest.main(verbosity=1)
