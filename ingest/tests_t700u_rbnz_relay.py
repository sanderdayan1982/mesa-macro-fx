"""t700u · el libro oficial de la RBNZ se pide al relevo G8NET (t334u) si la descarga directa da 403, antes de la instantánea."""
import os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from ingest import providers_nzd as P
from ingest.providers import ProviderError

def main():
    calls = []
    def fake(url, binary=False, **k):
        calls.append(url)
        if url.startswith(P.RBNZ_FILES):
            raise ProviderError("HTTP 403 (blocked/throttled)")
        return b"PK-relay"
    orig = P._http
    P._http = fake
    try:
        d = tempfile.mkdtemp()
        prov = P.RbnzTableProvider(raw_dir=d)
        prov.MIN_GAP_S = 0
        assert prov._blob("d-f-r/d12/hd12.xlsx", "D12") == b"PK-relay", "debe usar el relevo"
        assert calls[0].startswith(P.RBNZ_FILES) and "/proxy/rbnz/" in calls[1], calls
        assert open(os.path.join(d, "D12.xlsx"), "rb").read() == b"PK-relay", "la instantánea se renueva con el libro del relevo"
        def both(url, binary=False, **k):
            raise ProviderError("HTTP 403")
        P._http = both
        open(os.path.join(d, "D3.xlsx"), "wb").write(b"PK-snap")
        assert prov._blob("d-f-r/d3/hd3.xlsx", "D3") == b"PK-snap", "sin relevo: instantánea como antes"
        try:
            prov._blob("d-f-r/d10/hd10.xlsx", "D10"); raise AssertionError("sin nada debe fallar")
        except ProviderError:
            pass
    finally:
        P._http = orig
    print("OK tests_t700u_rbnz_relay")

if __name__ == "__main__":
    main()
