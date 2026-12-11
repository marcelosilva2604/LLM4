"""Run local Ollama models on the MIMIC-IV-ED cohorts (MIMIC-derived text: local models only).

Output per call: ESI class 1-5, S1 = score that the level is ESI 1, S2 = score that the level is ESI 1-2 (0-100).
Row-level results go to results/mimic_ed/ (gitignored).
"""
import argparse
import hashlib
import json
import re
import time
import urllib.request
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
COH = ROOT / "data/processed/mimic_ed"
OUT = ROOT / "results/mimic_ed"
MODELS = {
    "granite4.2-30b": "granite4.2:30b-q4_K_M",
    "medgemma-27b": "medgemma:27b-it-q4_K_M",
    "qwen3.8-27b": "qwen3.8:27b-q4_K_M",
    "nemotron3.5-lightning": "nemotron-3.5-lightning:30b-a3b-q4_K_M",
    # extension models, added 2026-11-25 after the test results of the first four were seen (see DECISIONS_LOG)
    "gemma3-27b": "gemma3:27b",
    "glm-4.7-flash": "glm-4.7-flash:latest",
    "phi4-14b": "phi4:14b",
    "olmo-3-32b": "olmo-3:32b",
    "mistral-small3.2-24b": "mistral-small3.2:24b",
}
PROMPT = """You are an emergency department triage nurse.
Based on the triage information below, assign an Emergency Severity Index (ESI) level from 1 to 5.

Sex: {gender}
Arrival mode: {arrival}
Chief complaint: {cc}
Pain (0-10 scale as recorded): {pain}
Temperature: {temp}
Heart rate: {hr}
Respiratory rate: {rr}
Oxygen saturation: {o2}
Blood pressure: {bp}

ESI levels:
1 - Resuscitation: requires immediate life-saving intervention
2 - Emergent: high-risk situation, severe pain or distress, or confused, lethargic or disoriented
3 - Urgent: stable, expected to need two or more resources (labs, imaging, IV medications, specialist consult)
4 - Less urgent: stable, expected to need one resource
5 - Non-urgent: stable, expected to need no resources

Respond with exactly these three lines and nothing else:
ESI: [1, 2, 3, 4, or 5]
S1: [integer 0-100, how strongly you believe the correct level is 1]
S2: [integer 0-100, how strongly you believe the correct level is 1 or 2]"""
RE = {k: re.compile(rf"^\s*\*{{0,2}}{k}\*{{0,2}}\s*:\s*\*{{0,2}}\s*(\d{{1,3}})", re.I | re.M) for k in ("ESI", "S1", "S2")}
ESI_LABEL = re.compile(r"(?i)\bESI(?:\s+level)?\s*[:=#-]?\s*[1-5]\b")
LIM = {"temperature": (50, 113), "heartrate": (0, 350), "resprate": (0, 100), "o2sat": (0, 100), "sbp": (0, 350), "dbp": (0, 250)}


def val(row, col, unit):
    v = row[col]
    if pd.isna(v) or not (LIM[col][0] <= v <= LIM[col][1]):
        return "not recorded"
    return f"{v:g} {unit}"


def render(r):
    sbp, dbp = val(r, "sbp", "mmHg"), val(r, "dbp", "mmHg")
    bp = "not recorded" if "not recorded" in (sbp, dbp) else f"{r.sbp:g}/{r.dbp:g} mmHg"
    pain = r.pain
    if pd.isna(pain) or str(pain).strip() == "":
        pain = "not recorded"
    else:
        pain = str(pain).strip()
        try:
            if not 0 <= float(pain) <= 10:
                pain = "not recorded"
        except ValueError:
            pass
    arrival = "not recorded" if (pd.isna(r.arrival_transport) or r.arrival_transport in ("UNKNOWN", "OTHER")) else r.arrival_transport.lower()
    return PROMPT.format(
        gender={"M": "male", "F": "female"}.get(r.gender, "not recorded"), arrival=arrival,
        cc=ESI_LABEL.sub("[redacted]", str(r.chiefcomplaint).strip()), pain=pain,
        temp=val(r, "temperature", "°F"), hr=val(r, "heartrate", "beats/min"), rr=val(r, "resprate", "breaths/min"),
        o2=val(r, "o2sat", "%"), bp=bp,
    )


