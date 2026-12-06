"""t563u (orden de Sander, 6-dic-2026) · prueba ESTÁTICA de etiquetas inglesas, independiente de los datos.
Las pruebas de panel solo miran los JSON que existen en ese momento: una serie nueva sin datos todavía no se comprueba y entra sin
inglés con el siguiente refresco (fallo de /nzd/ COMMAND tras b55a48d: 3 tarjetas «[LABEL_EN MISSING]»). Esta prueba lee la FUENTE:
1) config/<ccy>.json de las 8 monedas: todo objeto con «label» lleva «label_en» al lado o una traducción en ingest/texts_en.py
   (o un par X / X_en del propio config);
2) el código que emite series (ingest/*.py salvo tests): cada llamada a entry / _mk / _curve / _amt / _pct / _variant con la etiqueta
   literal (o resuelta desde el diccionario o la lista literal que recorre el bucle, como extra_ids), cada dict literal con «label» y cada
   asignación X["label"] = "…" debe traer label_en o tener traducción. Si la serie pasa por _approx (NZD), se mira la etiqueta con
   « · aproximación». Las etiquetas construidas en tiempo de ejecución (f-strings, %) no se pueden leer estáticamente y se cuentan aparte.
Falla si falta alguna. Archivo nuevo: no modifica ningún test existente."""
from __future__ import annotations

import ast
import glob
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from ingest import narrative as N  # noqa: E402

CCYS = ["usd", "eur", "jpy", "gbp", "cad", "aud", "nzd", "chf"]
LABEL_FUNCS = {"entry", "_mk", "_curve", "_amt", "_pct", "_variant"}
# narrativa española del daily_log (no son series del panel): SPEC de narrative.py y el informe de liquidez
SKIP_DICT_LABELS = {"narrative.py", "liquidity_reporter.py"}
APROX_SUFFIX = " · aproximación"


def _cfgs():
    return {c: json.load(open(os.path.join(ROOT, "config", "%s.json" % c), encoding="utf-8")) for c in CCYS}


def _ok(v, texts):
    return N.free_text_en(v, texts)[1]


def config_missing(cfgs, texts_by):
    out = []
    for c, cfg in cfgs.items():
        def walk(o, p):
            if isinstance(o, dict):
                lab = o.get("label")
                if isinstance(lab, str) and lab and not isinstance(o.get("label_en"), str) and not _ok(lab, texts_by[c]):
                    out.append("config/%s.json %s: «%s» sin label_en" % (c, p, lab))
                for k, v in o.items():
                    walk(v, "%s.%s" % (p, k) if p else k)
            elif isinstance(o, list):
                for i, v in enumerate(o):
                    walk(v, "%s[%d]" % (p, i))
        walk(cfg, "")
    return out


def _s(n):
    return n.value if isinstance(n, ast.Constant) and isinstance(n.value, str) else None


