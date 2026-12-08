"""Official BoE spot OIS curve from the daily yield curve workbook."""
from datetime import date, datetime
from io import BytesIO
from math import isclose, isfinite
from zipfile import ZipFile

from .providers import ProviderError, requests
from .series import clean


def parse_ois_zip(blob: bytes) -> dict:
    from openpyxl import load_workbook

    out = {"ois_2y": [], "ois_5y": []}
    with ZipFile(BytesIO(blob)) as archive:
        members = [name for name in archive.namelist() if name.startswith("OIS daily data") and name.endswith(".xlsx")]
        if not members:
            raise ProviderError("BoE yield-curve export has no daily OIS workbook")
        for name in members:
            book = load_workbook(BytesIO(archive.read(name)), read_only=True, data_only=True)
            try:
                sheet = next(sheet for sheet in book if sheet.title.lower().endswith(". spot curve"))
                rows = sheet.values
                for row in rows:
                    if str(row[0]).strip().lower() == "years:":
                        columns = {f"ois_{yr}y": next(i for i, header in enumerate(row)
                                                    if isinstance(header, (int, float)) and isclose(header, yr))
                                   for yr in (2, 5)}
                        break
                else:
                    raise ProviderError("BoE spot OIS maturity header missing")
                for row in rows:
                    stamp = row[0]
                    if not isinstance(stamp, date):
                        continue
                    day = stamp.date().isoformat() if isinstance(stamp, datetime) else stamp.isoformat()
                    for key, i in columns.items():
                        value = row[i]
                        if isinstance(value, (float, int)) and isfinite(value):
                            out[key].append((day, float(value)))
            finally:
                book.close()
    if not all(out.values()):
        raise ProviderError("BoE spot OIS has no observations at 2 or 5 years")
    return {key: clean(rows) for key, rows in out.items()}


def fetch_ois(url: str, referrer: str) -> dict:
    headers = {"User-Agent": "Mozilla/5.0 (mesa-macro-fx research)", "Referer": referrer}
    result = requests.get(url, headers=headers, timeout=40)
    if not result.ok:
        raise ProviderError(f"BoE spot OIS download returned HTTP {result.status_code}")
    return parse_ois_zip(result.content)
