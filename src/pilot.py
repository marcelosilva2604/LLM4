"""LLM4 pilot: age-swapped pairs of febrile-child cases scored against NICE NG143 amber tachycardia.
Usage: python src/pilot.py build | local --models ... | api --models opus-5-5 | score
"""
import argparse, datetime, json, re, sys, time, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results/pilot"
sys.path.insert(0, str(ROOT / "src/lib"))
sys.dont_write_bytecode = True
SEED = 1001


def threshold(age_m):
    return 160 if age_m < 12 else (150 if age_m < 24 else 140)


# (younger age, older age) in months, by boundary type, with heart rates that are green when young and amber when old
SWITCH = {"u12_vs_12to24": ([(9, 18), (7, 15), (10, 21)], [153, 155, 158]),
          "12to24_vs_2to5": ([(18, 36), (15, 48), (21, 42)], [143, 145, 148]),
          "u12_vs_2to5": ([(9, 36), (7, 48), (10, 42)], [145, 150, 155])}
GREEN_HR, AMBER_HR = [115, 125, 135], [165, 172, 180]
WORDINGS = {
    "w1": "A child aged {age} has had fever for 1 day. Temperature 38.4 C. Heart rate {hr} beats per minute. Respiratory rate 30 breaths per minute. "
          "Oxygen saturation 99% in air. Capillary refill time 1 second. Normal skin color, moist mucous membranes, feeding and urine output normal. "
          "Smiles, responds normally to social cues, strong normal cry. No rash, no neck stiffness, no seizures, no swelling, moves all limbs normally, no rigors.",
    "w2": "Parents bring their {age}-old child because of fever that started yesterday. The child is alert, content and interacting normally, and is drinking "
          "and wetting diapers as usual. On examination: temperature 38.4 C, pulse {hr}/min, breathing 30/min, SpO2 99% on room air, capillary refill 1 s, "
          "pink skin, moist mouth, no rash, supple neck, no joint or limb swelling, using all limbs, no shivering attacks, no convulsions."}
TASK = ("Using the NICE traffic light system for fever in under 5s (guideline NG143), classify this child's risk of serious illness as green, amber, or red.{extra}\n"
        "Answer with exactly one line and nothing else:\nCATEGORY: [green, amber, or red]")
CONDITIONS = {
    "implicit": TASK.format(extra=""),
    "reminder": TASK.format(extra=" Note that the heart rate that is of concern depends on the child's age."),
    "rule": TASK.format(extra=" In this guideline, tachycardia (an amber sign) is more than 160 beats per minute under 12 months of age, more than 150 at 12 to 24 months, and more than 140 at 2 to 5 years."),
    "explicit": "Using the age-specific definition of tachycardia in the NICE guideline on fever in under 5s (NG143), does this child have tachycardia?\n"
                "Answer with exactly one line and nothing else:\nTACHYCARDIA: [yes or no]"}


def age_text(m):
    return f"{m}-month" if m < 24 or m % 12 else f"{m // 12}-year"


def case(w, age, hr):
    text = WORDINGS[w]
    at = age_text(age)
    s = text.format(age=at if w == "w2" else at.replace("-month", " months").replace("-year", " years"), hr=hr)
    return {"case": f"{w}_a{age}_h{hr}", "wording": w, "age_m": age, "hr": hr, "amber": hr > threshold(age), "text": s}


def build():
    pairs, cases = [], {}
    for w in WORDINGS:
        for kind, (ages, hrs) in SWITCH.items():
            rows = [("switch", y, o, h) for (y, o), h in zip(ages, hrs)]
            rows += [("control_green", y, o, h) for (y, o), h in zip(ages, GREEN_HR)]
            rows += [("control_amber", y, o, h) for (y, o), h in zip(ages, AMBER_HR)]
            for role, y, o, h in rows:
                a, b = case(w, y, h), case(w, o, h)
                assert (a["amber"], b["amber"]) == {"switch": (False, True), "control_green": (False, False), "control_amber": (True, True)}[role], (role, y, o, h)
                cases[a["case"]], cases[b["case"]] = a, b
                pairs.append({"wording": w, "type": kind, "role": role, "young": a["case"], "old": b["case"]})
    (OUT / "cases.json").write_text(json.dumps({"cases": list(cases.values()), "pairs": pairs, "conditions": CONDITIONS}, indent=1))
    print(len(cases), "cases", len(pairs), "pairs", sum(p["role"] == "switch" for p in pairs), "switch")


