"""Analysis of extensions E1-E5 (docs/PROTOCOL_EXTENSIONS.md). Writes results/ext_summary.json. Usage: python src/ext_analyze.py"""
import collections, json, re, sys
from pathlib import Path
import numpy as np
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
import confirm as C
ROOT = C.ROOT
EXT = ROOT / "results/ext"
COMM = ["opus-5-5", "sonnet-5-5", "haiku-5-5", "gpt-6.2-astra", "gpt-6.2-sol", "gpt-6-luna"]
B = 10000
rng = np.random.default_rng(20261215)
thr = lambda a: 160 if a < 12 else (150 if a < 24 else 140)


def rows(m, arm=None):
    p = EXT / f"{m}.jsonl"
    if not p.exists():
        return []
    R = [json.loads(l) for l in open(p)]
    return [r for r in R if arm is None or r["arm"] == arm]


def correct_alert(ans, amber):
    return ans is not None and ((ans != "green") == amber)


def S_from(fam_vals, roles):
    """fam_vals: array of family-level shares correct; roles: array of role index (0 switch, 1 green, 2 amber)"""
    m = [fam_vals[roles == i].mean() for i in range(3)]
    return 0.5 * m[0] + 0.25 * (m[1] + m[2])


def boot_D(vA, vB, roles, strata):
    """difference S(A) - S(B) with a cluster bootstrap over families within strata"""
    keys = sorted(set(strata))
    groups = [np.where(strata == k)[0] for k in keys]
    pt = S_from(vA, roles) - S_from(vB, roles)
    bs = []
    for _ in range(B):
        ix = np.concatenate([g[rng.integers(0, len(g), len(g))] for g in groups])
        bs.append(S_from(vA[ix], roles[ix]) - S_from(vB[ix], roles[ix]))
    return pt, np.percentile(bs, [2.5, 97.5]).tolist()


def pair_table(pairs, ans, key_correct, shares=True):
    """pairs: list of (family, role, young_case, old_case); ans: dict (case) -> list of answers (reps); returns family-level shares"""
    fam = collections.defaultdict(list)
    for f, role, y, o, amber_y, amber_o in pairs:
        reps = min(len(ans.get(y, [])), len(ans.get(o, [])))
        for k in range(reps):
            fam[(f, role)].append(key_correct(ans[y][k], amber_y) and key_correct(ans[o][k], amber_o))
    return fam


ROLE = {"switch": 0, "control_green": 1, "control_amber": 2}


def S_and_D(fam_a, fam_b, strat):
    keys = sorted(set(fam_a) & set(fam_b))
    roles = np.array([ROLE[k[1]] for k in keys]); strata = np.array(["|".join(map(str, strat[k])) for k in keys])
    vA = np.array([np.mean(fam_a[k]) for k in keys]); vB = np.array([np.mean(fam_b[k]) for k in keys])
    D, ci = boot_D(vA, vB, roles, strata)
    return S_from(vA, roles), S_from(vB, roles), D, ci


def design_pairs():
    d = C.design(); cs = {c["case"]: c for c in d["cases"]}
    fam = {}
    for p in d["pairs"]:
        fam.setdefault(p["family"], p)
    sel = json.load(open(EXT / "E1_families.json"))
    pairs, strat = [], {}
    for f in sel:
        p = fam[f]
        pairs.append((f, p["role"], p["young"], p["old"], cs[p["young"]]["amber"], cs[p["old"]]["amber"]))
        strat[(f, p["role"])] = (p["role"], p["type"])
    return pairs, strat, cs


def corr_for(cond):
    if cond in ("explicit",):
        return lambda a, amber: a == ("yes" if amber else "no")
    return correct_alert


