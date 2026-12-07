"""t569u / t570u CHF: validación reproducible de las aproximaciones (2.1, 2.2, 3.3, 5) y distribución SARON − tipo oficial por tramo.

Lee el histórico del repo (history/chf/*.csv) y, donde el histórico del repo no llega a enero de 2021, la fuente primaria del SNB
(curva de la Confederación del almacén SNB1A.SNB.NSS.KZS.EID y SARON del cubo snbgwdzid desde 2021-01-01) y el Excel de la EFV
de logs/chf/raw. Escribe validation/chf_t569u_*.csv y validation/chf_t569u_resultados.json. Solo estudio; no toca data/.
Uso: python tools/t569u_validacion_chf.py"""
import csv, json, os, re, sys
from datetime import date
import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
H = os.path.join(ROOT, "history", "chf")
OUT = os.path.join(ROOT, "validation")
RES = {}


def h(name):
    p = os.path.join(H, "%s.csv" % name)
    if not os.path.exists(p):
        p = os.path.join(H, "_retiradas", "%s.csv" % name)
    rows = [r for r in csv.reader(open(p)) if r and r[0] != "date" and r[1] not in ("", "None")]
    s = pd.Series({pd.Timestamp(r[0]): float(r[1]) for r in rows}).sort_index()
    return s


def mlab(s):
    x = s.copy(); x.index = x.index.to_period("M").astype(str); return x


def stats(name, proxy, target, start="2021-01", unit=""):
    df = pd.concat([proxy.rename("p"), target.rename("t")], axis=1).dropna()
    df = df[df.index >= start]
    dp, dt = df.p.diff(), df.t.diff()
    m = pd.concat([dp, dt], axis=1).dropna()
    hit = np.sign(m.iloc[:, 0]) == np.sign(m.iloc[:, 1])
    err = df.p - df.t
    r = dict(name=name, period="%s..%s" % (df.index.min(), df.index.max()), n=int(len(df)),
             corr_niveles=round(float(df.p.corr(df.t)), 4), corr_cambios=round(float(dp.corr(dt)), 4),
             error_medio=round(float(err.mean()), 4), error_abs_medio=round(float(err.abs().mean()), 4),
             nivel_medio_objetivo=round(float(df.t.abs().mean()), 3),
             direccion_pct=round(100 * float(hit.mean()), 1), meses_falla=[str(x) for x in m.index[~hit.values]], unidad=unit)
    RES[name] = r
    df.assign(error=err).to_csv(os.path.join(OUT, "chf_t569u_%s.csv" % name), index_label="periodo")
    return r


def snb_live():
    """Curva NSS 5/10 años y SARON desde 2021-01-01 (fuente primaria; el histórico del repo empieza en 2024-03)."""
    from ingest import providers_chf as PC
    c = PC.SnbCubeProvider()
    today = date.today().isoformat()
    nss = c.fetch("SNB1A.SNB.NSS.KZS.EID", "LAUFZEIT(J05M0,J10M0),ZEITPUNKT(A1100),frequency(P1D_L),AGGREGATIONSMETHODE(ZZ)", "2021-01-01", today, warehouse=True)
    zid = c.fetch("snbgwdzid", "D0(SARON,LZ)", "2021-01-01", today)
    f = lambda ser: pd.Series({pd.Timestamp(d): v for d, v in ser}).sort_index()
    return f(nss["nss:J05M0"]), f(nss["nss:J10M0"]), f(zid["snbgwdzid:SARON"]), f(zid["snbgwdzid:LZ"])


