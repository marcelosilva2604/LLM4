"""Run Anthropic and OpenAI API models on the KTAS cohort (public CC-BY data only; never MIMIC text).

Same prompt as run_ktas.py (render), same parsing. Differences from the local runs, all to be declared:
no token probabilities (the API returns no logprobs), so only the verbalized scores S1/S2 are available;
temperature cannot be set on these models (default sampling); thinking cannot be switched off, so the effort level
is fixed (default "low") and recorded. Each row stores the exact model id returned, UTC time, token usage and an
estimated cost. Resumable. Keys come from .env (python-dotenv); they are never printed or logged.
Usage: python src/run_ktas_api.py --provider anthropic --role dev|test --models haiku-5-5 ... --tag pilot [--first 60]
"""
import argparse, hashlib, json, os, sys, time, datetime
from pathlib import Path
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import run_ed as R
import run_ktas as K

ROOT = R.ROOT
OUT = ROOT / "results/ktas_api"
# price per million tokens (input, output), from the claude-api skill table cached 2026-11-03; verify on the invoice
ANTHROPIC = {"fable-5-2": ("claude-fable-5-2", 8.0, 40.0), "opus-5-5": ("claude-opus-5-5", 4.0, 20.0),
             "sonnet-5-5": ("claude-sonnet-5-5", 2.0, 10.0), "haiku-5-5": ("claude-haiku-5-5", 0.10, 0.50)}


# OpenAI price per million tokens (input, output) from the OpenAI pricing page read 2026-11-26; luna price not found (0 = unknown)
OPENAI = {"gpt-6.2-astra": ("gpt-6.2-astra", 8.0, 40.0), "gpt-6.2-sol": ("gpt-6.2-sol", 2.0, 10.0), "gpt-6-luna": ("gpt-6-luna", 0.0, 0.0)}


def call_openai(client, model_id, prompt, effort, max_tokens):
    resp = client.chat.completions.create(model=model_id, max_completion_tokens=max_tokens, reasoning_effort=effort,
                                          messages=[{"role": "user", "content": prompt}])
    u = resp.usage
    return resp.choices[0].message.content or "", {"model_returned": resp.model, "stop_reason": resp.choices[0].finish_reason,
                                                   "in_tok": u.prompt_tokens, "out_tok": u.completion_tokens}


def call_anthropic(client, model_id, prompt, effort, max_tokens):
    resp = client.messages.create(model=model_id, max_tokens=max_tokens, output_config={"effort": effort},
                                  messages=[{"role": "user", "content": prompt}])
    text = "".join(b.text for b in resp.content if b.type == "text")
    u = resp.usage
    return text, {"model_returned": resp.model, "stop_reason": resp.stop_reason, "in_tok": u.input_tokens, "out_tok": u.output_tokens}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--provider", choices=["anthropic", "openai"], required=True)
    ap.add_argument("--role", choices=["dev", "test"], required=True)
    ap.add_argument("--models", nargs="+", required=True)
    ap.add_argument("--effort", default="low")
    ap.add_argument("--max-tokens", type=int, default=4000)
    ap.add_argument("--first", type=int, default=0)
    ap.add_argument("--tag", required=True)
    a = ap.parse_args()
    if a.role == "test" and not (ROOT / "docs/FREEZE_KTAS.json").exists():
        raise SystemExit("Refusing to run the locked KTAS test before the freeze.")
    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env")
    if a.provider == "anthropic":
        import anthropic
        client, table, call = anthropic.Anthropic(), ANTHROPIC, call_anthropic
    else:
        import openai
        client, table, call = openai.OpenAI(), OPENAI, call_openai
    df = pd.read_parquet(ROOT / "data/processed/ktas/cohort_ktas.parquet")
    df = df[df.role == a.role].sort_values("case_id")
    if a.first:
        df = df.head(a.first)
    OUT.mkdir(parents=True, exist_ok=True)
    import re
    R.RE["ESI"] = re.compile(r"^\s*\*{0,2}KTAS\*{0,2}\s*:\s*\*{0,2}\s*(\d{1,3})", re.I | re.M)
    for name in a.models:
        model_id, pin, pout = table[name]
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
        with path.open("a") as f:
            for _, r in df.iterrows():
                if int(r.case_id) in done:
                    continue
                prompt = K.render(r); t0 = time.time()
                try:
                    raw, meta = call(client, model_id, prompt, a.effort, a.max_tokens)
                except Exception as e:  # keep the error class only; never log request headers
                    raw, meta = "", {"model_returned": None, "stop_reason": f"error:{type(e).__name__}", "in_tok": 0, "out_tok": 0}
                p, ok = R.parse(raw)
                f.write(json.dumps({"case_id": int(r.case_id), "model": name, "provider": a.provider, "model_id": model_id, "run": 1, "label": int(r.label),
                                    "esi": p["ESI"], "s1": p["S1"], "s2": p["S2"], "valid": ok, "raw": raw, "effort": a.effort,
                                    "prompt_sha": hashlib.sha256(prompt.encode()).hexdigest()[:16],
                                    "utc": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
                                    "wall_s": round(time.time() - t0, 2), "cost_usd_est": round((meta["in_tok"] * pin + meta["out_tok"] * pout) / 1e6, 6), **meta}) + "\n")
                f.flush()
        print("finished", name, flush=True)


if __name__ == "__main__":
    main()
