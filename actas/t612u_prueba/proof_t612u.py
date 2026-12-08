"""t612u proof: votes/regimes/layers of the 8 currencies on the SAME inputs (data/ + history/ of main 7366e06a), code before vs after."""
import copy, json, os, shutil, sys, tempfile
repo, inputs, out, mode = sys.argv[1:5]
sys.path.insert(0, repo)
os.chdir(repo)
from ingest import engine as E, narrative as N
CCYS = ["usd", "eur", "jpy", "gbp", "cad", "aud", "nzd", "chf"]
res = {}
for c in CCYS:
    cfg = json.load(open(os.path.join(repo, "config", c + ".json")))
    blocks, regime, prev, cal, alerts = N.load(c, inputs)
    if mode == "after":
        sys.path.insert(0, "/workspace/t612u-vps"); import t612u_after
        blocks = t612u_after.apply(c, blocks, inputs)
    tmp = tempfile.mkdtemp()
    hd = os.path.join(tmp, c); shutil.copytree(os.path.join(inputs, "history", c), hd)
    try:
        from ingest.run import apply_engine_settings
        apply_engine_settings(cfg)
    except Exception as e:
        pass
    reg = E.classify_regime(cfg, copy.deepcopy(blocks), copy.deepcopy(regime), hist_dir=hd)
    reg.pop("generated_at", None)
    ag = N.build(c, blocks, regime, prev, None, cal, alerts)
    res[c] = {"classify": reg, "agent_regime": ag["regime"], "header": ag["header"],
              "F3": ag["daily_log"]["F3"], "streaks": ag["streaks"],
              "published_regime": {k: (regime.get("regimes", {}).get(k) or {}) for k in ("central_bank", "fiscal", "general")},
              "F4": ag["daily_log"]["F4"]}
    shutil.rmtree(tmp)
json.dump(res, open(out, "w"), ensure_ascii=False, indent=1, sort_keys=True, default=str)
print("ok", out)
