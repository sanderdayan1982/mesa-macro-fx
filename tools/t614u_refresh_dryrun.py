"""t614u (orden de Sander, 9-dic-2026, punto 4) · prueba en seco del refresco de las 8 monedas en el CI de cada PR.

Por qué: el smoke y el panel-check solo miran el dato ya publicado. Dos roturas llegaron a main sin verse: la regla «else» del schema
de la #46 (el NZD no pasa ingest.validate en un refresco nuevo) y rates.json signals.label_es ausente en el CAD (refresco nuevo).

Qué hace, por moneda (USD, EUR, GBP, JPY, AUD, NZD, CAD, CHF):
  1) copia el árbol de trabajo (sin .git) a un directorio temporal: nada se publica ni se commitea, el checkout no se toca;
  2) corre el pipeline completo `python -m ingest.run --ccy X --lane all --no-rss` SIN RED (espacio de red vacío con `unshare -rn`):
     cada proveedor cae a lo guardado (history/, logs/<ccy>/raw = la última descarga, cachés), igual que un refresco con la fuente caída.
     Así el CI es determinista y no depende de ninguna web. Si no se puede cortar la red, la prueba falla (nunca corre con red);
  3) pasa sobre esa salida las mismas barreras que bloquean el refresco real:
       ingest.validate --ccy X · tests_v04 --ccy activation · tests_t548u_en · t563u_refresh_gate --ccy X --run-tests (--no-log);
     se ejecutan todas aunque falle una, para ver todos los bloqueos y no solo el primero;
  4) si una barrera falla, sale con 1 y nombra la moneda, la barrera y TODAS sus líneas de error (anotación ::error, resumen del job y
     report JSON). Al final comprueba que el checkout sigue igual que antes (git status).
`ingest.run` puede salir con 2 (errores de fuente: sin red es lo esperado); cualquier otro código distinto de 0 es una rotura.

Uso: python tools/t614u_refresh_dryrun.py --ccy nzd [--ccy cad ...|--ccy all] [--no-browser] [--report out.json] [--keep]
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CCYS = ("usd", "eur", "gbp", "jpy", "aud", "nzd", "cad", "chf")
INGEST_OK_RC = (0, 2)   # 2 = el refresco terminó con errores de fuente (sin red es lo esperado)
ERROR_RX = re.compile(r"(\bERR\b|\bFAIL|SCHEMA|MISSING|HEARTBEAT|Traceback|Error\b|Exception|error:|ausente|missing|AssertionError|✗)", re.I)
NO_NET_PROBE = "import socket,sys\ntry:\n socket.create_connection(('1.1.1.1',443),3)\nexcept OSError:\n sys.exit(0)\nsys.exit(1)\n"
SECRET_ENV = ("TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID", "GITHUB_TOKEN", "GH_TOKEN")


def barriers(ccy: str, browser: bool = True) -> list:
    """Las barreras del refresco real (refresh-*.yml), en el mismo orden. Devuelve [(nombre, argv)]."""
    py = sys.executable
    gate = [py, "tools/t563u_refresh_gate.py", "--ccy", ccy, "--no-log"] + (["--run-tests"] if browser else [])
    return [
        ("ingest.validate", [py, "-m", "ingest.validate", "--ccy", ccy]),
        ("tests_v04 --ccy activation", [py, "-m", "ingest.tests_v04", "--ccy", "activation"]),
        ("tests_t548u_en", [py, "-m", "ingest.tests_t548u_en"]),
        ("t563u_refresh_gate" + (" --run-tests" if browser else ""), gate),
    ]


def no_net_prefix() -> list:
    """Prefijo que deja el proceso sin red. Falla (RuntimeError) si no se puede: la prueba nunca corre con red."""
    for pre in (["unshare", "-rn", "--"], ["unshare", "-n", "--"]):
        try:
            r = subprocess.run(pre + [sys.executable, "-c", NO_NET_PROBE], capture_output=True, text=True, timeout=60)
        except (OSError, subprocess.TimeoutExpired):
            continue
        if r.returncode == 0:
            return pre
    raise RuntimeError("no se puede cortar la red (unshare -rn / -n); en el runner: sudo sysctl -w kernel.apparmor_restrict_unprivileged_userns=0")


def error_lines(out: str) -> list:
    """Todas las líneas de error de una salida (no solo la última). Si ninguna casa con el patrón, la salida entera."""
    lines = [x.rstrip() for x in (out or "").splitlines() if x.strip()]
    hits = [x for x in lines if ERROR_RX.search(x)]
    return hits or lines


def failed_gate_tests(out: str) -> list:
    """Módulos que la barrera t563u --run-tests marcó con rc distinto de 0 («GATE TEST <módulo> <rc>»)."""
    return [m for m, rc in re.findall(r"(?m)^GATE TEST (\S+) (\d+)\s*$", out or "") if rc != "0"]


def _env() -> dict:
    env = {k: v for k, v in os.environ.items() if k not in SECRET_ENV}
    env.update(PYTHONDONTWRITEBYTECODE="1", T614U_DRYRUN="1", PYTHONUNBUFFERED="1", T531U_REQUIRE_BROWSER="1")
    return env


def _run(argv: list, cwd: str, timeout: int) -> tuple:
    t0 = time.time()
    try:
        r = subprocess.run(argv, cwd=cwd, env=_env(), capture_output=True, text=True, timeout=timeout)
        rc, out = r.returncode, (r.stdout or "") + (r.stderr or "")
    except subprocess.TimeoutExpired as e:
        rc, out = 124, "%s%s\ntimeout tras %ds" % (e.stdout or "", e.stderr or "", timeout)
    return rc, out, round(time.time() - t0, 1)


def copy_tree(dst: str) -> str:
    work = os.path.join(dst, "repo")
    shutil.copytree(ROOT, work, symlinks=True, ignore=shutil.ignore_patterns(".git", "__pycache__", "node_modules", ".pytest_cache"))
    return work


def dry_run(ccy: str, browser: bool = True, keep: bool = False, net_prefix=None, ingest_timeout: int = 1500, barrier_timeout: int = 1500) -> dict:
    res = {"ccy": ccy, "steps": [], "ok": True}
    tmp = tempfile.mkdtemp(prefix="t614u_%s_" % ccy)
    try:
        work = copy_tree(tmp)
        res["workdir"] = work if keep else None
        try:
            pre = net_prefix if net_prefix is not None else no_net_prefix()
        except RuntimeError as e:
            res["steps"].append({"barrier": "sin red", "rc": 1, "ok": False, "secs": 0, "errors": [str(e)], "output": str(e)})
            res["ok"] = False
            return res
        rc, out, secs = _run(pre + [sys.executable, "-m", "ingest.run", "--ccy", ccy, "--lane", "all", "--no-rss"], work, ingest_timeout)
        ok = rc in INGEST_OK_RC
        tail = [x for x in out.splitlines() if x.startswith("regime=")]
        res["steps"].append({"barrier": "ingest.run (sin red)", "rc": rc, "ok": ok, "secs": secs,
                             "errors": [] if ok else error_lines(out), "output": out, "summary": tail[-1][:300] if tail else ""})
        res["ok"] &= ok
        for name, argv in barriers(ccy, browser):
            rc, out, secs = _run(argv, work, barrier_timeout)
            ok = rc == 0
            res["steps"].append({"barrier": name, "rc": rc, "ok": ok, "secs": secs, "errors": [] if ok else error_lines(out), "output": out})
            res["ok"] &= ok
            # la barrera t563u resume cada test fallido en una línea recortada: se vuelve a correr ese test para dar todas sus líneas
            for m in failed_gate_tests(out) if name.startswith("t563u") else []:
                rc2, out2, secs2 = _run([sys.executable, "-m", "ingest.%s" % m], work, barrier_timeout)
                res["steps"].append({"barrier": "%s › %s" % (name, m), "rc": rc2, "ok": rc2 == 0, "secs": secs2,
                                     "errors": [] if rc2 == 0 else error_lines(out2), "output": out2, "detail": True})
        return res
    finally:
        if not keep:
            shutil.rmtree(tmp, ignore_errors=True)


def git_status() -> str:
    try:
        return subprocess.run(["git", "status", "--porcelain", "--untracked-files=no"], cwd=ROOT, capture_output=True, text=True, timeout=120).stdout
    except Exception:
        return ""


def _annot(s: str) -> str:
    return s.replace("%", "%25").replace("\r", "").replace("\n", "%0A")


def report(results: list, gh: bool) -> list:
    """Imprime el resultado; devuelve las líneas markdown del resumen."""
    md = ["## t614u · prueba en seco del refresco (sin red, sin publicar)", "", "| Moneda | Barrera | rc | s | Resultado |", "|---|---|---|---|---|"]
    for r in results:
        C = r["ccy"].upper()
        for s in r["steps"]:
            print("DRYRUN %s %s rc=%s %s (%.1fs)" % (C, s["barrier"], s["rc"], "PASS" if s["ok"] else "FAIL", s["secs"]))
            md.append("| %s | %s | %s | %s | %s |" % (C, s["barrier"], s["rc"], s["secs"], "✅" if s["ok"] else "❌"))
            if not s["ok"]:
                print("---- %s · %s · todas las líneas de error (%d) ----" % (C, s["barrier"], len(s["errors"])))
                for x in s["errors"]:
                    print("  " + x)
                print("---- %s · %s · salida completa ----" % (C, s["barrier"]))
                print(s["output"].rstrip())
                print("---- fin ----")
                if gh:
                    print("::error title=Refresco en seco %s roto · %s::%s" % (C, s["barrier"], _annot("\n".join(s["errors"][:60]))))
        print("DRYRUN %s %s" % (C, "PASS" if r["ok"] else "FAIL"))
    bad = [r for r in results if not r["ok"]]
    if bad:
        md += ["", "### Bloqueos"]
        for r in bad:
            for s in r["steps"]:
                if not s["ok"]:
                    md += ["", "**%s · %s** (rc=%s)" % (r["ccy"].upper(), s["barrier"], s["rc"]), "", "```"] + s["errors"][:200] + ["```"]
    return md


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ccy", action="append", required=True, help="usd|eur|gbp|jpy|aud|nzd|cad|chf|all (repetible)")
    ap.add_argument("--no-browser", action="store_true", help="solo local: sin los tests de panel con navegador del t563u (--run-tests)")
    ap.add_argument("--report", help="escribe el resultado en JSON")
    ap.add_argument("--keep", action="store_true", help="no borra la copia temporal (diagnóstico)")
    a = ap.parse_args(argv)
    ccys = []
    for c in a.ccy:
        for x in (CCYS if c.lower() == "all" else [c.lower()]):
            if x not in CCYS:
                ap.error("moneda desconocida: %s" % x)
            if x not in ccys:
                ccys.append(x)
    before = git_status()
    results = [dry_run(c, browser=not a.no_browser, keep=a.keep) for c in ccys]
    after = git_status()
    if before != after:
        results.append({"ccy": "checkout", "ok": False, "steps": [{"barrier": "nada publicado", "rc": 1, "ok": False, "secs": 0,
                        "errors": ["el checkout cambió durante la prueba en seco:"] + after.splitlines(), "output": after}]})
    gh = os.environ.get("GITHUB_ACTIONS") == "true"
    md = report(results, gh)
    if gh and os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write("\n".join(md) + "\n")
    if a.report:
        with open(a.report, "w", encoding="utf-8") as f:
            json.dump([{k: v for k, v in r.items()} for r in results], f, indent=1, ensure_ascii=False)
    bad = [r["ccy"].upper() for r in results if not r["ok"]]
    print("t614u refresco en seco: %s" % ("PASS (%s)" % " ".join(c.upper() for c in ccys) if not bad else "FAIL en %s" % " ".join(bad)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
