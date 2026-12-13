"""t628u / t686u (órdenes de Sander 10-dic y 13-dic-2026) · NZD B2 desde el fichero que el VPS publica en g8-macro-pipeline.

La RBNZ bloquea las IP de centro de datos (el runner de GitHub recibe 403/302 y no hay XLSX), así que la fuente principal del B2 del
refresco NZD es lo que el job g8-nzd-b2-daily del VPS publica en g8-macro-pipeline/data/ (mismo libro hb2-daily-close.xlsx de la RBNZ,
leído por Series Id en el VPS; aquí se lee por GitHub raw). Antes de usarlo, tres controles:
  1. columnas esperadas (cabecera exacta de cada CSV, fechas YYYY-MM-DD, valores numéricos);
  2. frescura por calendario: el B2 del día hábil D sale D+1 15:00 NZT y el VPS lo sube después; el último dato de cada CSV diario
     no puede ser anterior al 3.er día hábil (lun–vie) previo a la fecha de Auckland de hoy (un festivo cabe en el margen);
  3. regresión t611u: la escritura en history/ pasa por append_history_csv → source_regression.guard_series (no se escribe una
     descarga que termina antes o trae menos filas; se mantiene el último dato oficial con held_source_regression e incidencia).
Si el control 1 o 2 falla: se prueba la descarga directa de la RBNZ (respaldo); si tampoco hay B2, las series se mantienen con el
último dato oficial guardado (held_source_regression, kind «disappeared», incidencia en quality.json → /mesa/ STATUS). Nunca se sigue
sin B2 en silencio. Si la descarga directa de la RBNZ funciona, se compara con el fichero del VPS en las fechas comunes (respaldo comparado):
una diferencia es una alerta, y manda el fichero del VPS.
Las filas PROXY de NZD_CASH_ON.csv (relleno con la OCR) NUNCA entran: solo filas oficiales (Status vacío).
El fichero del VPS no trae los swaps (INM.DS01/DS02/DS10/DS61): esas series siguen la regla t614u (se mantienen con su último dato
oficial e incidencia) hasta que el VPS las publique; si aparecen NZD_SWAP_*.csv se leen igual."""
from __future__ import annotations

import csv
import io
from datetime import date, datetime, timedelta, timezone
from typing import Callable, Dict, List, Optional, Tuple

PIPE_RAW = "https://raw.githubusercontent.com/sanderdayan1982/g8-macro-pipeline/main/data/"
HEADER = ["Date", "Value"]
HEADER_CASH = ["Date", "Value", "Status", "Source", "ProxyDate"]
# fichero del VPS → clave B2 de mesa-macro-fx (Series Id de la RBNZ, el mismo que usa fetch_nzd_b2.py en el VPS)
DAILY = {
    "NZD_BILL_30D.csv": "B2:INM.DB01.NZZV",
    "NZD_BILL_60D.csv": "B2:INM.DB02.NZZV",
    "NZD_BILL_90D.csv": "B2:INM.DB03.NZZV",
    "NZD_BOND_1Y.csv": "B2:INM.DG101.NZZCF",
    "NZD_BOND_2Y.csv": "B2:INM.DG102.NZZCF",
    "NZD_BOND_5Y.csv": "B2:INM.DG105.NZZCF",
    "NZD_BOND_10Y.csv": "B2:INM.DG110.NZZCF",
}
SPARSE = {"NZD_CASH_ON.csv": "B2:INM.DN.NZK"}  # solo filas oficiales; la RBNZ no publica los días sin operaciones
OPTIONAL = {"NZD_SWAP_1Y.csv": "B2:INM.DS01.NZZC", "NZD_SWAP_2Y.csv": "B2:INM.DS02.NZZC", "NZD_SWAP_10Y.csv": "B2:INM.DS10.NZZC",
            "NZD_SWAP_2_10_BPS.csv": "B2:INM.DS61.NZZC"}
