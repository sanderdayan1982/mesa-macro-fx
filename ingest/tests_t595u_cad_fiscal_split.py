"""t595u · CAD: emisión neta de principal y cupones por separado, residuo fiscal sin financiación y conciliaciones.

1. Semana del 1-dic (5 sesiones 2026-12-01…07, history/cad): principal + cupones = v2 (suma interna), cifras exactas.
2. Conciliación diaria de la cuenta del RG: −ΔRG = Δdepósitos a plazo + principal + cupones + residuo, 0 sin explicar (todas las filas);
   1-dic: +900,749 = −20 000 + 10 161,795 + 9 149,506 + 1 589,448.
3. Control semanal contra V36628: cada semana cubierta por el CSV del RG cierra (0 sin explicar en componentes y |V36628 − RG| ≤ cota de
   redondeo de config, con la causa escrita); la semana 25-nov→2-dic queda PENDIENTE (documentado) mientras el CSV del RG no llegue al 2-dic.
4. Un signo (− = drena): fiscal.json, F3/F4 y el boletín llevan el mismo signo; fecha del boletín = la más fresca de lo que cita;
   la v1 no sale ni en el boletín ni en el panel; el residuo es contexto con votes: false.
Ejecutar: python -m ingest.tests_t595u_cad_fiscal_split"""
from __future__ import annotations
import json, os, re, sys

from . import cad_fiscal_split as FS
from . import liquidity_reporter as LR
from .run import _read_hist

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.environ.get("T595U_ROOT", ROOT)
CFG = json.load(open(os.path.join(ROOT, "config", "cad.json")))
SPEC = CFG["blocks"]["fiscal"]["fiscal_flow_ex_financing"]
# t634u: de dato vivo a fixture. [1]-[3] fijan cifras (principal +6 821,795, 1-dic, semanas cerradas): leen las series tal como estaban el
# 8-dic-2026 (ingest/fixtures/t595u/history/cad, commit a03ca30b2, día en que se escribió el test), nunca history/cad vivo. Una revisión oficial
# de la fuente (p. ej. la emisión neta del 3-dic) ya no rompe la lógica. [4] es coherencia entre ficheros publicados, sin cifras fijas: sigue vivo.
H = os.path.join(ROOT, "ingest", "fixtures", "t595u", "history", "cad")
EPS = 1e-6


def chk(c, m, f):
    print(("  ok   " if c else "  FAIL ") + m)
    if not c:
        f.append(m)


def sgn(v):
    return 0 if abs(v) < EPS else (1 if v > 0 else -1)


def series():
    v2, cp = _read_hist(H, "net_issuance_private_v2_daily"), _read_hist(H, "bond_coupons_net_daily")
    pr, cg = FS.split(v2, cp)
    return v2, pr, cg


def t_week(f):
    print("[1] semana del 1-dic")
    v2, pr, cg = series()
    w = lambda s: sum(v for d, v in s if "2026-12-01" <= d <= "2026-12-07")
    n = len([d for d, _ in v2 if "2026-12-01" <= d <= "2026-12-07"])
    chk(n == 5, "5 sesiones en la ventana (%d)" % n, f)
    chk(abs(w(pr) - 6821.795) < EPS, "principal = +6 821,795 (%.3f)" % w(pr), f)
    chk(abs(w(cg) - 9149.506) < EPS, "cupones = +9 149,506 (%.3f)" % w(cg), f)
    chk(abs(w(pr) + w(cg) - w(v2)) < EPS, "principal + cupones = v2 (%.3f)" % w(v2), f)