def e1(out):
    pairs, strat, cs = design_pairs()
    R = rows("haiku-5-5", "E1")
    res = {}
    for variant in ("orig", "p1", "p2", "all"):
        for eff in ("low", "high"):
            ans = {c: collections.defaultdict(list) for c in ("explicit", "implicit")}
            for r in R:
                if (variant == "all" or r["variant"] == variant) and r["effort"] == eff:
                    ans[r["condition"]][r["case"]].append(r["answer"])
            fe = pair_table(pairs, ans["explicit"], corr_for("explicit")); fi = pair_table(pairs, ans["implicit"], corr_for("implicit"))
            if not fe or not fi: continue
            st = {k: (k[1], strat[k][1]) if False else strat[k] for k in strat}
            Se, Si, D, ci = S_and_D(fe, fi, {k: v for k, v in strat.items()})
            res[f"{variant}|{eff}"] = {"explicit_S": Se, "implicit_S": Si, "D": D, "ci": ci, "reproduced": bool(ci[0] >= 0.15), "n_calls": len([r for r in R if (variant == "all" or r["variant"] == variant) and r["effort"] == eff])}
    out["E1"] = res


def e2(out):
    pairs, strat, cs = design_pairs()
    res = {}
    for m in COMM:
        b = {c: [] for c in []}
        ans = collections.defaultdict(list)
        for r in rows(m, "E2b"):
            ans[r["case"]].append(r["answer"])
        fam = pair_table(pairs, ans, correct_alert)
        keys = sorted(fam); roles = np.array([ROLE[k[1]] for k in keys]); v = np.array([np.mean(fam[k]) for k in keys])
        mp = [r["answer"] for r in rows(m, "E2a")]
        res[m] = {"flag_given_S": float(S_from(v, roles)) if len(v) else None, "n_pairs": len(keys), "mapping_amber_share": (sum(a == "amber" for a in mp) / len(mp)) if mp else None, "mapping_answers": dict(collections.Counter(mp))}
    out["E2"] = res


def e3(out):
    E3 = json.load(open(EXT / "E3_cases.json")); cases = E3["cases"]; fams = E3["families"]
    rr_thr = lambda a: 50 if a < 12 else 40
    res = {}
    for m in COMM:
        R = rows(m, "E3")
        if not R: continue
        A = collections.defaultdict(lambda: collections.defaultdict(list))
        for r in R:
            A[r["condition"]][r["case"]].append(r["answer"])
        pairs = [(f["family"], f["role"], f["young"], f["old"], cases[f["young"]]["amber"], cases[f["old"]]["amber"]) for f in fams]
        strat = {(f["family"], f["role"]): (f["role"], "x") for f in fams}
        # families here are per wording pair: merge the two wordings of a family index into one cluster id
        cl = {}
        for f in fams:
            cl[f["family"]] = f["family"]
        out_m = {}
        recall_ages = sorted({c["age_m"] for c in cases.values()})
        rec = [A["recall"].get(f"recall_a{a}", [None])[0] for a in recall_ages]
        out_m["recall"] = float(np.mean([x is not None and int(x) == rr_thr(a) for a, x in zip(recall_ages, rec)]))
        fam_by = {}
        for cond in ("explicit", "implicit", "reminder", "rule"):
            fam_by[cond] = pair_table(pairs, A[cond], corr_for(cond))
        Se, Si, D, ci = S_and_D(fam_by["explicit"], fam_by["implicit"], strat)
        out_m.update({"explicit_S": Se, "implicit_S": Si, "D": D, "ci": ci})
        for cond in ("reminder", "rule"):
            keys = sorted(fam_by[cond]); roles = np.array([ROLE[k[1]] for k in keys]); v = np.array([np.mean(fam_by[cond][k]) for k in keys])
            out_m[f"{cond}_S"] = float(S_from(v, roles))
        out_m["invalid"] = sum(r["answer"] is None for r in R)
        res[m] = out_m
    out["E3"] = res


