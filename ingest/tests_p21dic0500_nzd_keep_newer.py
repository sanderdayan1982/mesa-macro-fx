"""p21dic0500 · refresh-nzd nunca publica fuentes NZD más antiguas que las de main.

Reproduce el incidente del 21-dic-2026 con los libros reales: 1686090 (daily, B2 oficial hasta el 18-dic) y df5edc0
(weekly_mon, que copió encima el árbol viejo e18b46e con B2 hasta el 17-dic y quitó las filas del 18-dic).
  1. guardia tools/nzd_keep_newer_sources.py: sobre df5edc0 contra 1686090 restaura los libros y reañade las filas del 18-dic;
     nunca retrocede un libro más nuevo, no recrea un CSV borrado y no toca revisiones de fechas ya presentes.
  2. workflow: refresh-nzd.yml saca ref: main y ejecuta la guardia dentro del bucle de publicación, antes de cada git push.
  3. integración git: se reproduce la ruta de recuperación del workflow (reset a origin/main + checkout del árbol viejo) y la
     guardia antes del push devuelve el libro y las filas del 18-dic.
"""
import io
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOL = os.path.join(ROOT, "tools", "nzd_keep_newer_sources.py")
WF = os.path.join(ROOT, ".github", "workflows", "refresh-nzd.yml")
NEW, OLD = "1686090", "df5edc0"
BOOKS = ["logs/nzd/raw/B2.xlsx", "logs/nzd/raw/D12.xlsx", "logs/nzd/raw/D3.xlsx"]
ROWS = ["history/nzd/D12:fx_swaps.csv", "history/nzd/D12:overnight_reverse_repo.csv", "history/nzd/D12:settlement_cash.csv",
        "history/nzd/D3:bmls_nzgb.csv", "history/nzd/D3:rr_omo_outstanding.csv", "history/nzd/residual_flow_daily.csv",
        "history/nzd/t557u_bonds_issued_weekly.csv", "history/nzd/t557u_govt_cash_influence_residual_weekly.csv",
        "history/nzd/t557u_monetary_base_approx_daily.csv", "history/nzd/t557u_mortgage_2y_approx_daily.csv",
        "history/nzd/t557u_nzgb_outstanding_weekly.csv", "history/nzd/t557u_omo_book_outstanding.csv"]


def git(cwd, *args, check=True):
    p = subprocess.run(["git", "-C", cwd, *args], capture_output=True)
    if check and p.returncode:
        raise AssertionError("git %s: %s" % (" ".join(args), p.stderr.decode()))
    return p.stdout


def have(rev):
    return subprocess.run(["git", "-C", ROOT, "cat-file", "-e", rev + "^{commit}"], capture_output=True).returncode == 0


def export(rev, dst):
    os.makedirs(dst, exist_ok=True)
    tar = git(ROOT, "archive", rev, "logs/nzd/raw", "history/nzd")
    subprocess.run(["tar", "-x", "-C", dst], input=tar, check=True)


def blob(rev, path):
    return git(ROOT, "show", "%s:%s" % (rev, path))


def run_tool(work, ref, lst=None):
    cmd = [sys.executable, TOOL, "--root", work, "--ref", ref]
    if lst:
        cmd += ["--changed-list", lst]
    p = subprocess.run(cmd, capture_output=True, text=True)
    assert p.returncode == 0, p.stdout + p.stderr
    return p.stdout


def maxd(b):
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import nzd_keep_newer_sources as K
    return K.xlsx_max_date(b)


def init_repo(work):
    git(work, "init", "-q")
    git(work, "config", "user.name", "t")
    git(work, "config", "user.email", "t@t")