def t_daily(f):
    print("[2] conciliación diaria RG")
    _, pr, cg = series()
    rows = FS.residual_daily(_read_hist(H, "rg_closing_balance"), _read_hist(H, "rg_term_deposits"), pr, cg)
    chk(len(rows) > 0, "%d días conciliados" % len(rows), f)
    bad = [r for r in rows if abs(r["minus_d_rg"] - (r["d_term_deposits"] + r["principal"] + r["coupons"] + r["residual"])) > 1e-3]
    chk(not bad, "0 sin explicar en todas las filas", f)
    r = next((r for r in rows if r["date"] == "2026-12-01"), None)
    chk(r is not None and (r["minus_d_rg"], r["d_term_deposits"], r["principal"], r["coupons"], r["residual"]) == (900.749, -20000.0, 10161.795, 9149.506, 1589.448),
        "1-dic: +900,749 = −20 000 + 10 161,795 + 9 149,506 + 1 589,448 (%s)" % r, f)
    chk(not any("sin explicar" in json.dumps(x, ensure_ascii=False) for x in rows), "el residuo nunca se rotula «sin explicar»", f)
    return rows


def t_weekly(f, rows):
    print("[3] control semanal contra V36628")
    close = _read_hist(H, "rg_closing_balance")
    bound = float(SPEC["v36628_rounding_bound"])
    wk = FS.weekly_control(_read_hist(H, "V36628"), close, rows, bound)
    closed = [w for w in wk if w["result"] == "CERRADA"]
    chk(any(w["week"] == "2026-11-18→2026-11-25" for w in closed), "semana 18→25-nov CERRADA", f)
    for w in closed:
        chk(abs(w["unexplained_components"]) < 1e-3 and abs(w["v36628_minus_rg"]) <= bound and (w["v36628_minus_rg"] == 0 or w["cause"]),
            "%s: 0 sin explicar en componentes, V36628 − RG = %s (%s)" % (w["week"], w["v36628_minus_rg"], w["cause"] or "exacto"), f)
    chk(not [w for w in wk if w["result"] == "ABIERTA"], "ninguna semana ABIERTA", f)
    chk(all(w["cause"] for w in wk if w["result"] in ("SIN_SALDO", "PENDIENTE")), "semanas sin saldo RG con la causa escrita: %s" % [w["week"] for w in wk if w["result"] == "SIN_SALDO"], f)
    t = next((w for w in wk if w["week"] == "2026-11-25→2026-12-02"), None)
    if t and t["result"] == "PENDIENTE":
        print("  SKIP documentado: 25-nov→2-dic %s" % t["cause"])
        chk("2026-12-02" in t["cause"], "la causa nombra el saldo que falta", f)
    else:
        chk(t is not None and t["result"] == "CERRADA", "25-nov→2-dic CERRADA ahora que el CSV del RG la cubre", f)


def _num(txt, rx):
    m = re.search(rx, txt)
    if not m:
        return None
    s = m.group(1).replace("−", "-").replace("+", "").replace(".", "").replace(",", ".")
    return float(s)


