"""t595u · CAD: net issuance split (principal vs coupons), daily fiscal residual ex financing and the reconciliations.

Desk sign everywhere (− = drains reserves, + = injects), as fiscal.json:
  principal_d = v2_d − coupons_d   (−issued + bond redemptions + T-bill maturities + repurchases, all net of BoC holdings)
  coupons_d   = GoC coupons paid to the private sector (interest = public spending, not debt management)
Daily identity on the Receiver General account at the BoC (RG CSV, PSPC):
  −ΔRG_closing = ΔRG_term_deposits + principal + coupons + residual
  residual = fiscal flow ex financing (taxes − spending, i.e. the pure fiscal balance of the day): context, votes: false.
Weekly control: ΔV36628 (Wednesday to Wednesday, Valet, whole millions) against ΔRG_closing of the same Wednesdays
(GOCCADDEPBOC ≡ V36628, config t510u). Closes with 0 unexplained or with the written cause (rounding bound from config)."""
from __future__ import annotations
from typing import Dict, List, Optional, Tuple

Series = List[Tuple[str, float]]


def split(v2: Series, coupons: Series) -> Tuple[Series, Series]:
    cp = {d: v for d, v in coupons if v is not None}
    pr = [(d, round(v - cp.get(d, 0.0), 3)) for d, v in v2 if v is not None]
    cg = [(d, round(cp.get(d, 0.0), 3)) for d, v in v2 if v is not None]
    return pr, cg


def residual_daily(close: Series, td: Series, principal: Series, coupons: Series) -> List[dict]:
    """one row per RG date with the previous RG date, flows of the v2 grid in (prev, d] summed."""
    tdm = dict(td)
    rows = []
    for (d0, c0), (d1, c1) in zip(close, close[1:]):
        if d0 not in tdm or d1 not in tdm:
            continue
        p = sum(v for d, v in principal if d0 < d <= d1)
        c = sum(v for d, v in coupons if d0 < d <= d1)
        if not any(d0 < d <= d1 for d, _ in principal):
            continue                      # v2 grid does not cover the day: no residual (never imputed)
        m_rg = -(c1 - c0)
        d_td = tdm[d1] - tdm[d0]
        res = m_rg - d_td - p - c
        rows.append({"date": d1, "prev": d0, "minus_d_rg": round(m_rg, 3), "d_term_deposits": round(d_td, 3), "principal": round(p, 3),
                     "coupons": round(c, 3), "residual": round(res, 3),
                     "unexplained": round(m_rg - (d_td + p + c + round(res, 3)), 3)})
    return rows


def weekly_control(v36628: Series, close: Series, rows: List[dict], bound: float) -> List[dict]:
    cm = dict(close)
    last_rg = close[-1][0] if close else None
    out = []
    start = rows[0]["prev"] if rows else "9999"     # only weeks fully inside the residual coverage (v2 dense grid)
    for (w0, v0), (w1, v1) in zip(v36628, v36628[1:]):
        if w0 < start:
            continue
        if w1 not in cm or w0 not in cm:
            miss = w1 if w1 not in cm else w0
            if last_rg and miss > last_rg:
                out.append({"week": "%s→%s" % (w0, w1), "result": "PENDIENTE", "result_en": "PENDING",
                            "cause": "el CSV del RG llega hasta %s; falta el saldo del %s" % (last_rg, miss),
                            "cause_en": "the RG CSV runs to %s; the %s balance is missing" % (last_rg, miss)})
            else:
                out.append({"week": "%s→%s" % (w0, w1), "result": "SIN_SALDO", "result_en": "NO_BALANCE",
                            "cause": "el CSV del RG no tiene fila del %s (día sin publicación en la fuente)" % miss,
                            "cause_en": "the RG CSV has no row for %s (no publication that day)" % miss})
            continue
        wk = [r for r in rows if w0 < r["date"] <= w1]
        comp = sum(r["d_term_deposits"] + r["principal"] + r["coupons"] + r["residual"] for r in wk)
        m_rg = -(cm[w1] - cm[w0])
        m_v = -(v1 - v0)
        unexpl_rg = round(m_rg - comp, 3)
        diff = round(m_v - m_rg, 3)
        st = "CERRADA" if abs(unexpl_rg) < 1e-6 and abs(diff) <= bound else "ABIERTA"
        out.append({"week": "%s→%s" % (w0, w1), "result": st, "result_en": "CLOSED" if st == "CERRADA" else "OPEN",
                    "minus_d_v36628": m_v, "minus_d_rg": round(m_rg, 3), "components_sum": round(comp, 3),
                    "unexplained_components": unexpl_rg, "v36628_minus_rg": diff,
                    "cause": ("redondeo: V36628 se publica en millones enteros (|dif| ≤ %s)" % bound) if diff and st == "CERRADA" else ("" if st == "CERRADA" else "diferencia fuera de la cota de redondeo"),
                    "cause_en": ("rounding: V36628 is published in whole millions (|diff| ≤ %s)" % bound) if diff and st == "CERRADA" else ("" if st == "CERRADA" else "difference beyond the rounding bound")})
    return out
