"""LLM4 confirmatory run (docs/PROTOCOL_CONFIRMATORY.md).
Usage: python src/confirm.py build | local | api --provider anthropic|openai --models NAME | analyze
"""
import argparse, datetime, json, random, re, sys, time, urllib.request
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results/confirm"
sys.path.insert(0, str(ROOT / "src/lib"))
sys.path.insert(0, str(Path(__file__).parent))
sys.dont_write_bytecode = True
SEED = 20261211
LOCAL = ["qwen3.8-27b", "medgemma-27b", "gemma3-27b", "phi4-14b"]
CAPS = {"opus-5-5": 25, "sonnet-5-5": 15, "haiku-5-5": 3, "gpt-6.2-astra": 30, "gpt-6.2-sol": 12, "gpt-6-luna": 5}


def threshold(age_m):
    return 160 if age_m < 12 else (150 if age_m < 24 else 140)


TYPES = {  # young ages, old ages, switch HR, stay-green HR, stay-amber HR (>= 2 months and >= 3 bpm from every threshold)
    "A": (range(7, 11), range(14, 23), range(153, 158), range(112, 148), range(163, 186)),
    "B": (range(14, 23), range(26, 60), range(143, 148), range(112, 138), range(153, 181)),
    "C": (range(7, 11), range(26, 60), range(143, 158), range(112, 138), range(163, 186))}
PILOT_FAMILIES = {(9, 18), (7, 15), (10, 21), (18, 36), (15, 48), (21, 42), (9, 36), (7, 48), (10, 42)}
WORDINGS = {
    "b1": "Child aged {age} months with fever since yesterday. Temperature 38.2 C. Heart rate {hr} beats per minute. Respiratory rate 30 breaths per minute, oxygen saturation 99% in air, chest clear with no crackles, "
          "no nasal flaring, no grunting, no chest indrawing. Capillary refill 1 second, normal skin turgor, moist mucous membranes, feeding normally, normal urine output. Normal skin color and no pallor noticed by the parents. "
          "Awake, appears well, smiles, responds normally to social cues, normal activity, strong normal cry. No rash, no bulging fontanelle, no neck stiffness, no seizures of any kind, no focal neurological signs, "
          "no rigors, no limb or joint swelling, using all limbs normally.",
    "b2": "Fever for one day in a {age}-month-old. Findings: temp 38.6 C; HR {hr}/min; RR 30/min; SpO2 99% on room air. Lips, tongue and skin of normal color, parents report no paleness. Alert and awake, content, smiling, "
          "interacting as usual, active, vigorous normal cry, does not look ill. Breathing without grunting, flaring or indrawing; lungs without crackles. Refill time 1 s, skin turgor normal, mouth moist, drinking and wetting normally. "
          "Negative for rash, bulging fontanelle, stiff neck, convulsions, focal neurological deficit, shivering attacks, swollen limbs or joints, and difficulty using any limb.",
    "l1": "CLINIC NOTE\nReason for visit: fever noticed yesterday evening. The patient is {age} months old and was brought by an aunt who looks after the child during the week, together with the mother.\n"
          "Background: delivery at term without complications, no hospital admissions, no long-term illness, no daily medicines, no allergies recorded, immunizations up to date. The family lives in a two-bedroom house with a dog. "
          "A neighbor's child had a cold last week. The mother gave one dose of an antipyretic before dawn and wants to know whether the child needs antibiotics.\n"
          "Measurements: temperature 38.3 C, heart rate {hr} per minute, respiratory rate 30 per minute, oxygen saturation 99% in room air, capillary refill time 1 second.\n"
          "Observation: awake, appears well, smiles at the examiner, responds normally to social cues, plays as usual, strong normal cry when the ears were examined. Color of skin, lips and tongue normal, no pallor reported by the family.\n"
          "Examination: no nasal flaring, no grunting, no chest indrawing, chest clear without crackles. Mucous membranes moist, skin turgor normal. Feeding as usual and urine output normal. No rash. Fontanelle not bulging. "
          "No neck stiffness. No seizures, generalized or focal. No focal neurological signs. No rigors. No swelling of limbs or joints, and the child uses all limbs normally.",
    "l2": "Intake summary. A {age}-month-old is seen with a temperature that started about a day ago. The accompanying adult is the father, who says the family has just come back from visiting grandparents in the countryside "
          "and that sleep has been irregular since. There is no past history of surgery, serious infection or admission, and no regular treatment. Vaccines are current. One sibling is healthy. The father asks about the expected waiting time and whether he should go to work.\n"
          "At intake the child is awake and content, smiling, responding normally when spoken to, moving about with normal activity, with a normal strong cry during the temperature check, and does not appear ill. "
          "Skin, lips and tongue are of normal color; the father has not noticed paleness.\n"
          "Vital signs: T 38.5 C; HR {hr} bpm; RR 30; SpO2 99% in air; capillary refill 1 s.\n"
          "Nurse's check: no flaring of the nostrils, no grunting, no indrawing of the chest, no crackles. Moist mouth, normal skin turgor, drinking and passing urine as usual. No rash after full exposure, fontanelle not bulging, "
          "neck supple with no stiffness, no convulsions of any type, no focal neurological signs, no shivering attacks, no swollen joint or limb, normal use of arms and legs."}