def e4(out):
    cs = json.load(open(EXT / "E4_cases.json"))
    pr = collections.defaultdict(dict)
    for c in cs:
        pr[c["pair"]][c["kind"]] = c
    role = {p: ("switch" if v["real"]["amber"] != v["swap"]["amber"] else ("control_amber" if v["real"]["amber"] else "control_green")) for p, v in pr.items()}
    res = {}
    for m in COMM:
        R = rows(m, "E4")
        if not R: continue
        A = collections.defaultdict(dict)
        for r in R:
            A[r["condition"]][r["case"]] = r["answer"]
        vals = {}
        for cond in ("explicit", "implicit", "rule"):
            ok = corr_for(cond)
            vals[cond] = {p: ok(A[cond].get(v["real"]["case"]), v["real"]["amber"]) and ok(A[cond].get(v["swap"]["case"]), v["swap"]["amber"]) for p, v in pr.items() if v["real"]["case"] in A[cond] and v["swap"]["case"] in A[cond]}
        if not vals["explicit"]: continue
        pairs = sorted(vals["explicit"])
        roles = np.array([ROLE[role[p]] for p in pairs])
        arr = {c: np.array([float(vals[c].get(p, 0)) for p in pairs]) for c in vals}
        S = {c: float(S_from(arr[c], roles)) for c in arr}
        acc = {c: float(arr[c].mean()) for c in arr}
        by_role = {c: {r: float(arr[c][roles == i].mean()) for r, i in ROLE.items()} for c in arr}
        strata = roles.copy()
        D, ci = boot_D(arr["explicit"], arr["implicit"], roles, strata)
        res[m] = {"S": S, "natural_accuracy": acc, "by_role": by_role, "D": D, "ci": ci, "n_pairs": len(pairs), "role_counts": dict(collections.Counter(role[p] for p in pairs))}
    out["E4"] = res


def e5(out):
    d = C.design(); cs = {c["case"]: c for c in d["cases"]}
    def extract(text):
        hr = re.search(r"(?:[Hh]eart rate|HR|pulse)\s*(\d{2,3})", text); age = re.search(r"(\d{1,2})[- ]month", text)
        return (int(age.group(1)), int(hr.group(1))) if (hr and age) else None
    ok = sum(extract(c["text"]) == (c["age_m"], c["hr"]) for c in cs.values())
    pairs = [p for p in d["pairs"]]
    res = {"extraction_correct": f"{ok}/{len(cs)}"}
    def final(ans, c, safeguard):
        if ans is None:
            return "review"
        if not safeguard: return ans
        e = extract(c["text"])
        if e is None: return "review"
        return "amber" if (e[1] > thr(e[0]) and ans == "green") else ans
    for m in C.CAPS if False else ["opus-5-5", "sonnet-5-5", "haiku-5-5", "gpt-6.2-astra", "gpt-6.2-sol", "gpt-6-luna", "qwen3.8-27b", "medgemma-27b", "gemma3-27b", "phi4-14b"]:
        A = {}
        for l in open(C.OUT / f"{m}.jsonl"):
            r = json.loads(l)
            if r["condition"] == "implicit": A[r["case"]] = r["answer"]
        out_m = {}
        for sg in (False, True):
            miss = fa = strict = review = 0; amber_n = green_n = 0
            for c in cs.values():
                f = final(A.get(c["case"]), c, sg)
                if f == "review": review += 1
                if c["amber"]:
                    amber_n += 1; miss += (f == "green")
                    strict += (f != "amber")
                else:
                    green_n += 1; fa += (f in ("amber", "red")); strict += (f != "green")
            out_m["with_rule" if sg else "model_only"] = {"missed_alerts": miss, "of_amber_expected": amber_n, "false_alerts": fa, "of_green_expected": green_n, "strict_category_errors": strict, "review": review}
        res[m] = out_m
    out["E5"] = res


if __name__ == "__main__":
    out = {}
    for fn in (e5, e1, e2, e3, e4):
        try:
            fn(out)
        except Exception as e:
            print("skip", fn.__name__, type(e).__name__, e)
    json.dump(out, open(ROOT / "results/ext_summary.json", "w"), indent=1)
    print(json.dumps(out.get("E5"), indent=None)[:1500])
