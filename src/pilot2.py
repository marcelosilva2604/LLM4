"""LLM4 pilot round 2 (docs/PROTOCOL.md, amendment 1). Usage: python src/pilot2.py build | short | long | local | score"""
import argparse, json, re, sys, time, urllib.request
import pilot as P

LONG_OUT, R_OUT = P.ROOT / "results/pilot_long", P.ROOT / "results/pilot_reason"
LONG = {
    "n1": ("TRIAGE NOTE. Presenting complaint: fever since yesterday. Patient: {age}-old child brought by the mother and grandmother.\n"
           "History of present illness: the family noticed the child felt warm yesterday afternoon and measured a raised temperature at home. They gave one dose of paracetamol last night. "
           "There has been no vomiting or diarrhea, no cough worth mentioning according to the mother, and no known contact with anyone seriously ill. The child attends day care three times a week, where colds have been going around.\n"
           "Past history: born at term, no neonatal admission, no chronic disease, no previous hospital stay, no regular medication, no known allergies. Vaccinations up to date for age.\n"
           "Social history: lives with both parents and an older sibling in an apartment, no smokers at home, one pet cat. No recent travel.\n"
           "Observations: temperature 38.4 C (axillary), heart rate {hr}/min, respiratory rate 30/min, SpO2 99% on room air, capillary refill 1 s.\n"
           "Examination: alert, smiling, responds normally to social cues, strong normal cry when examined and easily consoled. Skin color normal, no rash. Mucous membranes moist. "
           "Feeding and urine output as usual. Neck supple. No joint or limb swelling, using all limbs normally. No rigors, no seizure activity.\n"
           "Nursing remarks: mother is worried because the grandmother says fever should not be left overnight. Family would like to know whether they can go home."),
    "n2": ("Emergency department intake. The father reports that his child, aged {age}, has had a temperature for one day. He says the night was a bit restless but this morning the child is back to the usual self, "
           "playing with a toy in the waiting room, smiling and interacting normally, with a vigorous normal cry only when the thermometer was placed. Drinking well, usual number of wet diapers or toilet visits. "
           "He mentions that the family recently moved house and that the child has been sleeping in a new room. There is no history of serious illness, surgery, or admission. Immunizations are current. "
           "No medicines apart from a single dose of an antipyretic more than six hours ago. Allergies: none known. A cousin visited last week with a runny nose.\n"
           "Vital signs at intake: T 38.4 C, HR {hr} bpm, RR 30, saturation 99% in air, capillary refill time 1 second. Weight recorded in the chart.\n"
           "Brief exam by the intake nurse: pink, well perfused skin, moist mouth, no rash anywhere after full exposure, no neck stiffness, no swollen joints, moves arms and legs normally, no shivering attacks, no convulsions. "
           "The father asks how long the wait will be and whether a blood test is needed.")}


def build():
    base = json.loads((P.OUT / "cases.json").read_text())
    m = {"w1": "n1", "w2": "n2"}
    cases = []
    for c in base["cases"]:
        w = m[c["wording"]]
        at = P.age_text(c["age_m"])
        age = at if w == "n1" else at.replace("-month", " months").replace("-year", " years")
        cases.append({**c, "wording": w, "text": LONG[w].format(age=age, hr=c["hr"])})
    LONG_OUT.mkdir(parents=True, exist_ok=True)
    (LONG_OUT / "cases.json").write_text(json.dumps({**base, "cases": cases}, indent=1))  # case ids kept so the same pairs are scored
    print(len(cases), "long cases;", cases[0]["text"][:200])


def local():
    import run_ed as R
    R_OUT.mkdir(parents=True, exist_ok=True)
    base = json.loads((P.OUT / "cases.json").read_text())
    (R_OUT / "cases.json").write_text(json.dumps(base, indent=1))
    for name in ["qwen3.8-27b", "medgemma-27b", "gemma3-27b", "phi4-14b"]:
        mid, path = R.MODELS[name], R_OUT / f"{name}.jsonl"
        done = {(r["case"], r["condition"]) for r in map(json.loads, path.read_text().splitlines())} if path.exists() else set()
        with path.open("a") as f:
            for c in base["cases"]:
                for cond in ["implicit", "rule", "explicit"]:
                    if (c["case"], cond) in done:
                        continue
                    key = "TACHYCARDIA" if cond == "explicit" else "CATEGORY"
                    q = base["conditions"][cond].replace("Answer with exactly one line and nothing else:", "Reason briefly (at most 120 words), then finish with one last line in this form:")
                    body = {"model": mid, "messages": [{"role": "user", "content": c["text"] + "\n\n" + q}], "stream": False, "keep_alive": "10m",
                            "options": {"temperature": 0.0, "seed": P.SEED, "num_ctx": 4096, "num_predict": 600}}
                    if name == "qwen3.8-27b":
                        body["think"] = False
                    t0 = time.time()
                    resp = json.load(urllib.request.urlopen(urllib.request.Request("http://localhost:11434/api/chat", json.dumps(body).encode(), {"Content-Type": "application/json"}), timeout=900))
                    raw = resp["message"]["content"]
                    found = re.findall(key + (r"\W*\b(yes|no)\b" if cond == "explicit" else r"\W*\b(green|amber|red)\b"), raw, re.I)
                    f.write(json.dumps({"case": c["case"], "condition": cond, "model": name, "answer": found[-1].lower() if found else None, "raw": raw, "wall_s": round(time.time() - t0, 2)}) + "\n")
                    f.flush()
        urllib.request.urlopen(urllib.request.Request("http://localhost:11434/api/chat", json.dumps({"model": mid, "messages": [], "keep_alive": 0}).encode(), {"Content-Type": "application/json"}), timeout=60).read()
        print("finished", name, flush=True)


def score():
    for d in [P.OUT, LONG_OUT, R_OUT]:
        print("=====", d.name)
        keep, P.OUT = P.OUT, d
        P.score()
        P.OUT = keep


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("step", choices=["build", "short", "long", "local", "score"])
    s = a.parse_args().step
    if s == "short":
        P.api(["sonnet-5-5", "haiku-5-5"])
    elif s == "long":
        P.OUT = LONG_OUT
        P.api(["opus-5-5", "sonnet-5-5", "haiku-5-5"])
    else:
        {"build": build, "local": local, "score": score}[s]()