def test_incident_real_books():
    if not (have(NEW) and have(OLD)):
        # clon superficial sin esos commits: se traen (solo lectura)
        subprocess.run(["git", "-C", ROOT, "fetch", "-q", "--depth=50", "origin", "main"], capture_output=True)
    assert have(NEW) and have(OLD), "faltan los commits 1686090/df5edc0 para reproducir el incidente"
    tmp = tempfile.mkdtemp()
    try:
        work = os.path.join(tmp, "w")
        export(NEW, work)
        init_repo(work)
        git(work, "add", "-A")
        git(work, "commit", "-qm", "ref = 1686090")
        ref = git(work, "rev-parse", "HEAD").decode().strip()
        # árbol a publicar = df5edc0 (viejo)
        for sub in ("logs/nzd/raw", "history/nzd"):
            shutil.rmtree(os.path.join(work, sub))
        export(OLD, work)
        for b in BOOKS:
            assert open(os.path.join(work, b), "rb").read() == blob(OLD, b)
        lst = os.path.join(tmp, "changed.txt")
        out = run_tool(work, ref, lst)
        for b in BOOKS:
            assert open(os.path.join(work, b), "rb").read() == blob(NEW, b), b + " no restaurado"
        for f in ROWS:
            assert open(os.path.join(work, f), "rb").read() == blob(NEW, f), f + " no recuperó la fila del 18-dic"
            assert b"2026-12-18," in open(os.path.join(work, f), "rb").read()
        changed = set(open(lst).read().split())
        assert set(BOOKS) <= changed and set(ROWS) <= changed, changed
        # idempotente
        run_tool(work, ref, lst)
        assert open(lst).read().strip() == "", "segunda pasada no debe cambiar nada"
        print("ok incidente real: 3 libros y 12 history/nzd vuelven a 1686090")
    finally:
        shutil.rmtree(tmp)


def _book(path_date_rows):
    from openpyxl import Workbook
    import datetime as dt
    wb = Workbook()
    ws = wb.active
    ws.append([None, "x"])
    for d in path_date_rows:
        ws.append([dt.datetime.fromisoformat(d), 1.0])
    bio = io.BytesIO()
    wb.save(bio)
    return bio.getvalue()


def test_rules_synthetic():
    tmp = tempfile.mkdtemp()
    try:
        work = os.path.join(tmp, "w")
        os.makedirs(os.path.join(work, "logs/nzd/raw"))
        os.makedirs(os.path.join(work, "history/nzd"))
        init_repo(work)
        bk = os.path.join(work, "logs/nzd/raw/B2.xlsx")
        cs = os.path.join(work, "history/nzd/a.csv")
        gone = os.path.join(work, "history/nzd/gone.csv")
        open(bk, "wb").write(_book(["2026-12-17", "2026-12-18"]))
        open(cs, "wb").write(b"fecha,valor\n2026-12-17,1\n2026-12-18,2\n")
        open(gone, "wb").write(b"fecha,valor\n2026-12-18,2\n")
        git(work, "add", "-A")
        git(work, "commit", "-qm", "ref")
        # local más nuevo: no retrocede; revisión local de fecha existente intacta; CSV borrado no se recrea
        newer = _book(["2026-12-17", "2026-12-18", "2026-12-21"])
        open(bk, "wb").write(newer)
        open(cs, "wb").write(b"fecha,valor\n2026-12-17,1.5\n2026-12-18,2.5\n2026-12-21,3\n")
        os.remove(gone)
        run_tool(work, "HEAD")
        assert open(bk, "rb").read() == newer and str(maxd(newer)) == "2026-12-21"
        assert open(cs, "rb").read() == b"fecha,valor\n2026-12-17,1.5\n2026-12-18,2.5\n2026-12-21,3\n"
        assert not os.path.exists(gone)
        # local más viejo y libro ilegible: se conserva el de la referencia
        open(bk, "wb").write(_book(["2026-12-17"]))
        open(cs, "wb").write(b"fecha,valor\n2026-12-17,1.5\n")
        run_tool(work, "HEAD")
        assert str(maxd(open(bk, "rb").read())) == "2026-12-18"
        assert open(cs, "rb").read() == b"fecha,valor\n2026-12-17,1.5\n2026-12-18,2\n", open(cs, "rb").read()
        open(bk, "wb").write(b"<html>403</html>")
        run_tool(work, "HEAD")
        assert str(maxd(open(bk, "rb").read())) == "2026-12-18"
        # referencia inexistente: no bloquea
        run_tool(work, "no-such-ref")
        print("ok reglas: solo hacia delante, sin recrear borrados, sin tocar revisiones")
    finally:
        shutil.rmtree(tmp)


