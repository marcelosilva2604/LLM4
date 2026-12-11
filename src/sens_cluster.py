"""Post hoc sensitivity analysis: families that share a case text are grouped (connected components) and resampled together.
Also writes per-model counts of implicit answers by category. Outputs results/confirm_cluster_sensitivity.json"""
import json, sys, collections
from pathlib import Path
import numpy as np
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
import confirm as C, analyze as An
d = C.design()
fam_cases = collections.defaultdict(set)
for p in d["pairs"]:
    fam_cases[p["family"]].update([p["young"], p["old"]])
par = {}
def find(x):
    while par.setdefault(x, x) != x:
        par[x] = par[par[x]]; x = par[x]
    return x
owner = {}
for f, cs in fam_cases.items():
    for c in cs:
        if c in owner:
            par[find(f)] = find(owner[c])
        owner.setdefault(c, f)
comp = collections.defaultdict(list)
keys0, _ = An.family_matrix(d, {}, "implicit", False)
for i, k in enumerate(keys0):
    comp[find(k[2])].append(i)
groups = list(comp.values())
print("families", len(keys0), "clusters", len(groups), "largest", max(map(len, groups)))
rng = np.random.default_rng(20261213)
B = 10000
boot = [np.concatenate([groups[j] for j in rng.integers(0, len(groups), len(groups))]) for _ in range(B)]
out = {}
for m in An.MODELS:
    if not (C.OUT / f"{m}.jsonl").exists():
        continue
    A = An.load(m)
    ke, ve = An.family_matrix(d, A, "explicit", False)
    ki, vi = An.family_matrix(d, A, "implicit", False)
    point = An.score(ke, ve)[0] - An.score(ki, vi)[0]
    bs = np.array([An.score(ke, ve, ix)[0] - An.score(ki, vi, ix)[0] for ix in boot])
    cnt = collections.Counter(A.get((c["case"], "implicit")) for c in d["cases"])
    out[m] = {"D": point, "ci": np.percentile(bs, [2.5, 97.5]).tolist(), "implicit_counts": {str(k): v for k, v in cnt.items()}}
    print(m, "D %.2f [%.2f, %.2f]" % (point, *out[m]["ci"]), dict(cnt))
json.dump({"clusters": len(groups), "families": len(keys0), "models": out}, open(C.ROOT / "results/confirm_cluster_sensitivity.json", "w"), indent=1)
