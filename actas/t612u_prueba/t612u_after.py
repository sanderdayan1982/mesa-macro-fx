"""Apply the t612u block changes to the SAME inputs (data/ + history/ of main), using the branch's own functions."""
import csv, json, os
from ingest import series as S


def _h(inputs, c, k):
    p = os.path.join(inputs, "history", c, k + ".csv")
    if not os.path.exists(p):
        return []
    rows = list(csv.reader(open(p)))[1:]
    return [(r[0], float(r[1])) for r in rows if len(r) > 1 and r[1] != ""]


def apply(c, blocks, inputs):
    cfg = json.load(open(os.path.join("config", c + ".json")))
    D = blocks["fiscal"]["derived"]
    if c == "usd":
        from ingest.blocks_usd import net_issuance_cash_card
        D["net_issuance_cash_5d"] = net_issuance_cash_card(cfg, _h(inputs, c, "DTS:debt_issues"), _h(inputs, c, "DTS:debt_redemptions"))
    if c == "eur":
        from ingest.blocks_eur_v04 import coupons_in_window
        ni = [x for x in _h(inputs, c, "net_issuance_private_daily") if x[0] <= D["net_issuance_private_5d"]["date"]]
        D["net_issuance_private_5d"]["coupons_5d"] = coupons_in_window(ni, _h(inputs, c, "coupons_paid_all"))
        D["net_issuance_private_5d"]["equivalence_note"] = "incluye cupones (pieza 1); se separarán al abrir el EUR · " + D["net_issuance_private_5d"].get("equivalence_note", "")
    if c == "nzd":
        from ingest.blocks_nzd_v04 import coupons_market_card
        from ingest.blocks import entry
        cp = dict(_h(inputs, c, "coupons_market_paid"))
        ni = [x for x in _h(inputs, c, "net_issuance_private_daily") if x[0] <= D["net_issuance_private_daily"]["date"]]
        ni_ex = [(d, round(v - cp.get(d, 0.0), 3)) for d, v in ni]
        old5 = D["net_issuance_private_5d"]["value"]
        unit = cfg["units"]["balance_sheet"]
        D["net_issuance_private_daily"].update(value=ni_ex[-1][1])
        wk = S.rolling_sum(ni_ex, 5)
        D["net_issuance_private_5d"].update(value=wk[-1][1])
        D["coupons_market_5d"] = coupons_market_card(cfg, list(cp.items()), ni_ex)
        print("nzd net5 before %s after %s coupons5 %s" % (old5, wk[-1][1], D["coupons_market_5d"]["value"]))
    return blocks