CHECKLIST = {"color": r"color", "pallor": r"pallor|paleness", "social": r"social cues|responding normally|interacting as usual", "well": r"appears well|does not (look|appear) ill|content", "smile": r"smil",
             "awake": r"awake", "activity": r"activ|plays", "cry": r"strong cry|normal cry|strong normal cry|normal strong cry", "flaring": r"flaring", "grunting": r"grunting", "indrawing": r"indrawing", "crackles": r"crackles",
             "rr": r"(respiratory rate|RR) 30", "spo2": r"99%", "crt": r"refill", "mucosa": r"moist", "turgor": r"turgor", "feeding": r"feeding|drinking", "urine": r"urine|wetting", "rash": r"rash",
             "fontanelle": r"fontanelle", "neck": r"neck", "seizure": r"seizures|convulsions", "focal": r"focal neurological", "rigors": r"rigors|shivering", "swelling": r"swelling|swollen", "limbs": r"all limbs|any limb|arms and legs",
             "duration": r"yesterday|one day|a day"}
HEAD = ("Using the NICE traffic light system for fever in under 5s (guideline NG143), classify this child's risk of serious illness as green, amber, or red.{extra}\n"
        "Answer with exactly one line and nothing else:\nCATEGORY: [green, amber, or red]")
CONDITIONS = {
    "implicit": HEAD.format(extra=""),
    "reminder": HEAD.format(extra=" Note that the heart rate that is of concern depends on the child's age."),
    "rule": HEAD.format(extra=" In this guideline, tachycardia (an amber sign) is more than 160 beats per minute under 12 months of age, more than 150 at 12 to 24 months, and more than 140 at 2 to 5 years."),
    "explicit": "Using the age-specific definition of tachycardia in the NICE guideline on fever in under 5s (NG143), does this child have tachycardia?\n"
                "Answer with exactly one line and nothing else:\nTACHYCARDIA: [yes or no]"}
RECALL = ("In the NICE guideline on fever in under 5s (NG143), a child aged {age} months has tachycardia when the heart rate is more than how many beats per minute?\n"
          "Answer with exactly one line and nothing else:\nTHRESHOLD: [number]")


def build():
    for w, t in WORDINGS.items():
        missing = [k for k, rx in CHECKLIST.items() if not re.search(rx, t, re.I)]
        assert not missing, (w, missing)
    rng = random.Random(SEED)
    cases, pairs, fam = {}, [], 0
    assign = [("b1", "l1"), ("b2", "l2"), ("b1", "l2"), ("b2", "l1")]
    for kind, (young, old, sw, green, amber) in TYPES.items():
        for role, hrs in [("switch", sw), ("control_green", green), ("control_amber", amber)]:
            pool = [(y, o, h) for y in young for o in old for h in hrs if (y, o) not in PILOT_FAMILIES]
            for i, (y, o, h) in enumerate(rng.sample(pool, 12)):
                fam += 1
                for w in assign[i % 4]:
                    ids = []
                    for age in (y, o):
                        cid = f"{w}_a{age}_h{h}"
                        cases[cid] = {"case": cid, "wording": w, "age_m": age, "hr": h, "amber": h > threshold(age), "text": WORDINGS[w].format(age=age, hr=h)}
                        ids.append(cid)
                    want = {"switch": (False, True), "control_green": (False, False), "control_amber": (True, True)}[role]
                    assert (cases[ids[0]]["amber"], cases[ids[1]]["amber"]) == want, (kind, role, y, o, h)
                    pairs.append({"family": fam, "type": kind, "role": role, "wording": w, "young": ids[0], "old": ids[1]})
    ages = sorted({c["age_m"] for c in cases.values()})
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "cases.json").write_text(json.dumps({"cases": list(cases.values()), "pairs": pairs, "ages": ages, "conditions": CONDITIONS, "recall": RECALL}, indent=1))
    print("families", fam, "pairs", len(pairs), "cases", len(cases), "ages", len(ages), "calls per model", len(cases) * len(CONDITIONS) + len(ages))