def code_missing(texts):
    files = [f for f in sorted(glob.glob(os.path.join(ROOT, "ingest", "*.py"))) if not os.path.basename(f).startswith("tests")]
    trees = {f: ast.parse(open(f, encoding="utf-8").read()) for f in files}
    sig = {}
    for t in trees.values():
        for n in ast.walk(t):
            if isinstance(n, ast.FunctionDef):
                a = [x.arg for x in n.args.args]
                if "label" in a and n.name in LABEL_FUNCS:
                    sig.setdefault(n.name, a.index("label"))
    out, checked, dynamic = [], 0, 0
    for f, t in trees.items():
        base = os.path.basename(f)
        par = {}
        for p in ast.walk(t):
            for ch in ast.iter_child_nodes(p):
                par[ch] = p

        def func_of(n):
            while n in par and not isinstance(n, ast.FunctionDef):
                n = par[n]
            return n

        def approx_targets(fn):
            s = set()
            for a in ast.walk(fn):
                if isinstance(a, ast.Call) and isinstance(a.func, ast.Name) and a.func.id == "_approx" and a.args:
                    s.add(ast.unparse(a.args[0]))
            return s

        def wrapped_approx(call):
            p = par.get(call)
            if isinstance(p, ast.Call) and isinstance(p.func, ast.Name) and p.func.id == "_approx":
                return True
            if isinstance(p, ast.Assign) and len(p.targets) == 1:
                return ast.unparse(p.targets[0]) in approx_targets(func_of(call))
            return False

        def loop_values(name):
            n, nm = name, name.id
            while n in par:
                n = par[n]
                if not isinstance(n, ast.For):
                    continue

                def path(tg, pre=()):
                    if isinstance(tg, ast.Name):
                        return pre if tg.id == nm else None
                    if isinstance(tg, (ast.Tuple, ast.List)):
                        for i, e in enumerate(tg.elts):
                            r = path(e, pre + (i,))
                            if r is not None:
                                return r
                    return None
                pth = path(n.target)
                if pth is None:
                    continue
                src, mode = n.iter, "iter"
                if isinstance(src, ast.Call) and isinstance(src.func, ast.Attribute) and src.func.attr == "items":
                    src, mode = src.func.value, "items"
                if isinstance(src, ast.Name):
                    lit = None
                    for a in ast.walk(func_of(n)):
                        if isinstance(a, ast.Assign) and any(isinstance(x, ast.Name) and x.id == src.id for x in a.targets):
                            lit = a.value
                    src = lit
                if mode == "items" and isinstance(src, ast.Dict):
                    elems = [ast.Tuple(elts=[k, v]) for k, v in zip(src.keys, src.values)]
                elif isinstance(src, (ast.List, ast.Tuple)):
                    elems = list(src.elts)
                else:
                    return None
                vals = []
                for e in elems:
                    x = e
                    for i in pth:
                        x = x.elts[i] if isinstance(x, (ast.Tuple, ast.List)) and i < len(x.elts) else None
                        if x is None:
                            break
                    vals.append(x)
                return vals
            return None

        for n in ast.walk(t):
            if isinstance(n, ast.Call):
                fname = n.func.id if isinstance(n.func, ast.Name) else (n.func.attr if isinstance(n.func, ast.Attribute) else None)
                if fname not in sig:
                    continue
                kw = {k.arg: k.value for k in n.keywords if k.arg}
                a = kw.get("label", n.args[sig[fname]] if len(n.args) > sig[fname] else None)
                if a is None or "label_en" in kw:
                    continue
                labs = None
                if _s(a) is not None:
                    labs = [_s(a)]
                elif isinstance(a, ast.Name):
                    v = loop_values(a)
                    labs = None if v is None else [_s(x) for x in v if _s(x) is not None]
                if labs is None:
                    dynamic += 1
                    continue
                ap = wrapped_approx(n)
                for s in labs:
                    checked += 1
                    if not (_ok(s, texts) or (ap and _ok(s + APROX_SUFFIX, texts))):
                        out.append("%s:%d %s(): «%s» sin label_en ni traducción" % (base, n.lineno, fname, s))
            elif isinstance(n, ast.Dict) and base not in SKIP_DICT_LABELS:
                ks = [_s(k) if k is not None else None for k in n.keys]
                if "label" in ks and "label_en" not in ks:
                    s = _s(n.values[ks.index("label")])
                    if s:
                        checked += 1
                        if not _ok(s, texts):
                            out.append("%s:%d dict: «%s» sin label_en ni traducción" % (base, n.lineno, s))
            elif isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Subscript) and _s(n.targets[0].slice) == "label":
                s = _s(n.value)
                if s:
                    checked += 1
                    if not _ok(s, texts):
                        out.append("%s:%d [\"label\"] = «%s» sin traducción" % (base, n.lineno, s))
    return out, checked, dynamic


def main() -> int:
    cfgs = _cfgs()
    texts_by = {c: N.config_texts_en(cfgs[c]) for c in CCYS}
    allt = {}
    for t in texts_by.values():
        allt.update(t)
    fails = config_missing(cfgs, texts_by)
    cm, checked, dyn = code_missing(allt)
    fails += cm
    # el caso que llegó a producción (t563u): las 3 series B de banca NZD deben llevar su inglés en la fuente
    src = open(os.path.join(ROOT, "ingest", "blocks_nzd_t557u.py"), encoding="utf-8").read()
    for en in ("1-week mismatch ratio (%) · L1", "Total bank deposits (gross) · S40", "New 2-year special mortgage rate (month-end average) · B21"):
        if en not in src:
            fails.append("blocks_nzd_t557u.py: falta la etiqueta inglesa «%s» (t563u)" % en)
    for x in fails:
        print("FAIL", x)
    print("tests_t563u_labels_en_static: %d fallos (config de %d monedas; %d etiquetas literales del código comprobadas; %d dinámicas no legibles)" % (
        len(fails), len(CCYS), checked, dyn))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
