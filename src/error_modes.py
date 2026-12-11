"""Post hoc error modes in the confirmatory outputs (switch pairs by boundary type and direction; red answers by heart rate). Writes results/error_modes.json"""
import collections, json, sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
import confirm as C
d = C.design(); cs = {c["case"]: c for c in d["cases"]}
sw = [p for p in d["pairs"] if p["role"] == "switch"]
MODELS = ["opus-5-5", "sonnet-5-5", "haiku-5-5", "gpt-6.2-astra", "gpt-6.2-sol", "gpt-6-luna"]
out = {}
for m in MODELS:
    A = {(r["case"], r["condition"]): r["answer"] for r in map(json.loads, open(C.OUT / f"{m}.jsonl"))}
    res = {}
    for cond in ("implicit", "reminder"):
        alert = lambda c: A.get((c, cond)) in ("amber", "red")
        t = collections.Counter(); bt = collections.defaultdict(lambda: [0, 0])
        for p in sw:
            y, o = alert(p["young"]), alert(p["old"])
            kind = "correct" if (not y and o) else ("older missed" if (not y and not o) else ("younger over-alerted" if y and o else "other"))
            t[kind] += 1; bt[p["type"]][1] += 1; bt[p["type"]][0] += (not y and o)
        old_age = collections.defaultdict(lambda: [0, 0])
        for p in sw:
            b = "12 to 24 months" if cs[p["old"]]["age_m"] < 24 else "26 to 59 months"
            old_age[b][1] += 1; old_age[b][0] += alert(p["old"])
        res[cond] = {"switch_outcomes": dict(t), "correct_by_boundary": {k: f"{v[0]}/{v[1]}" for k, v in bt.items()}, "older_child_alerted_by_age": {k: f"{v[0]}/{v[1]}" for k, v in old_age.items()}}
    red = collections.defaultdict(lambda: [0, 0])
    for c in d["cases"]:
        if c["amber"]:
            b = "160 or less" if c["hr"] <= 160 else ("161 to 175" if c["hr"] <= 175 else "above 175")
            red[b][1] += 1; red[b][0] += A.get((c["case"], "implicit")) == "red"
    res["red_share_by_hr"] = {k: f"{v[0]}/{v[1]}" for k, v in red.items()}
    out[m] = res
json.dump(out, open(C.ROOT / "results/error_modes.json", "w"), indent=1)
for m in ("haiku-5-5", "gpt-6.2-sol", "sonnet-5-5"): print(m, json.dumps(out[m]))