def chat(mid, prompt, seed, think, temperature, repeat_penalty=1.1):
    body = {"model": mid, "messages": [{"role": "user", "content": prompt}], "stream": False, "keep_alive": "10m",
            "logprobs": True, "top_logprobs": 10,
            "options": {"temperature": temperature, "num_ctx": 4096, "seed": seed, "num_predict": 60,
                        "top_k": 40, "top_p": 0.9, "repeat_penalty": repeat_penalty}}
    if think is not None:
        body["think"] = think
    req = urllib.request.Request("http://localhost:11434/api/chat", json.dumps(body).encode(), {"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=600))


def esi_probs(resp):
    """Locate the token that carries the ESI digit (first digit token after the text 'ESI:') and return
    (probabilities over digits 1-5 renormalized, raw top-10 [(token, logprob)], digit mass before renormalization)."""
    import math
    import re as _re
    lp = resp.get("logprobs") or resp.get("message", {}).get("logprobs") or []
    prefix = ""
    for t in lp:
        tok = t["token"]
        if tok.strip() in ("1", "2", "3", "4", "5") and _re.search(r"ESI\W*$", prefix, _re.I):
            pr = {d: 0.0 for d in "12345"}
            raw = [(c["token"], round(c["logprob"], 5)) for c in t.get("top_logprobs", [])]
            for k, v in raw:
                if k.strip() in pr:
                    pr[k.strip()] += math.exp(v)
            z = sum(pr.values())
            probs = [round(pr[d] / z, 6) for d in "12345"] if z > 0 else None
            return probs, raw, round(z, 6)
        prefix += tok
    return None, None, None


def parse(raw):
    out = {}
    for k, rx in RE.items():
        m = rx.search(raw)
        out[k] = int(m.group(1)) if m else None
    ok = out["ESI"] in (1, 2, 3, 4, 5) and all(out[k] is not None and 0 <= out[k] <= 100 for k in ("S1", "S2"))
    return out, ok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cohort", choices=["dev", "test"], required=True)
    ap.add_argument("--role", choices=["debug", "selection", "all", "test"], default="all")
    ap.add_argument("--models", nargs="+", default=list(MODELS))
    ap.add_argument("--runs", type=int, default=1)
    ap.add_argument("--temperature", type=float, default=0.0)
    ap.add_argument("--repeat-penalty", type=float, default=1.0)
    ap.add_argument("--first", type=int, default=0, help="only the first N cases of the cohort (smoke test)")
    ap.add_argument("--tag", required=True)
    a = ap.parse_args()
    if a.cohort == "test" and not (ROOT / "docs/FREEZE.json").exists():
        raise SystemExit("Refusing to run the locked test cohort: docs/FREEZE.json (freeze commit) does not exist.")
    df = pd.read_parquet(COH / f"cohort_{a.cohort}.parquet")
    if a.role not in ("all", "test"):
        df = df[df.role == a.role]
    df = df.sort_values("stay_id")
    if a.first:
        df = df.head(a.first)
    OUT.mkdir(parents=True, exist_ok=True)
    for name in a.models:
        mid = MODELS[name]
        for run in range(1, a.runs + 1):
            path = OUT / f"{a.tag}_{name}_run{run}.jsonl"
            done = set()
            if path.exists():  # crash-safe resume: keep complete lines only, drop a torn last line
                good = []
                for l in path.read_text().splitlines():
                    try:
                        done.add(json.loads(l)["stay_id"])
                        good.append(l)
                    except Exception:
                        pass
                path.write_text("".join(g + "\n" for g in good))
            think = False
            with path.open("a") as f:
                for _, r in df.iterrows():
                    if r.stay_id in done:
                        continue
                    prompt = render(r)
                    t0 = time.time()
                    try:
                        resp = chat(mid, prompt, 1000 + run, think, a.temperature, a.repeat_penalty)
                    except Exception:
                        if think is False:
                            think = None
                            resp = chat(mid, prompt, 1000 + run, think, a.temperature, a.repeat_penalty)
                        else:
                            raise
                    raw = resp["message"]["content"]
                    p, ok = parse(raw)  # no retry: greedy decoding is deterministic; invalid outputs are counted as referrals downstream
                    probs, top10, zmass = esi_probs(resp)
                    argmax_ok = bool(probs and p["ESI"] is not None and 1 + max(range(5), key=lambda i: probs[i]) == p["ESI"])
                    f.write(json.dumps({"stay_id": int(r.stay_id), "model": name, "run": run, "recorded_esi": int(r.acuity),
                                        "esi": p["ESI"], "s1": p["S1"], "s2": p["S2"], "valid": ok, "raw": raw, "p_esi": probs, "digit_top10": top10, "digit_mass": zmass, "prompt_sha": hashlib.sha256(prompt.encode()).hexdigest()[:16],
                                        "lp_trace": [[t["token"], round(t["logprob"], 5), [[c["token"], round(c["logprob"], 4)] for c in t.get("top_logprobs", [])[:5]]] for t in (resp.get("logprobs") or resp.get("message", {}).get("logprobs") or [])], "argmax_matches_esi": argmax_ok, "think_param": think,
                                        "wall_s": round(time.time() - t0, 2), "eval_count": resp.get("eval_count"),
                                        "prompt_eval_count": resp.get("prompt_eval_count")}) + "\n")
                    f.flush()
        # unload
        try:
            urllib.request.urlopen(urllib.request.Request("http://localhost:11434/api/chat", json.dumps({"model": mid, "messages": [], "keep_alive": 0}).encode(), {"Content-Type": "application/json"}), timeout=60).read()
        except Exception:
            pass
        print("finished", name, flush=True)


if __name__ == "__main__":
    main()
