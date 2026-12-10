"""t608u (orden de Sander, 8-dic-2026) · barrera previa de un refresco con incidencia visible en /mesa/ (ESTADO).

Antes: si `ingest.validate` (las 8 monedas) o `ingest.tests_v04 --ccy activation` (refresh-usd) fallaban, el run quedaba en rojo y no se publicaba
nada, pero en /mesa/ solo se veía la moneda como «último refresco hace > 30 h» (STALE): la USD estuvo parada del 5-dic al 8-dic sin que se supiera
por qué. Ahora el workflow llama a este wrapper en lugar del comando:

    python tools/t608u_prebarrier.py --ccy usd --barrier "tests_v04 --ccy activation" -- python -m ingest.tests_v04 --ccy activation

- Ejecuta el comando, deja su salida en el log del run y sale con su mismo código.
- Si falla, escribe logs/<ccy>/prebarrier_incident.json con la barrera, el run (id y URL) y la línea del error. En GitHub Actions, además,
  restaura el checkout al último estado publicado (el refresco NO se publica: se queda el último dato bueno), guarda SOLO ese fichero en main
  (fetch + reset al remoto + commit + push, hasta 4 intentos, sin rebase ni force-push) y sale en rojo.
- /mesa/index.html lee ese fichero y pinta la incidencia (rojo) mientras no haya un refresco posterior correcto de la moneda.
Sin secretos: la línea del error se limpia de IP, URL con claves y tokens antes de guardarse."""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KEEP = 20
EXC_RX = re.compile(r"^[\w.]*(Error|Exception|SystemExit)\b")
SECRET_RX = [(re.compile(r"\b\d{1,3}(?:\.\d{1,3}){3}\b"), "[ip]"),
             (re.compile(r"(?i)\b(api[_-]?key|token|secret|password)=\S+"), r"\1=[oculto]"),
             (re.compile(r"\b(?:ghp|github_pat|gho|ghs)_[A-Za-z0-9_]{10,}"), "[oculto]")]


def scrub(text: str) -> str:
    for rx, rep in SECRET_RX:
        text = rx.sub(rep, text)
    return text


ERR_START = ("FAIL", "GATE FAIL", "SCHEMA", "MISSING", "HEARTBEAT", "ERROR")
ERR_RX = re.compile(r"\s(ERR|FAIL)\b")
MAX_LINES = 40


def error_lines(output: str) -> list:
    """t613u/t614u: TODAS las líneas de error de la barrera, en el orden de la salida (antes solo 3 «FAIL» y la última excepción, y el
    validador, que imprime «SCHEMA …» y luego «<capa> ERR …», dejaba solo la última línea: el 9-dic no se veía la causa del NZD).
    Cuenta como error: «FAIL…», «GATE FAIL…», «SCHEMA…», «MISSING…», «HEARTBEAT…», «ERROR…», las líneas de estado « ERR » del validador y
    la excepción final. Si no hay ninguna, la última línea."""
    lines = [x.rstrip() for x in output.splitlines() if x.strip()]
    # orden: primero las «FAIL …» (la causa, como antes), luego el resto de marcadores en el orden de la salida, al final la excepción
    first = [x for x in lines if x.startswith(("FAIL", "GATE FAIL"))]
    marks = [x for x in lines if x not in first and (x.strip().startswith(ERR_START) or ERR_RX.search(x))]
    exc = [x for x in lines if x not in first and x not in marks and EXC_RX.match(x.strip())]
    picked = first + marks + exc
    if not picked:
        picked = lines[-1:]
    return [scrub(x)[:300] for x in picked[:MAX_LINES]]


def incident(ccy: str, barrier: str, rc: int, output: str, env=None) -> dict:
    env = os.environ if env is None else env
    run = env.get("GITHUB_RUN_ID")
    repo, server = env.get("GITHUB_REPOSITORY"), env.get("GITHUB_SERVER_URL", "https://github.com")
    lines = error_lines(output)
    return {"at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "ccy": ccy, "barrier": barrier, "rc": rc,
            "run": run, "run_url": "%s/%s/actions/runs/%s" % (server, repo, run) if run and repo else None,
            "line": (lines[0] if len(lines) == 1 else " | ".join(lines)[:600]) if lines else "", "lines": lines, "published": False, "kept": "last good data/%s" % ccy}


def append_incident(root: str, ccy: str, inc: dict) -> str:
    d = os.path.join(root, "logs", ccy)
    os.makedirs(d, exist_ok=True)
    p = os.path.join(d, "prebarrier_incident.json")
    try:
        cur = json.load(open(p, encoding="utf-8"))
        if not isinstance(cur.get("incidents"), list):
            raise ValueError
    except Exception:
        cur = {"order": "t608u", "incidents": []}
    cur["incidents"] = (cur["incidents"] + [inc])[-KEEP:]
    with open(p, "w", encoding="utf-8") as f:
        json.dump(cur, f, indent=1, ensure_ascii=False)
        f.write("\n")
    return p


def _git(*args, check=True):
    return subprocess.run(["git", *args], cwd=ROOT, check=check, capture_output=True, text=True)


def publish(ccy: str, inc: dict) -> bool:
    """solo en GitHub Actions: deja el checkout igual que main y sube únicamente logs/<ccy>/prebarrier_incident.json"""
    branch = os.environ.get("GITHUB_REF_NAME") or "main"
    _git("config", "user.name", "mesa-macro-bot")
    _git("config", "user.email", "bot@users.noreply.github.com")
    rel = "logs/%s/prebarrier_incident.json" % ccy
    for i in range(1, 5):
        try:
            _git("fetch", "origin", branch)
            _git("reset", "--hard", "origin/" + branch)   # runner desechable: descarta el refresco a medias (datos, historial, logs/raw)
            append_incident(ROOT, ccy, inc)
            _git("add", "--", rel)
            _git("commit", "-m", "incident(%s): barrera previa «%s» falló, refresco no publicado (run %s)" % (ccy, inc["barrier"], inc["run"]))
            _git("push", "origin", "HEAD:" + branch)
            print("t608u: incidencia publicada en %s (intento %d)" % (rel, i))
            return True
        except subprocess.CalledProcessError as e:
            print("t608u: intento %d falló: %s" % (i, (e.stderr or "").strip()[:200]))
            time.sleep(10 * i)
    print("::error::t608u: no se pudo publicar la incidencia tras 4 intentos")
    return False


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ccy", required=True)
    ap.add_argument("--barrier", required=True)
    ap.add_argument("--root", default=ROOT, help="solo para tests")
    ap.add_argument("--no-publish", action="store_true")
    ap.add_argument("cmd", nargs=argparse.REMAINDER)
    a = ap.parse_args(argv)
    cmd = a.cmd[1:] if a.cmd and a.cmd[0] == "--" else a.cmd
    if not cmd:
        ap.error("falta el comando tras --")
    ccy = a.ccy.lower()
    proc = subprocess.Popen(cmd, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace")
    buf = []
    for line in proc.stdout:
        sys.stdout.write(line)
        sys.stdout.flush()
        buf.append(line)
    proc.stdout.close()
    rc = proc.wait()
    if rc == 0:
        return 0
    inc = incident(ccy, a.barrier, rc, "".join(buf))
    print("::error::barrera previa «%s» de %s falló (rc=%d): %s" % (a.barrier, ccy, rc, inc["line"]))
    if a.no_publish or os.environ.get("GITHUB_ACTIONS") != "true":
        append_incident(a.root, ccy, inc)
    else:
        publish(ccy, inc)
    return rc


if __name__ == "__main__":
    sys.exit(main())
