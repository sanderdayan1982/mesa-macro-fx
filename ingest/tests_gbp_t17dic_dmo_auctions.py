"""t17dic (orden de Rumi, 17-dic-2026) · GBP · fiscal.dmo_gilt_auction desde la exportación oficial D2.1A.

1 · El parser del PDF D2.1A lee filas con y sin PAOF, gilts indexados (tail N/A → None) y rendimientos negativos.
2 · La serie publicada: value = efectivo captado (£ millones, lo que lee liquidity_reporter), cover y tail aparte,
    display_only (no vota), sin withheld_cause.
3 · Sin descarga ni copia guardada, la entrada retenida anterior no se toca (nunca dato inventado)."""
from __future__ import annotations

import copy
import json
import os

from . import dmo_auctions_gbp as D

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CFG = json.load(open(os.path.join(ROOT, "config", "gbp.json"), encoding="utf-8"))

PDF_LINES = """     10-Dec-2026 4 5/8% Treasury Gilt 2030   4,750.00   1,187.50   5,937.50  5,895.08 3.24     99.286  4.852 0.3
     22-Oct-2026 0 1/8% Index-linked Treasury Gilt 2031 1,000.00 82.43 1,082.43 1,478.24 3.99  95.270  1.141 N/A
     07-Dec-2022 0 1/8% Index-linked Treasury Gilt 2031 700.00 44.65 744.65   940.39  3.24    106.076 -0.558 N/A
     01-Dec-2026 4 5/8% Treasury Gilt 2032 4,750.00 4,750.00 4,679.95 3.25 98.525 4.944 0.3
"""


def test_pdf_rows_with_and_without_paof():
    rows = D.parse_pdf_text(PDF_LINES)
    by = {(r["date"], r["gilt"]): r for r in rows}
    assert len(rows) == 4
    a = by[("2026-12-10", "4 5/8% Treasury Gilt 2030")]
    assert a["nominal_paof_m"] == 1187.5 and a["cash_raised_m"] == 5895.08 and a["bid_to_cover"] == 3.24 and a["tail_bp"] == 0.3
    b = by[("2026-12-01", "4 5/8% Treasury Gilt 2032")]
    assert b["nominal_paof_m"] is None and b["nominal_auction_m"] == 4750.0 and b["cash_raised_m"] == 4679.95
    c = by[("2026-10-22", "0 1/8% Index-linked Treasury Gilt 2031")]
    assert c["tail_bp"] is None and c["nominal_paof_m"] == 82.43
    e = by[("2022-12-07", "0 1/8% Index-linked Treasury Gilt 2031")]
    assert e["yield_aap"] == -0.558 and e["tail_bp"] is None


def _blocks():
    return {"fiscal": {"series": {"dmo_gilt_auction": {"label": "DMO gilt auctions (bid-to-cover and tail)", "status": "unavailable",
                                                     "value": None, "date": None, "withheld_cause": "fuente bloqueada por captcha (DMO)",
                                                     "display_only": True}}}}


def test_apply_publishes_cash_with_cover_tail_apart(tmp_path=None):
    import tempfile
    with tempfile.TemporaryDirectory() as h:
        rows = D.parse_pdf_text(PDF_LINES)
        D._write_hist(h, rows)
        orig = D.load
        D.load = lambda hist_dir, offline=False: {"rows": D._read_hist(h), "route": "xls", "note": None}
        try:
            b = _blocks()
            D.apply(CFG, b, h)
        finally:
            D.load = orig
    e = b["fiscal"]["series"]["dmo_gilt_auction"]
    assert e["value"] == 5895.08 and e["date"] == "2026-12-10"
    assert e["bid_to_cover"] == 3.24 and e["tail_bp"] == 0.3
    assert e["display_only"] is True and "withheld_cause" not in e
    assert e["unit"] == "GBP millions"
    assert e.get("label_en")


def test_no_source_keeps_withheld_entry():
    import tempfile
    with tempfile.TemporaryDirectory() as h:
        orig = D.load
        D.load = lambda hist_dir, offline=False: {"rows": [], "route": "none", "note": "x"}
        try:
            b = _blocks()
            before = copy.deepcopy(b)
            D.apply(CFG, b, h)
        finally:
            D.load = orig
    assert b == before


if __name__ == "__main__":
    test_pdf_rows_with_and_without_paof()
    test_apply_publishes_cash_with_cover_tail_apart()
    test_no_source_keeps_withheld_entry()
    print("tests_gbp_t17dic_dmo_auctions OK")
