"""t554u (orden expresa de Sander): regenera ingest/fixtures/t548u_identity/es_fields_main.json.gz desde los *_es de main.
Uso: python tools/t554u_es_fixture.py --data-root <worktree de main f7a5334b> --out <ruta .json.gz> [--keep-metrics]
Recorre data/aud y data/cad; guarda cada clave que termina en «_es» con su valor. Sin --keep-metrics se salta las
entradas de métrica (un dict con «value»: p. ej. omo_share_of_es = proporción de los saldos ES, no una etiqueta)."""
import argparse, gzip, json, os


def walk(o, path, out, keep):
    if isinstance(o, dict):
        for k, v in o.items():
            p = path + "/" + k
            metric = isinstance(v, dict) and "value" in v
            if k.endswith("_es") and (keep or not metric):
                out[p] = v
            if not k.endswith("_es") or metric:
                walk(v, p, out, keep)  # una entrada de métrica cuya clave acaba en _es: se recorren sus *_es de dentro
    elif isinstance(o, list):
        for i, v in enumerate(o):
            walk(v, path + "[%d]" % i, out, keep)


def build(root, keep=False):
    out = {}
    for ccy in ("aud", "cad"):
        d = os.path.join(root, "data", ccy)
        for fn in sorted(os.listdir(d)):
            if fn.endswith(".json"):
                try:
                    j = json.load(open(os.path.join(d, fn), encoding="utf-8"))
                except Exception:
                    continue
                walk(j, "data/%s/%s" % (ccy, fn), out, keep)
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-root", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--keep-metrics", action="store_true")
    a = ap.parse_args()
    o = build(a.data_root, a.keep_metrics)
    with gzip.open(a.out, "wt", encoding="utf-8") as f:
        json.dump(o, f, ensure_ascii=False, sort_keys=True)
    print(len(o))