def t_signs(f):
    print("[4] un signo y frescura (data/cad)")
    fi = json.load(open(os.path.join(DATA, "data", "cad", "fiscal.json")))
    ag = json.load(open(os.path.join(DATA, "data", "cad", "agent.json")))
    D = fi["derived"]
    pv, cv = D["net_issuance_principal_5d"]["value"], D["bond_coupons_net_5d"]["value"]
    f4, f3 = ag["daily_log"]["F4"], ag["daily_log"]["F3"]
    lb = ag["liquidity_bulletin"]
    tm = lb["treasury_message"]
    p4 = _num(f4, r"principal en cinco sesiones ([−+]?[\d.,]+) mm")
    c4 = _num(f4, r"gasto público\) en cinco sesiones ([−+]?[\d.,]+) mm")
    mb = re.search(r"principal en 5 sesiones: ([−+]?)C\$([\d.,]+) mm", tm)
    mc = re.search(r"gasto público\) en 5 sesiones: ([−+]?)C\$([\d.,]+) mm", tm)
    chk(p4 is not None and sgn(p4) == sgn(pv), "F4 principal %s, fiscal.json %s" % (p4, pv), f)
    chk(c4 is not None and sgn(c4) == sgn(cv), "F4 cupones %s, fiscal.json %s" % (c4, cv), f)
    chk(mb is not None and sgn({"−": -1, "+": 1, "": 0}[mb.group(1)]) == sgn(pv), "boletín principal %s, fiscal.json %s" % (mb.group(0) if mb else None, pv), f)
    chk(mc is not None and sgn({"−": -1, "+": 1, "": 0}[mc.group(1)]) == sgn(cv), "boletín cupones %s, fiscal.json %s" % (mc.group(0) if mc else None, cv), f)
    eff = "(drena)" if pv < 0 else "(inyecta)" if pv > 0 else ""
    chk(eff in tm.split("cupones")[0], "efecto del principal en el boletín: «%s»" % eff, f)
    wv = D["fiscal_flow_weekly_valet"]["value"]
    w3 = _num(f3, r"semana ([−+]?[\d.,]+) mm CAD")
    chk(w3 is not None and sgn(w3) == sgn(wv), "F3 lectura semanal %s, fiscal.json %s" % (w3, wv), f)
    cited = [lb_d for lb_d in (D["net_issuance_principal_5d"]["date"], D["bond_coupons_net_5d"]["date"],
                               (D.get("fiscal_flow_ex_financing_daily") or {}).get("date"), lb.get("treasury_date") and None) if lb_d]
    ga = json.load(open(os.path.join(DATA, "data", "cad", "central_bank.json")))["series"]["government_account"]["date"]
    chk(lb["treasury_date"] == max(cited + [ga]), "fecha del boletín (Tesoro) %s = la más fresca de lo citado %s" % (lb["treasury_date"], max(cited + [ga])), f)
    chk("emisión neta al sector privado" not in tm and "net issuance to the private sector" not in tm, "la v1 no está en el boletín", f)
    html = open(os.path.join(ROOT, "cad", "index.html")).read()
    chk("card('fiscal','net_issuance'," not in html and "'net_issuance_v2_5d'" not in html, "ni la v1 ni la suma v2 tienen tarjeta en el panel", f)
    for k in ("net_issuance_principal_5d", "bond_coupons_net_5d", "fiscal_flow_ex_financing_daily"):
        chk("card('fiscal','%s'" % k in html, "tarjeta %s en el panel" % k, f)
    r = D.get("fiscal_flow_ex_financing_daily") or {}
    chk(r.get("votes") is False and r.get("label_en") == "Fiscal flow ex financing (residual: taxes − spending)" and r.get("label_es"),
        "residuo: votes false, label_en literal, label_es", f)
    for k in ("net_issuance_principal_5d", "bond_coupons_net_5d"):
        chk(bool(D[k].get("label_en")) and bool(D[k].get("label_es")) and D[k].get("votes") is False, "%s con label_en, label_es y votes false" % k, f)
    chk("incomplete" in (D["net_issuance"].get("internal_note") or ""), "v1 interna: «incomplete (excl. coupons/redemptions)»", f)


def t_format(f):
    print("[5] formato del boletín con signo de la mesa")
    fi = {"derived": {"net_issuance_principal_5d": {"value": -3732.0, "date": "2026-12-07"}, "bond_coupons_net_5d": {"value": 9149.506, "date": "2026-12-07"}}}
    t, d = LR._cad_split(fi, "es")
    chk("−C$3,73 mm (drena)" in t and "+C$9,15 mm (inyecta)" in t and d == "2026-12-07", t, f)
    t, _ = LR._cad_split(fi, "en")
    chk("−C$3.73 bn (drains)" in t and "+C$9.15 bn (injects)" in t, t, f)


def main():
    f = []
    t_week(f)
    rows = t_daily(f)
    t_weekly(f, rows)
    t_signs(f)
    t_format(f)
    print("%d failures" % len(f))
    return 1 if f else 0


if __name__ == "__main__":
    sys.exit(main())