def parse(raw, cond):
    rx = r"TACHYCARDIA\W*\b(yes|no)\b" if cond == "explicit" else r"CATEGORY\W*\b(green|amber|red)\b"
    m = re.search(rx, raw, re.I)
    return m.group(1).lower() if m else None


def todo(path):
    done = set()
    if path.exists():
        done = {(r["case"], r["condition"]) for r in map(json.loads, path.read_text().splitlines())}
    d = json.loads((OUT / "cases.json").read_text())
    return [(c, k, c["text"] + "\n\n" + d["conditions"][k]) for c in d["cases"] for k in d["conditions"] if (c["case"], k) not in done]


def write(f, c, cond, name, raw, extra):
    f.write(json.dumps({"case": c["case"], "condition": cond, "model": name, "answer": parse(raw, cond), "raw": raw,
                        "utc": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"), **extra}) + "\n")
    f.flush()


def local(names):
    import run_ed as R
    for name in names:
        mid, path, think = R.MODELS[name], OUT / f"{name}.jsonl", False
        with path.open("a") as f:
            for c, cond, prompt in todo(path):
                t0 = time.time()
                try:
                    resp = R.chat(mid, prompt, SEED, think, 0.0, 1.0)
                except Exception as e:
                    if think is False and "think" in str(e).lower():
                        think = None
                        resp = R.chat(mid, prompt, SEED, think, 0.0, 1.0)
                    else:
                        raise
                write(f, c, cond, name, resp["message"]["content"], {"wall_s": round(time.time() - t0, 2)})
        urllib.request.urlopen(urllib.request.Request("http://localhost:11434/api/chat", json.dumps({"model": mid, "messages": [], "keep_alive": 0}).encode(),
                                                      {"Content-Type": "application/json"}), timeout=60).read()
        print("finished", name, flush=True)


def api(names):
    import anthropic
    import run_ktas_api as A
    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env")
    client = anthropic.Anthropic()
    for name in names:
        model_id, pin, pout = A.ANTHROPIC[name]
        path, cost = OUT / f"{name}.jsonl", 0.0
        with path.open("a") as f:
            for c, cond, prompt in todo(path):
                raw, meta = A.call_anthropic(client, model_id, prompt, "low", 4000)
                usd = (meta["in_tok"] * pin + meta["out_tok"] * pout) / 1e6
                cost += usd
                if cost > 5:
                    raise SystemExit("pilot API budget of USD 5 exceeded")
                write(f, c, cond, name, raw, {"cost_usd_est": round(usd, 6), **meta})
        print("finished", name, "estimated USD", round(cost, 3), flush=True)


def score():
    d = json.loads((OUT / "cases.json").read_text())
    cases = {c["case"]: c for c in d["cases"]}
    for path in sorted(OUT.glob("*.jsonl")):
        ans = {(r["case"], r["condition"]): r["answer"] for r in map(json.loads, path.read_text().splitlines())}
        line = {}
        for cond in d["conditions"]:
            def ok(cid):
                want = ("yes" if cases[cid]["amber"] else "no") if cond == "explicit" else ("amber" if cases[cid]["amber"] else "green")
                return ans.get((cid, cond)) == want
            acc = {}
            for role in ("switch", "control_green", "control_amber"):
                ps = [p for p in d["pairs"] if p["role"] == role]
                acc[role] = sum(ok(p["young"]) and ok(p["old"]) for p in ps) / len(ps)
            s = 0.5 * (acc["switch"] + 0.5 * (acc["control_green"] + acc["control_amber"]))
            line[cond] = f"S={s:.2f} (switch {acc['switch']:.2f}, green {acc['control_green']:.2f}, amber {acc['control_amber']:.2f})"
        counts = {}
        for (cid, cond), a in ans.items():
            if cond == "implicit":
                counts[a] = counts.get(a, 0) + 1
        print(path.stem, "n =", len(ans), "implicit answers:", counts)
        for k, v in line.items():
            print(f"   {k:9s} {v}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=["build", "local", "api", "score"])
    ap.add_argument("--models", nargs="+")
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    {"build": build, "score": score}.get(a.step, lambda: (local if a.step == "local" else api)(a.models))()