def main():
    os.makedirs(OUT, exist_ok=True)
    # ── 2.1 cumplimiento de reservas mínimas ──
    gu, ga, egp, gn = h("snbgwdmigirow:GU"), mlab(h("bamire:TB|GA")), mlab(h("bamire:TB|EGP")), mlab(h("bamire:TB|GN"))
    g19 = gu[gu.index.day == 19]
    g19.index = [str(pd.Period(d, freq="M") - 1) for d in g19.index]  # GU del 19 = media del periodo 20(M-1)..19(M); bamire lo fecha en M-1
    stats("2_1_GU19_vs_GN", g19, gn, unit="CHF mn")
    stats("2_1_cumplimiento_GU19_GAlag_vs_EGP", 100 * g19 / ga.shift(1), egp, unit="%")
    # ── 2.2 base monetaria ──
    gi, nb = h("snbgwdchfsgw:GI"), mlab(h("snbbipo:N"))
    n0 = mlab(h("snbmoba:N0"))
    gim = gi.groupby(gi.index.to_period("M")).mean(); gim.index = gim.index.astype(str)
    stats("2_2_base_mediaGI_mas_Nlag_vs_snbmoba", gim + nb.shift(1), n0, unit="CHF mn")
    # ── 3.3 MMDRC 3 meses ──
    x = pd.ExcelFile(os.path.join(ROOT, "logs", "chf", "raw", "efv_mmdrc.xlsx"))
    rows = []
    for sh in x.sheet_names:  # la disposición de columnas cambia por año: se localiza la fila de cabecera «Auction» y las columnas por nombre
        d = pd.read_excel(x, sheet_name=sh, header=None)
        hr = next((i for i in d.index if str(d.iloc[i, 0]).strip().lower() == "auction"), None)
        if hr is None:
            continue
        hdr = [re.sub(r"\s+", " ", str(v)).strip().lower() for v in d.iloc[hr]]
        cd = next(i for i, v in enumerate(hdr) if "(days)" in v)
        cy = next(i for i, v in enumerate(hdr) if v.startswith("yield"))
        for _, r in d.iloc[hr + 1:].iterrows():
            try:
                dt, days, y = pd.to_datetime(r[0]), float(r[cd]), float(r[cy])
            except Exception:
                continue
            if not np.isnan(y):
                rows.append((dt, days, y * 100))  # punto 0.6: el Excel trae tanto por uno → %
    mm = pd.DataFrame(rows, columns=["date", "days", "y"]).drop_duplicates()
    mm3 = mm[(mm.days >= 80) & (mm.days <= 100)].set_index("date")["y"].sort_index()
    last3 = mm3.groupby(mm3.index.to_period("M")).last(); last3.index = last3.index.astype(str)
    stats("3_3_mmdrc3m_ultima_subasta_vs_EG3M", last3, mlab(h("zimoma:EG3M")), unit="pp")
    RES["3_3_ultimo_dato"] = {"fecha": str(mm3.index[-1].date()), "dias": float(mm[mm.date == mm3.index[-1]].days.iloc[0]), "rendimiento_pct": round(float(mm3.iloc[-1]), 4)}
    # ── 5 hipotecas fijas 5 y 10 años ──
    y5, y10, sar, lz = snb_live()
    for lab, y, code in (("5y", y5, "zikrepro:05Q|50"), ("10y", y10, "zikrepro:05Q|10")):
        mort = mlab(h(code))
        ym = y.groupby(y.index.to_period("M")).mean(); ym.index = ym.index.astype(str)
        spread = (mort - ym).dropna()
        proxy = ym + spread.rolling(12).mean().shift(1)  # solo meses pasados
        stats("5_hipoteca_%s_confed_mas_dif12" % lab, proxy, mort, start="2022-01", unit="pp")
    # ── distribución SARON − tipo oficial por tramo (t569u 1.2) ──
    lzd = lz.reindex(sar.index, method="ffill")
    sp = ((sar - lzd) * 100).dropna()
    cuts = [("2021-01-01", "tipo −0,75 %"), ("2022-06-17", "subida a −0,25 %"), ("2022-09-23", "tipo +0,50 %, fin de tipos negativos, umbral escalonado"),
            ("2024-03-22", "bajadas 2024"), ("2025-06-20", "tipo oficial 0 % (anuncio 19-jun-2025)"),
            ("2026-03-02", "factor umbral 16,5 → 15 (comunicado 26-ene-2026)"), ("2026-07-01", "tipo especial: tipo + 0,50 → tipo + 0,25 (interestRates.xlsx)"),
            ("2026-08-03", "factor umbral 15 → 13,5 (comunicado 22-jun-2026, efectivo 1-ago-2026)")]
    from scipy.stats import ks_2samp, mannwhitneyu
    segs = []
    for i, (d0, lab) in enumerate(cuts):
        d1 = cuts[i + 1][0] if i + 1 < len(cuts) else None
        s = sp[(sp.index >= d0) & ((sp.index < d1) if d1 else True)]
        segs.append((d0, lab, s))
    tab = []
    for i, (d0, lab, s) in enumerate(segs):
        row = dict(desde=d0, cambio=lab, n=int(len(s)), media_pb=round(float(s.mean()), 2), mediana_pb=round(float(s.median()), 2),
                   p20=round(float(s.quantile(.2)), 2), p80=round(float(s.quantile(.8)), 2), p97=round(float(s.quantile(.97)), 2), min=float(s.min()), max=float(s.max()))
        if i:
            prev = segs[i - 1][2]
            row["ks_p_vs_anterior"] = round(float(ks_2samp(prev, s).pvalue), 5)
            row["mw_p_vs_anterior"] = round(float(mannwhitneyu(prev, s).pvalue), 5)
            row["dif_mediana_pb"] = round(float(s.median() - prev.median()), 2)
        tab.append(row)
    RES["era_saron_menos_tipo"] = tab
    sp.to_frame("saron_menos_tipo_pb").to_csv(os.path.join(OUT, "chf_t569u_saron_menos_tipo_diario.csv"), index_label="fecha")
    json.dump(RES, open(os.path.join(OUT, "chf_t569u_resultados.json"), "w"), ensure_ascii=False, indent=1)
    for k, v in RES.items():
        print(k, json.dumps(v, ensure_ascii=False)[:700])


if __name__ == "__main__":
    main()
