"""t569u + t570u (órdenes de Sander 05/07-dic-2026) · CHF · punto 0 de la orden base (ORDEN_ENZO_CHF_PROXIES.md): arreglos previos.

  0.1 Los tipos del SNB (oficial, remuneración hasta / por encima del umbral, factor umbral, tipo especial) y el SARON se leen del fichero vivo
      del SNB interestRates.xlsx (sale el mismo día; SARON T-1). El cubo snbgwdzid queda como histórico: se publica en paquete semanal el
      lunes a las 10:00 CET (no «daily T-1»). Un mismo reloj para todo el cubo (calendario snb_weekly_mon) y otro para todo el fichero
      (snb_rates_daily_t1): un tipo que solo cambia por decisión de política no caduca mientras su fuente esté al día.
  0.2 zirepo: edición mensual con filas diarias (calendario snb_zirepo_edition) y fecha real del dato.
  0.4 Base monetaria: un solo registro (central_bank.monetary_base = snbmoba:N2, «Utilisation: monetary base» = N1 + GB); se quita el
      duplicado banking.monetary_base_monthly.
Las claves de datos 'snbgwdzid:*' se amplían en memoria con las filas de interestRates.xlsx (los CSV de history/chf/snbgwdzid:* siguen
siendo solo del cubo; el fichero vivo tiene su propio histórico 'snbrates:*')."""
from __future__ import annotations

from datetime import date, datetime, timezone
from typing import Dict, List, Optional

from . import quality as Q
from . import series as S
from .series import Series

# cubo snbgwdzid → columna de interestRates.xlsx (mismas magnitudes y unidades: % y factor)
XLSX_OF_CUBE = {"snbgwdzid:LZ": "snbrates:SNBLZ", "snbgwdzid:ENG": "snbrates:Sondersatz", "snbgwdzid:ZIGBL": "snbrates:SNBGIRO1",
                "snbgwdzid:ZIG": "snbrates:SNBGIRO2", "snbgwdzid:ZIABP": "snbrates:Zinsabschlag", "snbgwdzid:FREI": "snbrates:SNBFBF",
                "snbgwdzid:SARON": "snbrates:SARH"}
CAL_DAILY, CAL_CUBE, CAL_ZIREPO = "snb_rates_daily_t1", "snb_weekly_mon", "snb_zirepo_edition"


def _today() -> date:
    return datetime.now(timezone.utc).date()


def merge_daily_file(data: Dict[str, Series]) -> Dict[str, dict]:
    """Amplía cada serie del cubo con las filas del fichero del día (el fichero manda en las fechas que cubre). → {clave: {último del cubo,
    último del fichero, fuente del último dato, diferencias en el solape}}."""
    out = {}
    for ck, xk in XLSX_OF_CUBE.items():
        cube, xl = S.clean(data.get(ck, [])), S.clean(data.get(xk, []))
        if not xl:
            continue
        cd = dict(cube)
        diffs = [(d, cd[d], v) for d, v in xl if d in cd and abs(cd[d] - v) > 1e-9]
        merged = dict(cube)
        merged.update(dict(xl))
        data[ck] = S.clean(sorted(merged.items()))
        out[ck] = {"cube_last": cube[-1][0] if cube else None, "file_last": xl[-1][0], "last_from": "interestRates.xlsx" if (not cube or xl[-1][0] >= cube[-1][0]) else "snbgwdzid",
                   "overlap_mismatches": diffs[:5], "overlap_mismatch_count": len(diffs)}
    return out


def _apply(e: dict, cal: str, cfg: dict) -> None:
    if not isinstance(e, dict) or not e.get("date") or e.get("status") in ("unavailable", "incoherent", "reference"):
        return
    r = Q.real_calendar_freshness(date.fromisoformat(str(e["date"])[:10]), _today(), cal, cfg)
    e["status"] = r["status"] if e.get("status") != "degraded" else "degraded"
    e["calendar_status"] = r["status"]
    for k in ("next_publication", "calendar", "calendar_url", "calendar_label", "published"):
        e.pop(k, None)
        if r.get(k):
            e[k] = r[k]


def point0(cfg: dict, blocks: Dict[str, dict], merged: Dict[str, dict]) -> dict:
    """Aplica 0.1, 0.2 y 0.4 sobre los bloques ya construidos. → resumen para el oplog."""
    done: List[str] = []
    for bname in ("central_bank", "rates"):
        for k, e in ((blocks.get(bname) or {}).get("series") or {}).items():
            sid = (e or {}).get("source_id") or ""
            if sid in XLSX_OF_CUBE:
                m = merged.get(sid) or {}
                from_file = m.get("last_from") == "interestRates.xlsx" and m.get("file_last") == e.get("date")
                e["source_id"] = XLSX_OF_CUBE[sid] if from_file else sid
                e["source_history_id"] = sid
                e["source_note"] = ("interestRates.xlsx (fuente del día, SNB) · histórico del cubo snbgwdzid (paquete semanal del lunes 10:00 CET)" if from_file
                                    else "cubo snbgwdzid (paquete semanal del lunes 10:00 CET); interestRates.xlsx no disponible en esta ejecución")
                e["frequency"] = "daily"
                _apply(e, CAL_DAILY if from_file else CAL_CUBE, cfg)
                done.append("%s.%s" % (bname, k))
            elif sid.startswith("zirepo:"):
                _apply(e, CAL_ZIREPO, cfg)
                e["equivalence_note"] = "SNB zirepo: edición mensual con filas diarias; fecha real del último dato (no del día de publicación)"
                done.append("%s.%s" % (bname, k))
    bk = (blocks.get("banking") or {}).get("series") or {}
    dup = bk.pop("monetary_base_monthly", None) is not None
    mb = ((blocks.get("central_bank") or {}).get("series") or {}).get("monetary_base")
    if isinstance(mb, dict):
        mb["label"] = "Monetary base (SNB, monthly average: banknotes in circulation + sight deposits of domestic banks)"
        mb["label_es"] = "Base monetaria (SNB, media mensual: billetes en circulación + depósitos a la vista de bancos nacionales)"
    return {"calendars_applied": done, "monetary_base_duplicate_removed": dup, "merged": merged}
