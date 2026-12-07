"""t590u · orden de Sander 7-dic-2026: el CAD de las 21:30Z dejó equivalence_note_en vacío y textos sin traducir y la barrera de
publicación (t563u) lo dejó pasar. Este test comprueba:
1 · un JSON del CAD con equivalence_note_en vacío (o ausente) NO pasa la barrera, y el refresco se revierte: data/cad e history/cad
    vuelven al último bueno y solo se publica logs/cad/refresh_gate.json (t564u);
2 · lo mismo en las 8 monedas: un gemelo *_en vacío no pasa; los datos publicados actuales sí pasan;
3 · quality.labels_en_missing no vacío no pasa;
4 · la barrera ejecuta antes de publicar los mismos tests que fallaron en main (panel con navegador, t537u, t548u) y los 8 refrescos la llaman con --run-tests;
5 · los dos textos del 7-dic tienen inglés (fuente, no el JSON)."""
from __future__ import annotations

import importlib.util
import json
import os
import shutil
import subprocess
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CCYS = ("usd", "eur", "jpy", "gbp", "cad", "aud", "nzd", "chf")
NOTE = "PRELIMINAR (se sustituye por el definitivo la mañana hábil siguiente)"


def _gate():
    spec = importlib.util.spec_from_file_location("t563u_gate_t590u", os.path.join(ROOT, "tools", "t563u_refresh_gate.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _run(args, cwd):
    return subprocess.check_output(args, cwd=cwd, text=True)


def main() -> int:
    G = _gate()
    fails = []
    tmp = tempfile.mkdtemp(prefix="t590u_")
    try:
        # 1 · CAD con equivalence_note_en vacío / ausente
        d = os.path.join(tmp, "cad")
        shutil.copytree(os.path.join(ROOT, "data", "cad"), d)
        if G.check_dir(d, "cad") + G.annotation_pass(d, "cad"):
            fails.append("el data/cad publicado no pasa la barrera: %s" % (G.check_dir(d, "cad") + G.annotation_pass(d, "cad"))[:3])
        p = os.path.join(d, "central_bank.json")
        cb = json.load(open(p, encoding="utf-8"))
        st = cb["series_v04"]["settlement_total"]
        st["equivalence_note"], st["equivalence_note_en"] = NOTE, ""
        json.dump(cb, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        f1 = G.check_dir(d, "cad")
        if not any("settlement_total.equivalence_note_en" in x for x in f1):
            fails.append("CAD con equivalence_note_en vacío pasa la barrera: %s" % f1[:3])
        del st["equivalence_note_en"]
        json.dump(cb, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        f2 = G.check_dir(d, "cad")
        if not any("settlement_total.equivalence_note_en missing" in x for x in f2):
            fails.append("CAD sin equivalence_note_en pasa la barrera: %s" % f2[:3])
        # 1b · y se revierte: repo de prueba con el último refresco bueno, refresco bloqueado encima
        repo = os.path.join(tmp, "repo")
        paths = ("data/cad", "history/cad", "data/mesa", "history/mesa")
        os.makedirs(repo)
        _run(["git", "init", "-q"], repo)
        shutil.copytree(os.path.join(ROOT, "data", "cad"), os.path.join(repo, "data", "cad"))
        for x in paths[1:]:
            os.makedirs(os.path.join(repo, x))
            open(os.path.join(repo, x, "tracked.csv"), "w").write("good\n")
        _run(["git", "add", "--", *paths], repo)
        _run(["git", "-c", "user.name=T", "-c", "user.email=t@example.com", "commit", "-qm", "good"], repo)
        good = open(os.path.join(repo, "data", "cad", "central_bank.json"), encoding="utf-8").read()
        shutil.copy(p, os.path.join(repo, "data", "cad", "central_bank.json"))
        for x in paths[1:]:
            open(os.path.join(repo, x, "tracked.csv"), "w").write("blocked\n")
            open(os.path.join(repo, x, "new.csv"), "w").write("blocked\n")
        bad = G.check_dir(os.path.join(repo, "data", "cad"), "cad")
        if not bad:
            fails.append("la barrera no bloquea el refresco CAD con equivalence_note_en ausente")
        else:
            G.ROOT = repo  # la incidencia va al repo de prueba
            G.log_incident("cad", bad)
            _run(["bash", os.path.join(ROOT, "tools", "t564u_on_gate_fail.sh"), "cad"], repo)
            if open(os.path.join(repo, "data", "cad", "central_bank.json"), encoding="utf-8").read() != good:
                fails.append("data/cad/central_bank.json no vuelve al último bueno")
            for x in paths[1:]:
                if sorted(os.listdir(os.path.join(repo, x))) != ["tracked.csv"] or open(os.path.join(repo, x, "tracked.csv")).read() != "good\n":
                    fails.append("%s no vuelve al último bueno" % x)
            if _run(["git", "status", "--porcelain", "--", *paths], repo):
                fails.append("quedan cambios en data/history tras revertir")
            inc = json.load(open(os.path.join(repo, "logs", "cad", "refresh_gate.json"), encoding="utf-8"))
            if not inc["incidents"] or inc["incidents"][-1]["published"] is not False:
                fails.append("la incidencia no queda en logs/cad/refresh_gate.json")
            out = _run(["bash", os.path.join(ROOT, "tools", "t564u_commit_paths.sh"), "cad", "false"], repo).split()
            if out != ["logs/cad/refresh_gate.json"]:
                fails.append("con la barrera en rojo se publicaría %s" % out)
        G.ROOT = ROOT
        # 2 · 8 monedas: gemelo *_en vacío no pasa; los datos publicados sí pasan
        for c in CCYS:
            dc = os.path.join(tmp, "all", c)
            shutil.copytree(os.path.join(ROOT, "data", c), dc)
            now = G.check_dir(dc, c) + G.annotation_pass(dc, c)
            if now:
                fails.append("%s: los datos publicados no pasan la barrera: %s" % (c, now[:3]))
            fn = "central_bank.json" if os.path.exists(os.path.join(dc, "central_bank.json")) else "regime.json"
            o = json.load(open(os.path.join(dc, fn), encoding="utf-8"))
            o["t590u_probe"] = {"equivalence_note": NOTE, "equivalence_note_en": ""}
            json.dump(o, open(os.path.join(dc, fn), "w", encoding="utf-8"), ensure_ascii=False)
            if not any("t590u_probe.equivalence_note_en" in x for x in G.check_dir(dc, c)):
                fails.append("%s: un equivalence_note_en vacío pasa la barrera" % c)
        # 3 · labels_en_missing no vacío
        dq = os.path.join(tmp, "q")
        shutil.copytree(os.path.join(ROOT, "data", "cad"), dq)
        q = json.load(open(os.path.join(dq, "quality.json"), encoding="utf-8"))
        q["labels_en_missing"] = ["central_bank.json.series_v04.settlement_total.equivalence_note=" + NOTE]
        json.dump(q, open(os.path.join(dq, "quality.json"), "w", encoding="utf-8"), ensure_ascii=False)
        if not any("labels_en_missing" in x for x in G.check_dir(dq, "cad")):
            fails.append("quality.labels_en_missing no vacío pasa la barrera")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    # 4 · los tres tests que fallaron, en la barrera, y los 8 refrescos con --run-tests
    if G.tests_for("cad") != ["tests_cad_t531u_panel", "tests_t537u_idempotencia", "tests_t548u_en"]:
        fails.append("la barrera del CAD no ejecuta los tres tests: %s" % G.tests_for("cad"))
    for m in sum((G.tests_for(c) for c in CCYS), []):
        if not os.path.exists(os.path.join(ROOT, "ingest", m + ".py")):
            fails.append("la barrera llama a un test que no existe: %s" % m)
    wf = {"refresh.yml": "${{ matrix.ccy }}", **{"refresh-%s.yml" % c: c for c in ("aud", "chf", "eur", "gbp", "jpy", "nzd", "usd")}}
    for f, c in wf.items():
        t = open(os.path.join(ROOT, ".github", "workflows", f), encoding="utf-8").read()
        if "python tools/t563u_refresh_gate.py --ccy %s --run-tests; then" % c not in t:
            fails.append("%s no llama a la barrera con --run-tests" % f)
        needs_browser = c == "${{ matrix.ccy }}" or c in G.PANEL_TESTS
        if needs_browser and "python -m playwright install --with-deps chromium" not in t.split("id: pubgate")[0]:
            fails.append("%s no instala el navegador antes de la barrera" % f)
    # 5 · los dos textos del 7-dic tienen inglés en la fuente
    from ingest import texts_en as TE
    for s, want in ((NOTE, "PRELIMINARY (replaced by the final figure the next business morning)"),
                    ("V36628 semanal z -0.3 (ESTABLE, dato 2026-12-02) · RG mensual INYECTA · SIN CONTRADICCIÓN",
                     "V36628 weekly z -0.3 (STABLE, datum 2026-12-02) · RG monthly INJECTS · NO CONTRADICTION")):
        en, ok = TE.to_en(s)
        if not ok or en != want:
            fails.append("sin inglés en texts_en: «%s» → «%s»" % (s, en))
    for x in fails:
        print("FAIL", x)
    print("tests_t590u_gate_en_twin: %d fallos" % len(fails))
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