# clave B2 → entradas publicadas que alimenta (para t614u: mantener con el último dato oficial si la serie no llega)
ENTRIES = {
    "B2:INM.DB01.NZZV": ["INM.DB01.NZZV", "bank_bill_30d"], "B2:INM.DB02.NZZV": ["INM.DB02.NZZV", "bank_bill_60d"],
    "B2:INM.DB03.NZZV": ["INM.DB03.NZZV", "bank_bill_90d"], "B2:INM.DG101.NZZCF": ["INM.DG101.NZZCF", "nzgb_1y"],
    "B2:INM.DG102.NZZCF": ["INM.DG102.NZZCF", "nzgb_2y"], "B2:INM.DG105.NZZCF": ["INM.DG105.NZZCF", "nzgb_5y"],
    "B2:INM.DG110.NZZCF": ["INM.DG110.NZZCF", "nzgb_10y"],
    "B2:INM.DS01.NZZC": ["INM.DS01.NZZC", "swap_1y"], "B2:INM.DS02.NZZC": ["INM.DS02.NZZC", "swap_2y", "mortgage_2y_approx"],
    "B2:INM.DS10.NZZC": ["INM.DS10.NZZC", "swap_10y"], "B2:INM.DS61.NZZC": ["INM.DS61.NZZC", "swap_2_10_spread_bps"],
}
# t694u: corredor de la OCR. Ficheros oficiales del B2 que el VPS publica desde el mismo libro (opcionales hasta que el job los suba).
OPTIONAL.update({"NZD_OCR_RBNZ.csv": "B2:INM.DP1.N", "NZD_ODR_RBNZ.csv": "B2:INM.DD1.N", "NZD_ORRF_RBNZ.csv": "B2:INM.DD2.N"})
OCR, ODR, ORRF = "B2:INM.DP1.N", "B2:INM.DD1.N", "B2:INM.DD2.N"
# OCR de respaldo: data/NZD_OCR.csv de g8-macro-pipeline (BIS WS_CBPOL, prioridad RBNZ > BIS > policy_decisions, t655u). Solo
# completa los días hábiles POSTERIORES al último dato oficial del B2 (nunca reescribe historia oficial de la RBNZ).
OCR_POLICY_FILE = "NZD_OCR.csv"
HEADER_OCR = ["DATE", "OPEN", "HIGH", "LOW", "CLOSE", "VOLUME"]
# Corredor documentado por la RBNZ (decisión t694u por la escalera t687u, URL en el acta):
#  · ODR = OCR: «we set the OCR — the interest rate that banks earn on their deposits with us»
URL_ODR_DOC = "https://www.rbnz.govt.nz/monetary-policy/about-monetary-policy/the-official-cash-rate"
#  · ORRF = OCR + 50 pb: «Overnight Reverse Repo Rate which is OCR plus 50 basis points» (Financial Markets Statement oct-2026)
URL_ORRF_DOC = ("https://www.rbnz.govt.nz/financial-markets/domestic-markets/domestic-markets-media-releases-listing-page/2026/"
                "reserve-bank-financial-markets-statement-october-2026")
ORRF_SPREAD = 0.5
PUBLISHER_ES = "fichero B2 del VPS en g8-macro-pipeline"
PUBLISHER_EN = "VPS B2 file in g8-macro-pipeline"


class B2CheckError(Exception):
    pass


def auckland_today(now: Optional[datetime] = None) -> date:
    now = now or datetime.now(timezone.utc)
    try:
        from zoneinfo import ZoneInfo
        return now.astimezone(ZoneInfo("Pacific/Auckland")).date()
    except Exception:  # noqa — sin tzdata: NZDT (UTC+13) en el verano austral, NZST (UTC+12) el resto
        return (now + timedelta(hours=13 if now.month in (10, 11, 12, 1, 2, 3) else 12)).date()


def min_expected(nz_today: date, business_days: int = 3) -> str:
    d, n = nz_today, 0
    while n < business_days:
        d -= timedelta(days=1)
        if d.weekday() < 5:
            n += 1
    return d.isoformat()


def parse_csv(text: str, name: str, header: List[str], official_only: bool = False) -> List[Tuple[str, float]]:
    rows = list(csv.reader(io.StringIO(text)))
    if not rows or [c.strip() for c in rows[0]] != header:
        raise B2CheckError("%s: columnas %s, se esperaban %s" % (name, rows[0] if rows else None, header))
    out = []
    for r in rows[1:]:
        if not r or not r[0].strip():
            continue
        try:
            datetime.strptime(r[0], "%Y-%m-%d")
        except ValueError:
            raise B2CheckError("%s: fecha no ISO «%s»" % (name, r[0]))
        if official_only and len(r) > 2 and r[2].strip():
            continue  # PROXY u otra marca: nunca entra como dato oficial
        if r[1].strip() in ("", "-"):
            continue  # sin dato, nunca 0
        try:
            out.append((r[0], float(r[1])))
        except ValueError:
            raise B2CheckError("%s: valor no numérico «%s» (%s)" % (name, r[1], r[0]))
    if not out:
        raise B2CheckError("%s: sin filas" % name)
    return sorted(out)


def read_pipeline(fetch_text: Callable[[str], Optional[str]], since: str, nz_today: date) -> Tuple[Dict[str, List[Tuple[str, float]]], dict]:
    """fetch_text(nombre) → texto del CSV o None si no existe. Devuelve ({clave B2: serie desde since}, informe). Lanza B2CheckError si un
    control de los ficheros diarios obligatorios falla (columnas o frescura)."""
    got: Dict[str, List[Tuple[str, float]]] = {}
    floor = min_expected(nz_today)
    last = {}
    for name, key in DAILY.items():
        txt = fetch_text(name)
        if txt is None:
            raise B2CheckError("%s: no está en g8-macro-pipeline" % name)
        ser = parse_csv(txt, name, HEADER)
        last[key] = ser[-1][0]
        if ser[-1][0] < floor:
            raise B2CheckError("%s: último dato %s anterior al mínimo por calendario %s (hoy en Auckland %s)" % (name, ser[-1][0], floor, nz_today))
        got[key] = [p for p in ser if p[0] >= since]
    optional_missing = []
    for table, header, official in ((SPARSE, HEADER_CASH, True), (OPTIONAL, HEADER, False)):
        for name, key in table.items():
            txt = fetch_text(name)
            if txt is None:
                optional_missing.append(key)
                continue
            ser = parse_csv(txt, name, header, official_only=official)
            got[key] = [p for p in ser if p[0] >= since]
            last[key] = ser[-1][0]
    return got, {"source": "pipeline", "min_expected": floor, "nz_today": nz_today.isoformat(), "last": last, "not_published": optional_missing}


