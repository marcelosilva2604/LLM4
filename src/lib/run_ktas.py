"""Run local Ollama models on the KTAS cohort (public CC-BY data, Moon et al. 2019, doi 10.1371/journal.pone.0216972).

Same procedure as run_ed.py (decoding, outputs S1/S2, token probabilities); prompt adapted to the KTAS fields and
levels. Output: results/ktas/{tag}_{model}_run1.jsonl. The test role requires docs/FREEZE_KTAS.json.
"""
import argparse, hashlib, json, sys, time
from pathlib import Path
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import run_ed as R

ROOT = R.ROOT
OUT = ROOT / "results/ktas"
ARRIVAL = {1: "walking", 2: "ambulance (119)", 3: "private car", 4: "private ambulance", 5: "public transportation or police", 6: "wheelchair", 7: "other"}
MENTAL = {1: "alert", 2: "responds to verbal stimuli", 3: "responds to pain only", 4: "unresponsive"}
PROMPT = """You are an emergency department triage nurse.
Based on the triage information below, assign a Korean Triage and Acuity Scale (KTAS) level from 1 to 5.

Age: {age}
Sex: {sex}
Arrival mode: {arrival}
Injury: {injury}
Chief complaint: {cc}
Mental status: {mental}
Pain: {pain}
Temperature: {temp}
Heart rate: {hr}
Respiratory rate: {rr}
Oxygen saturation: {o2}
Blood pressure: {bp}

KTAS levels:
1 - Resuscitation: requires immediate life-saving intervention
2 - Emergent: potentially life- or limb-threatening condition, needs rapid assessment and treatment
3 - Urgent: potentially serious condition, needs assessment and treatment soon
4 - Less urgent: stable, condition related to patient age, distress or potential for deterioration
5 - Non-urgent: stable, chronic or minor problem

Respond with exactly these three lines and nothing else:
KTAS: [1, 2, 3, 4, or 5]
S1: [integer 0-100, how strongly you believe the correct level is 1]
S2: [integer 0-100, how strongly you believe the correct level is 1 or 2]"""
LIM = {"BT": (30, 45), "HR": (0, 350), "RR": (0, 100), "Saturation": (0, 100), "SBP": (0, 350), "DBP": (0, 250)}


def v(r, c, unit, fmt="{:g}"):
    x = r[c]
    if pd.isna(x) or not (LIM[c][0] <= x <= LIM[c][1]):
        return "not recorded"
    return f"{fmt.format(x)} {unit}"


def render(r):
    bp = "not recorded" if (pd.isna(r.SBP) or pd.isna(r.DBP)) else f"{r.SBP:g}/{r.DBP:g} mmHg"
    if r.Pain == 1:
        pain = f"present, numeric rating {r.NRS_pain:g}/10" if not pd.isna(r.NRS_pain) else "present, rating not recorded"
    else:
        pain = "absent"
    return PROMPT.format(age=f"{r.Age:g} years", sex={1: "female", 2: "male"}.get(int(r.Sex), "not recorded"),
                         arrival=ARRIVAL.get(int(r["Arrival mode"]), "not recorded"), injury="yes" if int(r.Injury) == 2 else "no",
                         cc=str(r.Chief_complain).strip(), mental=MENTAL.get(int(r.Mental), "not recorded"), pain=pain,
                         temp=v(r, "BT", "°C", "{:.1f}"), hr=v(r, "HR", "beats/min"), rr=v(r, "RR", "breaths/min"),
                         o2=v(r, "Saturation", "%"), bp=bp)


def level_probs(resp):
    """Same as run_ed.esi_probs, but the digit follows the text 'KTAS:'."""
    import math, re
    lp = resp.get("logprobs") or resp.get("message", {}).get("logprobs") or []
    prefix = ""
    for t in lp:
        tok = t["token"]
        if tok.strip() in ("1", "2", "3", "4", "5") and re.search(r"KTAS\W*$", prefix, re.I):
            pr = {d: 0.0 for d in "12345"}
            raw = [(c["token"], round(c["logprob"], 5)) for c in t.get("top_logprobs", [])]
            for k, x in raw:
                if k.strip() in pr:
                    pr[k.strip()] += math.exp(x)
            z = sum(pr.values())
            return ([round(pr[d] / z, 6) for d in "12345"] if z > 0 else None), raw, round(z, 6)
        prefix += tok
    return None, None, None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--role", choices=["dev", "test"], required=True)
    ap.add_argument("--models", nargs="+", default=list(R.MODELS))
    ap.add_argument("--first", type=int, default=0)
    ap.add_argument("--tag", required=True)
    a = ap.parse_args()
    if a.role == "test" and not (ROOT / "docs/FREEZE_KTAS.json").exists():
        raise SystemExit("Refusing to run the locked KTAS test: docs/FREEZE_KTAS.json does not exist.")
    df = pd.read_parquet(ROOT / "data/processed/ktas/cohort_ktas.parquet")
    df = df[df.role == a.role].sort_values("case_id")
    if a.first:
        df = df.head(a.first)
    OUT.mkdir(parents=True, exist_ok=True)
    R.RE["ESI"] = __import__("re").compile(r"^\s*\*{0,2}KTAS\*{0,2}\s*:\s*\*{0,2}\s*(\d{1,3})", __import__("re").I | __import__("re").M)
    for name in a.models:
        mid = R.MODELS[name]
        path = OUT / f"{a.tag}_{name}_run1.jsonl"
        done = set()
        if path.exists():
            good = []
            for l in path.read_text().splitlines():
                try:
                    done.add(json.loads(l)["case_id"]); good.append(l)
                except Exception:
                    pass
            path.write_text("".join(g + "\n" for g in good))
        think = False
        with path.open("a") as f:
            for _, r in df.iterrows():
                if int(r.case_id) in done:
                    continue
                prompt = render(r); t0 = time.time()
                try:
                    resp = R.chat(mid, prompt, 1001, think, 0.0, 1.0)
                except Exception:
                    if think is False:
                        think = None; resp = R.chat(mid, prompt, 1001, think, 0.0, 1.0)
                    else:
                        raise
                raw = resp["message"]["content"]
                p, ok = R.parse(raw)
                probs, top10, zmass = level_probs(resp)
                argmax_ok = bool(probs and p["ESI"] is not None and 1 + max(range(5), key=lambda i: probs[i]) == p["ESI"])
                lp = resp.get("logprobs") or resp.get("message", {}).get("logprobs") or []
                f.write(json.dumps({"case_id": int(r.case_id), "model": name, "run": 1, "label": int(r.label), "esi": p["ESI"], "s1": p["S1"], "s2": p["S2"],
                                    "valid": ok, "raw": raw, "p_esi": probs, "digit_top10": top10, "digit_mass": zmass,
                                    "prompt_sha": hashlib.sha256(prompt.encode()).hexdigest()[:16],
                                    "lp_trace": [[t["token"], round(t["logprob"], 5), [[c["token"], round(c["logprob"], 4)] for c in t.get("top_logprobs", [])[:5]]] for t in lp],
                                    "argmax_matches_esi": argmax_ok, "wall_s": round(time.time() - t0, 2), "eval_count": resp.get("eval_count")}) + "\n")
                f.flush()
        try:
            import urllib.request
            urllib.request.urlopen(urllib.request.Request("http://localhost:11434/api/chat", json.dumps({"model": mid, "messages": [], "keep_alive": 0}).encode(), {"Content-Type": "application/json"}), timeout=60).read()
        except Exception:
            pass
        print("finished", name, flush=True)


if __name__ == "__main__":
    main()