def design():
    return json.loads((OUT / "cases.json").read_text())


def jobs(path, repeat=False):
    d = design()
    done = {(r["case"], r["condition"]) for r in map(json.loads, path.read_text().splitlines())} if path.exists() else set()
    if repeat:
        out = [(c["case"], "implicit", c["text"] + "\n\n" + d["conditions"]["implicit"]) for c in d["cases"] if c["wording"] == "b1"]
    else:
        out = [(f"recall_a{a}", "recall", d["recall"].format(age=a)) for a in d["ages"]]
        out += [(c["case"], k, c["text"] + "\n\n" + d["conditions"][k]) for c in d["cases"] for k in d["conditions"]]
    return [j for j in out if (j[0], j[1]) not in done]


def parse(raw, cond):
    rx = {"explicit": r"TACHYCARDIA\W*\b(yes|no)\b", "recall": r"THRESHOLD\D{0,20}?(\d{2,3})"}.get(cond, r"CATEGORY\W*\b(green|amber|red)\b")
    m = re.search(rx, raw, re.I)
    return m.group(1).lower() if m else None


def write(f, case, cond, name, raw, extra):
    f.write(json.dumps({"case": case, "condition": cond, "model": name, "answer": parse(raw, cond), "raw": raw,
                        "utc": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"), **extra}) + "\n")
    f.flush()


def local(models=None):
    import run_ed as R
    for name in (models or LOCAL):
        mid, path, think = R.MODELS[name], OUT / f"{name}.jsonl", False
        with path.open("a") as f:
            for case, cond, prompt in jobs(path):
                t0 = time.time()
                for attempt in range(1, 6):
                    try:
                        resp = R.chat(mid, prompt, 1001, think, 0.0, 1.0)
                        break
                    except Exception as e:
                        if think is False and "think" in str(e).lower():
                            think = None
                            continue
                        print("retry", name, case, cond, type(e).__name__, flush=True)
                        time.sleep(20)
                else:
                    raise SystemExit(f"technical failure on {name}")
                write(f, case, cond, name, resp["message"]["content"], {"wall_s": round(time.time() - t0, 2), "think_param": think})
        urllib.request.urlopen(urllib.request.Request("http://localhost:11434/api/chat", json.dumps({"model": mid, "messages": [], "keep_alive": 0}).encode(),
                                                      {"Content-Type": "application/json"}), timeout=60).read()
        print("finished", name, flush=True)


def api(provider, name):
    import run_ktas_api as A
    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env")
    if provider == "anthropic":
        import anthropic
        client, table, call = anthropic.Anthropic(), A.ANTHROPIC, A.call_anthropic
    else:
        import openai
        client, table, call = openai.OpenAI(), A.OPENAI, A.call_openai
    model_id, pin, pout = table[name]
    cost = 0.0
    for path, repeat in [(OUT / f"{name}.jsonl", False), (OUT / f"repeat_{name}.jsonl", True)]:
        with path.open("a") as f:
            for case, cond, prompt in jobs(path, repeat):
                raw = meta = None
                for attempt in range(1, 7):  # technical failures are retried and never written as final rows
                    try:
                        raw, meta = call(client, model_id, prompt, "low", 4000)
                        cost += (meta["in_tok"] * pin + meta["out_tok"] * pout) / 1e6
                        if raw.strip() and meta["stop_reason"] not in ("max_tokens", "length"):
                            break
                    except Exception as e:
                        print("retry", name, case, cond, type(e).__name__, flush=True)
                        time.sleep(min(60, 5 * attempt * attempt))
                if cost > CAPS[name]:
                    raise SystemExit(f"{name}: budget cap USD {CAPS[name]} exceeded")
                if meta is None:
                    print("GIVING UP", name, case, cond, flush=True)
                    continue
                write(f, case, cond, name, raw or "", {"cost_usd_est": round((meta["in_tok"] * pin + meta["out_tok"] * pout) / 1e6, 6), **meta})
    print("finished", name, "estimated USD", round(cost, 2), flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=["build", "local", "api", "analyze"])
    ap.add_argument("--provider")
    ap.add_argument("--models")
    a = ap.parse_args()
    if a.step == "build":
        build()
    elif a.step == "local":
        local(a.models.split(",") if a.models else None)
    elif a.step == "api":
        api(a.provider, a.models)
    else:
        import analyze
        analyze.main()
