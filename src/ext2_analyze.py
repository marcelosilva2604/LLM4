"""Analysis of E6 and E7 (docs/PROTOCOL_EXTENSIONS2.md). Writes results/ext2_summary.json."""
import collections, json, sys
from pathlib import Path
import numpy as np
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
import confirm as C
import ext_analyze as EA
import ext2
ROOT = C.ROOT
OUT = ROOT / "results/ext2"


def analyze_file(path):
    rows = [json.loads(l) for l in open(path)]
    A = collections.defaultdict(lambda: collections.defaultdict(list))
    for r in rows:
        A[r["condition"]][r["case"]].append(r["answer"])
    pairs, strat, cs = EA.design_pairs()
    d = C.design()
    rec = [A["recall"].get(f"recall_a{a}", [None])[0] for a in d["ages"]]
    recall = float(np.mean([x is not None and int(x) == C.threshold(a) for a, x in zip(d["ages"], rec)]))
    fam = {c: EA.pair_table(pairs, A[c], EA.corr_for(c)) for c in ("explicit", "implicit", "rule")}
    keys = sorted(fam["explicit"]); roles = np.array([EA.ROLE[k[1]] for k in keys])
    S = {c: float(EA.S_from(np.array([np.mean(fam[c][k]) for k in keys]), roles)) for c in fam}
    Se, Si, D, ci = EA.S_and_D(fam["explicit"], fam["implicit"], strat)
    # lower bound of explicit S (cluster bootstrap)
    ve = np.array([np.mean(fam["explicit"][k]) for k in keys]); strata = np.array(["|".join(map(str, strat[k])) for k in keys])
    groups = [np.where(strata == s)[0] for s in sorted(set(strata))]
    bs = []
    for _ in range(EA.B):
        ix = np.concatenate([g[EA.rng.integers(0, len(g), len(g))] for g in groups]); bs.append(EA.S_from(ve[ix], roles[ix]))
    lb = float(np.percentile(bs, 2.5))
    invalid = sum(r["answer"] is None for r in rows)
    comp = bool(lb >= 0.80 and recall >= 0.80)
    return {"n_rows": len(rows), "invalid": invalid, "recall": recall, "explicit_S": S["explicit"], "explicit_lb": lb, "implicit_S": S["implicit"], "rule_S": S["rule"], "D": D, "ci": ci, "competent": comp, "gap": bool(comp and ci[0] >= 0.15)}


if __name__ == "__main__":
    out = {}
    for m in ext2.E6:
        p = OUT / f"{m}.jsonl"
        if p.exists() and sum(1 for _ in open(p)) >= 261:
            out[m] = analyze_file(p)
    p7 = OUT / "qwen3.8-27b_reasoning.jsonl"
    if p7.exists() and sum(1 for _ in open(p7)) >= 261:
        out["qwen3.8-27b (reasoning)"] = analyze_file(p7)
    json.dump(out, open(ROOT / "results/ext2_summary.json", "w"), indent=1)
    for m, v in out.items():
        print(f"{m:28s} n={v['n_rows']} inv={v['invalid']} recall={v['recall']:.2f} expl={v['explicit_S']:.2f} (lb {v['explicit_lb']:.2f}) impl={v['implicit_S']:.2f} rule={v['rule_S']:.2f} D={v['D']:.2f} [{v['ci'][0]:.2f},{v['ci'][1]:.2f}] competent={v['competent']} gap={v['gap']}")