def compare(primary: Dict[str, List[Tuple[str, float]]], backup: Dict[str, List[Tuple[str, float]]], tol: float = 1e-9) -> List[str]:
    """Respaldo comparado: diferencias en fechas comunes (el fichero del VPS manda)."""
    diffs = []
    for key, ser in primary.items():
        b = dict(backup.get(key) or [])
        for d, v in ser:
            if d in b and abs(b[d] - v) > tol:
                diffs.append("%s %s: VPS %s · RBNZ directa %s" % (key, d, v, b[d]))
    return diffs


def http_text(name: str, timeout: int = 30) -> Optional[str]:
    import urllib.error
    import urllib.request
    req = urllib.request.Request(PIPE_RAW + name, headers={"User-Agent": "mesa-macro-fx/nzd-b2 (t628u)"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.read().decode("utf-8")
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise B2CheckError("%s: HTTP %s en GitHub raw" % (name, e.code))


def parse_ocr_policy(text: str) -> List[Tuple[str, float]]:
    """NZD_OCR.csv (DATE YYYYMMDD,OPEN,HIGH,LOW,CLOSE,VOLUME) → [(YYYY-MM-DD, CLOSE)] en días hábiles; «-» o vacío = sin dato."""
    rows = list(csv.reader(io.StringIO(text)))
    if not rows or [c.strip() for c in rows[0]] != HEADER_OCR:
        raise B2CheckError("%s: columnas %s, se esperaban %s" % (OCR_POLICY_FILE, rows[0] if rows else None, HEADER_OCR))
    out = []
    for r in rows[1:]:
        if not r or not r[0].strip():
            continue
        try:
            d = datetime.strptime(r[0].strip(), "%Y%m%d").date()
        except ValueError:
            raise B2CheckError("%s: fecha no válida «%s»" % (OCR_POLICY_FILE, r[0]))
        if d.weekday() >= 5 or len(r) < 5 or r[4].strip() in ("", "-"):
            continue
        out.append((d.isoformat(), float(r[4])))
    return sorted(out)


def complete_corridor(got: Dict[str, List[Tuple[str, float]]], hist_last: Dict[str, Optional[str]], hist_ocr: List[Tuple[str, float]],
                      fetch_text: Callable[[str], Optional[str]], nz_today: date) -> dict:
    """t694u: completa OCR / ODR / ORRF después del último dato oficial del B2 (historia o fichero del VPS).
    OCR: NZD_OCR.csv del pipeline (días hábiles > último oficial, ≤ hoy en Auckland). ODR = OCR y ORRF = OCR + 50 pb, como documenta la
    RBNZ (URL_ODR_DOC, URL_ORRF_DOC), solo en fechas posteriores a su último dato oficial. Devuelve el informe (va al oplog)."""
    rep: dict = {}

    def last_of(key):
        ds = [d for d in [hist_last.get(key), (got.get(key) or [(None,)])[-1][0]] if d]
        return max(ds) if ds else ""

    last_ocr = last_of(OCR)
    txt = fetch_text(OCR_POLICY_FILE)
    if txt is not None:
        ext = [p for p in parse_ocr_policy(txt) if p[0] > last_ocr and p[0] <= nz_today.isoformat()]
        if ext:
            got[OCR] = sorted((got.get(OCR) or []) + ext)
            rep["ocr_from_policy_file"] = {"file": OCR_POLICY_FILE, "from": ext[0][0], "to": ext[-1][0], "n": len(ext)}
    else:
        rep["ocr_policy_file_missing"] = True
    ocr_all = dict(hist_ocr)
    ocr_all.update(dict(got.get(OCR) or []))
    for key, f, url in ((ODR, lambda v: v, URL_ODR_DOC), (ORRF, lambda v: round(v + ORRF_SPREAD, 6), URL_ORRF_DOC)):
        lk = last_of(key)
        der = [(d, f(v)) for d, v in sorted(ocr_all.items()) if d > lk]
        if lk and der:
            got[key] = sorted((got.get(key) or []) + der)
            rep["derived_" + key] = {"from": der[0][0], "to": der[-1][0], "n": len(der), "rule": "OCR" if key == ODR else "OCR + 50 pb", "doc": url}
    return rep