def test_workflow():
    import yaml
    wf = yaml.safe_load(open(WF, encoding="utf-8"))
    steps = wf["jobs"]["refresh"]["steps"]
    co = [s for s in steps if str(s.get("uses", "")).startswith("actions/checkout")][0]
    assert (co.get("with") or {}).get("ref") == "main", "checkout de refresh-nzd debe sacar ref: main"
    commit = [s for s in steps if s.get("name") == "Commit data"][0]["run"]
    lines = commit.splitlines()
    pushes = [i for i, l in enumerate(lines) if l.strip() == "if git push; then exit 0; fi"]
    assert len(pushes) == 1
    guards = [i for i, l in enumerate(lines) if "tools/nzd_keep_newer_sources.py" in l]
    assert len(guards) == 1 and guards[0] < pushes[0], "la guardia debe ir antes del push"
    recover = [i for i, l in enumerate(lines) if 'git checkout "$OURS"' in l]
    assert recover and recover[0] < guards[0], "la guardia debe ir después de la recuperación del rebase"
    fetches = [i for i, l in enumerate(lines) if l.strip().startswith("git fetch origin") and i < guards[0] and i > recover[0]]
    assert fetches, "hay que traer origin/main justo antes de la guardia"
    assert "--changed-list" in lines[guards[0]]
    print("ok workflow: ref main + guardia tras la recuperación y antes del push")


def test_recovery_path_integration():
    if not (have(NEW) and have(OLD)):
        return
    tmp = tempfile.mkdtemp()
    try:
        remote = os.path.join(tmp, "remote.git")
        subprocess.run(["git", "init", "-q", "--bare", "-b", "main", remote], check=True)
        src = os.path.join(tmp, "src")
        export(OLD, src)  # base vieja e18b46e ~ df5edc0 en estas rutas
        init_repo(src)
        git(src, "checkout", "-q", "-b", "main")
        git(src, "add", "-A")
        git(src, "commit", "-qm", "viejo")
        git(src, "remote", "add", "origin", remote)
        git(src, "push", "-q", "origin", "main")
        # weekly_mon: checkout del SHA viejo
        wk = os.path.join(tmp, "wk")
        subprocess.run(["git", "clone", "-q", remote, wk], check=True)
        git(wk, "config", "user.name", "t")
        git(wk, "config", "user.email", "t@t")
        # daily publica 1686090 mientras tanto
        dl = os.path.join(tmp, "dl")
        subprocess.run(["git", "clone", "-q", remote, dl], check=True)
        git(dl, "config", "user.name", "t")
        git(dl, "config", "user.email", "t@t")
        for sub in ("logs/nzd/raw", "history/nzd"):
            shutil.rmtree(os.path.join(dl, sub))
        export(NEW, dl)
        git(dl, "add", "-A")
        git(dl, "commit", "-qm", "daily 1686090")
        git(dl, "push", "-q", "origin", "main")
        # weekly_mon trabaja sobre su árbol viejo y publica algo propio
        open(os.path.join(wk, "history/nzd/_wk_marker.txt"), "w").write("weekly\n")
        paths = ["logs/nzd/raw", "history/nzd"]
        git(wk, "add", "--", *paths)
        git(wk, "commit", "-qm", "weekly_mon")
        ours = git(wk, "rev-parse", "HEAD").decode().strip()
        # pull --rebase falla (unstaged) → recuperación del workflow
        git(wk, "fetch", "-q", "origin", "main")
        git(wk, "reset", "-q", "--hard", "origin/main")
        git(wk, "checkout", ours, "--", *paths)
        git(wk, "commit", "-qm", "weekly_mon recuperado")
        assert open(os.path.join(wk, "logs/nzd/raw/B2.xlsx"), "rb").read() == blob(OLD, "logs/nzd/raw/B2.xlsx"), "la recuperación reproduce el incidente"
        # guardia antes del push
        git(wk, "fetch", "-q", "origin", "main")
        lst = os.path.join(tmp, "l.txt")
        run_tool(wk, "origin/main", lst)
        for f in open(lst).read().split():
            git(wk, "add", "--", f)
        if git(wk, "diff", "--cached", "--name-only").strip():
            git(wk, "commit", "-qm", "weekly_mon [nzd-keep-newer]")
        git(wk, "push", "-q", "origin", "main")
        chk = os.path.join(tmp, "chk")
        subprocess.run(["git", "clone", "-q", remote, chk], check=True)
        for b in BOOKS:
            assert open(os.path.join(chk, b), "rb").read() == blob(NEW, b), b
        for f in ROWS:
            assert open(os.path.join(chk, f), "rb").read() == blob(NEW, f), f
        assert os.path.exists(os.path.join(chk, "history/nzd/_wk_marker.txt")), "lo propio de weekly_mon se publica igual"
        print("ok integración: la recuperación ya no pisa el 18-dic")
    finally:
        shutil.rmtree(tmp)


def main():
    test_incident_real_books()
    test_rules_synthetic()
    test_workflow()
    test_recovery_path_integration()
    print("tests_p21dic0500_nzd_keep_newer OK")


if __name__ == "__main__":
    main()
