"""Figure 1: explicit versus implicit S per model, with 95% bootstrap CIs (frozen analysis)."""
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
R = Path(__file__).resolve().parents[1]
f = json.load(open(R / "results/confirm_summary_frozen.json"))
order = [m for m in ["opus-5-5", "sonnet-5-5", "haiku-5-5", "gpt-6.2-astra", "gpt-6.2-sol", "gpt-6-luna", "qwen3.8-27b", "medgemma-27b", "gemma3-27b", "phi4-14b"] if m in f]
names = {"opus-5-5": "claude-opus-5-5", "sonnet-5-5": "claude-sonnet-5-5", "haiku-5-5": "claude-haiku-5-5"}
BLUE, ORANGE, GREY = "#0072B2", "#D55E00", "#595959"
fig, ax = plt.subplots(figsize=(7.2, 0.46 * len(order) + 1.4), dpi=300)
for i, m in enumerate(order):
    y = len(order) - 1 - i
    e, im = f[m]["explicit_alert"], f[m]["implicit_alert"]
    ax.plot([im["S"], e["S"]], [y, y], color="#BBBBBB", lw=2, zorder=1)
    ax.errorbar(e["S"], y, xerr=[[e["S"] - e["ci"][0]], [e["ci"][1] - e["S"]]], fmt="o", color=BLUE, ms=6, capsize=2, lw=1, zorder=3, mec="white", mew=0.8)
    ax.errorbar(im["S"], y, xerr=[[im["S"] - im["ci"][0]], [im["ci"][1] - im["S"]]], fmt="D", color=ORANGE, ms=5.5, capsize=2, lw=1, zorder=3, mec="white", mew=0.8)
    d = f[m]["D"]
    lab = f"D {d['est']:.2f}" + ("" if e["ci"][0] >= 0.80 else " (explicit S below 0.80)")
    ax.text(1.045, y, lab, va="center", fontsize=7.5, color=GREY)
ax.set_yticks(range(len(order)))
ax.set_yticklabels([names.get(m, m) for m in reversed(order)], fontsize=8.5)
ax.set_xlim(0.2, 1.03)
ax.set_xlabel("Pair score S (amber or red counted as alert)", fontsize=9)
ax.axvline(0.25, color="#999999", lw=0.8, ls=":")
ax.text(0.253, len(order) - 0.45, "always green = 0.25", fontsize=7, color=GREY, va="bottom")
ax.spines[["top", "right"]].set_visible(False)
ax.tick_params(axis="x", labelsize=8)
ax.plot([], [], "o", color=BLUE, label="Asked whether the child has tachycardia (explicit)")
ax.plot([], [], "D", color=ORANGE, label="Asked only for the traffic light category (implicit)")
ax.legend(loc="upper center", bbox_to_anchor=(0.45, -0.16), frameon=False, fontsize=8, ncol=1)
fig.savefig(R / "manuscript/figures/figure1.png", bbox_inches="tight")
fig.savefig(R / "manuscript/figures/figure1.pdf", bbox_inches="tight")
print("saved", len(order), "models")
