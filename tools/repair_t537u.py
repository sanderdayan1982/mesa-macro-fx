"""t537u · orden expresa de Sander 6-dic-2026: repara «saldos saldos saldos ES …» en note y detail_es del Signal log del AUD
(data/aud/central_bank.json, history.signal_log). Regla: ingest.narrative.repair_repeats. Escribe una línea por fecha reparada."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from ingest.narrative import repair_repeats  # noqa: E402

P = os.path.join("data", "aud", "central_bank.json")
o = json.load(open(P, encoding="utf-8"))
fixed = []
for en in (o.get("history") or {}).get("signal_log") or []:
    ch = False
    for k in ("note", "detail_es"):
        if isinstance(en.get(k), str):
            n = repair_repeats(en[k])
            if n != en[k]:
                if not fixed or fixed[-1][0] != en.get("date") or True:
                    fixed.append((en.get("date"), k, en[k][:40], n[:40]))
                en[k] = n
                ch = True
with open(P, "w", encoding="utf-8") as f:
    json.dump(o, f, indent=1, ensure_ascii=False)
    f.write("\n")
for d, k, a, b in fixed:
    print(d, k, "«%s…» → «%s…»" % (a, b))
print("campos reparados:", len(fixed), "· fechas:", len({d for d, *_ in fixed}))
