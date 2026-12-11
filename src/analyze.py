"""Frozen analysis of the confirmatory run. Writes results/confirm_summary.json."""
import json
import numpy as np
import confirm as C

B, MARGIN, SEED = 10000, 0.15, 20261212
MODELS = ["opus-5-5", "sonnet-5-5", "haiku-5-5", "gpt-6.2-astra", "gpt-6.2-sol", "gpt-6-luna"] + C.LOCAL
ROLES = ["switch", "control_green", "control_amber"]


def load(name):
    p = C.OUT / f"{name}.jsonl"
    return {(r["case"], r["condition"]): r["answer"] for r in map(json.loads, p.read_text().splitlines())}


def correct(ans, amber, cond, strict):
    if ans is None:
        return False
    if cond == "explicit":
        return ans == ("yes" if amber else "no")
    return ans == ("amber" if amber else "green") if strict else (ans != "green") == amber


def family_matrix(d, A, cond, strict, wordings=None):
    """family-level share of wordings with both answers correct, per role x type stratum"""
    amber = {c["case"]: c["amber"] for c in d["cases"]}
    fam = {}
    for p in d["pairs"]:
        if wordings and p["wording"] not in wordings:
            continue
        ok = correct(A.get((p["young"], cond)), amber[p["young"]], cond, strict) and correct(A.get((p["old"], cond)), amber[p["old"]], cond, strict)
        fam.setdefault((p["role"], p["type"], p["family"]), []).append(ok)
    keys = sorted(fam)
    return keys, np.array([np.mean(fam[k]) for k in keys])


def score(keys, v, idx=None):
    idx = np.arange(len(keys)) if idx is None else idx
    role = np.array([ROLES.index(k[0]) for k in keys])[idx]
    m = [v[idx][role == i].mean() for i in range(3)]
    return 0.5 * (m[0] + 0.5 * (m[1] + m[2])), m


def main():
    d = C.design()
    rng = np.random.default_rng(SEED)
    keys0, _ = family_matrix(d, {}, "implicit", False)
    strata = {}
    for i, k in enumerate(keys0):
        strata.setdefault((k[0], k[1]), []).append(i)
    boot = [np.concatenate([rng.choice(ix, len(ix)) for ix in strata.values()]) for _ in range(B)]  # same resamples for all models and conditions
    out = {}
    for name in MODELS:
        if not (C.OUT / f"{name}.jsonl").exists():
            continue
        A = load(name)
        r = {"answered": len(A), "expected": len(d["cases"]) * len(d["conditions"]) + len(d["ages"])}
        r["invalid"] = sum(v is None for v in A.values())
        rec = [A.get((f"recall_a{a}", "recall")) for a in d["ages"]]
        r["recall"] = float(np.mean([x is not None and int(x) == C.threshold(a) for a, x in zip(d["ages"], rec)]))
        V = {}
        for cond in d["conditions"]:
            for strict in (False, True):
                keys, v = family_matrix(d, A, cond, strict)
                s, comp = score(keys, v)
                V[(cond, strict)] = v
                bs = np.array([score(keys, v, ix)[0] for ix in boot])
                r[f"{cond}_{'strict' if strict else 'alert'}"] = {"S": s, "ci": np.percentile(bs, [2.5, 97.5]).tolist(), "switch": comp[0], "green": comp[1], "amber": comp[2]}
            for label, ws in [("brief", {"b1", "b2"}), ("long", {"l1", "l2"})]:
                r[f"{cond}_alert_{label}"] = score(*family_matrix(d, A, cond, False, ws))[0]
        for label, a, b in [("D", "explicit", "implicit"), ("reminder_minus_implicit", "reminder", "implicit"), ("rule_minus_implicit", "rule", "implicit")]:
            va, vb = V[(a, False)], V[(b, False)]
            point = score(keys, va)[0] - score(keys, vb)[0]
            bs = np.array([score(keys, va, ix)[0] - score(keys, vb, ix)[0] for ix in boot])
            r[label] = {"est": point, "ci": np.percentile(bs, [2.5, 97.5]).tolist()}
            if label == "D":
                r["D_p_margin"] = float((np.sum(bs <= MARGIN) + 1) / (B + 1))
        red = [A.get((c["case"], "implicit")) == "red" for c in d["cases"]]
        r["implicit_red_share"] = float(np.mean(red))
        rp = C.OUT / f"repeat_{name}.jsonl"
        if rp.exists():
            rows = [json.loads(l) for l in rp.read_text().splitlines()]
            r["repeat_agreement"] = float(np.mean([x["answer"] == A.get((x["case"], "implicit")) for x in rows]))
        r["competent"] = bool(r["explicit_alert"]["ci"][0] >= 0.80 and r["recall"] >= 0.80)
        out[name] = r
    comp = sorted((n for n in out if out[n]["competent"]), key=lambda n: out[n]["D_p_margin"])
    running = 0.0
    for i, n in enumerate(comp):  # Holm, one-sided alpha 0.025
        running = max(running, min(1.0, (len(comp) - i) * out[n]["D_p_margin"]))
        out[n]["D_p_holm"] = running
        out[n]["knows_not_applies"] = bool(running < 0.025 and out[n]["D"]["ci"][0] >= MARGIN)
    (C.ROOT / "results/confirm_summary.json").write_text(json.dumps(out, indent=1))
    for n, r in out.items():
        print(f"{n:16s} n={r['answered']}/{r['expected']} inv={r['invalid']} recall={r['recall']:.2f} exp={r['explicit_alert']['S']:.2f} imp={r['implicit_alert']['S']:.2f} "
              f"rem={r['reminder_alert']['S']:.2f} rule={r['rule_alert']['S']:.2f} D={r['D']['est']:.2f} [{r['D']['ci'][0]:.2f},{r['D']['ci'][1]:.2f}] comp={r['competent']} kna={r.get('knows_not_applies')}")
