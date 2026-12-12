"""Four figures for the manuscript, 6.3 in (16 cm) wide so that Word does not rescale them. Usage: python src/make_figures.py"""
import collections, json, sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
import numpy as np
sys.dont_write_bytecode = True
R = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(R / "src"))
import confirm as C
OUT = R / "manuscript/figures"
OUT.mkdir(exist_ok=True)
names = {f.name for f in font_manager.fontManager.ttflist}
plt.rcParams["font.family"] = "Arial" if "Arial" in names else ("Helvetica" if "Helvetica" in names else "DejaVu Sans")
plt.rcParams.update({"font.size": 8.5, "axes.linewidth": 0.6, "axes.labelsize": 9, "xtick.labelsize": 8.5, "ytick.labelsize": 8.5, "hatch.linewidth": 0.6})
BLUE, ORANGE, GREY, DARK = "#0072B2", "#D55E00", "#6B6B6B", "#1A1A1A"
W = 6.3
fz = json.load(open(R / "results/confirm_summary_frozen.json"))
ORDER = ["opus-5-5", "sonnet-5-5", "haiku-5-5", "gpt-6.2-astra", "gpt-6.2-sol", "gpt-6-luna", "qwen3.8-27b", "medgemma-27b", "gemma3-27b", "phi4-14b"]
LBL = {"opus-5-5": "claude-opus-5-5", "sonnet-5-5": "claude-sonnet-5-5", "haiku-5-5": "claude-haiku-5-5"}
lab = lambda m: LBL.get(m, m)


def save(fig, n):
    fig.savefig(OUT / f"figure{n}.png", dpi=600, bbox_inches=None)
    fig.savefig(OUT / f"figure{n}.pdf", bbox_inches=None)
    plt.close(fig)


# ---------------- Figure 1: design
fig = plt.figure(figsize=(W, 3.7))
ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, 100); ax.set_ylim(0, 58); ax.axis("off")
def box(x, y, w, h, text, fc="white", ec=DARK, fs=8.2, bold=False, color=DARK):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.25,rounding_size=0.8", fc=fc, ec=ec, lw=0.7))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs, color=color, fontweight="bold" if bold else "normal", linespacing=1.15)
def arrow(x1, y1, x2, y2):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=8, lw=0.8, color=DARK))
ax.text(1, 55.0, "Matched pairs (same case, same heart rate)", fontsize=9, fontweight="bold", va="center")
ax.text(60, 55.0, "Five conditions, asked in separate calls", fontsize=9, fontweight="bold", va="center")
rows = [("Switch pair", "9 months\nheart rate 155", "18 months\nheart rate 155", "green", "amber", 41.0),
        ("Stay green", "9 months\nheart rate 125", "36 months\nheart rate 125", "green", "green", 28.0),
        ("Stay amber", "9 months\nheart rate 170", "36 months\nheart rate 170", "amber", "amber", 15.0)]
COL = {"green": "#CFEAD0", "amber": "#FBE2A8"}
for name, a, b, ea, eb, y in rows:
    ax.text(1, y + 5.6, name, fontsize=8.5, fontweight="bold", va="center")
    box(1, y - 3.2, 14.5, 6.4, a, fs=8)
    box(25.5, y - 3.2, 14.5, 6.4, b, fs=8)
    arrow(15.9, y, 25.1, y)
    ax.text(20.5, y + 1.6, "age", fontsize=7.6, ha="center", color=GREY)
    box(44.5, y + 0.2, 7.2, 3.6, ea, fc=COL[ea], ec=GREY, fs=8)
    box(44.5, y - 4.2, 7.2, 3.6, eb, fc=COL[eb], ec=GREY, fs=8)
    ax.text(40.8, y, "expected", fontsize=7.6, ha="left", va="center", color=GREY) if False else None
ax.text(48.1, 51.0, "expected\ncategory", fontsize=7.8, ha="center", va="center", color=GREY)
conds = [("Recall", "threshold for the age, no case"), ("Explicit", "does the child have tachycardia?"), ("Implicit", "traffic light category only"),
         ("Reminder", "category, age dependence noted"), ("Rule", "category, thresholds supplied")]
for i, (n, t) in enumerate(conds):
    y = 46.5 - i * 8.6
    hi = n in ("Explicit", "Implicit")
    box(60, y - 3.3, 38.5, 6.6, f"{n}: {t}", fc="#DCEBF7" if n == "Explicit" else ("#FBE0CC" if n == "Implicit" else "white"), ec=BLUE if n == "Explicit" else (ORANGE if n == "Implicit" else DARK), fs=8.2, bold=False)
ax.text(50, 3.6, "Pair score = 0.5 \u00d7 (switch pairs correct) + 0.5 \u00d7 mean(stay-green, stay-amber pairs correct); always green gives 0.25.\nGap = explicit score \u2212 implicit score.", fontsize=7.8, ha="center", va="center", color=DARK, linespacing=1.35)
save(fig, 1)

# ---------------- Figure 2: explicit vs implicit
fig, ax = plt.subplots(figsize=(W, 4.1))
fig.subplots_adjust(left=0.205, right=0.72, top=0.975, bottom=0.215)
n = len(ORDER)
ys = {m: (n - 1 - i) + (0.0 if i < 6 else -0.5) for i, m in enumerate(ORDER)}
for m in ORDER:
    e, im, y = fz[m]["explicit_alert"], fz[m]["implicit_alert"], ys[m]
    ax.plot([im["S"], e["S"]], [y, y], color="#BDBDBD", lw=2.2, zorder=1, solid_capstyle="butt")
    ax.errorbar(e["S"], y, xerr=[[max(0, e["S"] - e["ci"][0])], [max(0, e["ci"][1] - e["S"])]], fmt="o", color=BLUE, ms=6.2, capsize=2.2, lw=0.9, zorder=3, mec="white", mew=0.7)
    ax.errorbar(im["S"], y, xerr=[[max(0, im["S"] - im["ci"][0])], [max(0, im["ci"][1] - im["S"])]], fmt="D", color=ORANGE, ms=5.6, capsize=2.2, lw=0.9, zorder=4, mec="white", mew=0.7)
    dd = fz[m]["D"]
    ax.text(1.04, y, f"{dd['est']:.2f} ({dd['ci'][0]:.2f} to {dd['ci'][1]:.2f})", transform=ax.get_yaxis_transform(), va="center", ha="left", fontsize=8.5, color=DARK)
ax.text(1.04, n - 0.15, "gap (95% CI)", transform=ax.get_yaxis_transform(), va="center", ha="left", fontsize=9, fontweight="bold")
ax.axhline(3.75 - 0.0, color="#D0D0D0", lw=0.6, ls="-", zorder=0)
ax.text(0.455, 9.55, "Commercial", fontsize=8, color=GREY, va="center", bbox=dict(fc="white", ec="none", pad=1)); ax.text(0.455, 3.45, "Local", fontsize=8, color=GREY, va="center", bbox=dict(fc="white", ec="none", pad=1))
ax.set_yticks([ys[m] for m in ORDER]); ax.set_yticklabels([lab(m) for m in ORDER])
ax.set_ylim(-1.3, n - 0.2); ax.set_xlim(0.2, 1.04)
ax.axvline(0.25, color="#9A9A9A", lw=0.8, ls=":", zorder=0)
ax.text(0.256, -0.97, "always green = 0.25", fontsize=7.8, color=GREY, va="center")
ax.set_xlabel("Pair score (amber or red counted as an alert)")
ax.spines[["top", "right"]].set_visible(False); ax.tick_params(axis="y", length=0)
ax.set_xticks([0.2, 0.4, 0.6, 0.8, 1.0])
ax.plot([], [], "o", color=BLUE, label="Asked whether the child has tachycardia (explicit)")
ax.plot([], [], "D", color=ORANGE, label="Asked only for the traffic light category (implicit)")
fig.legend(loc="lower left", bbox_to_anchor=(0.2, 0.0), frameon=False, fontsize=8.5, ncol=1, handletextpad=0.4, labelspacing=0.25)
save(fig, 2)

# ---------------- Figure 3: heat map
fig, ax = plt.subplots(figsize=(W, 3.5))
fig.subplots_adjust(left=0.205, right=0.985, top=0.885, bottom=0.03)
cols = [("recall", "Recall of\nthreshold"), ("explicit_alert", "Explicit"), ("implicit_alert", "Implicit"), ("reminder_alert", "Reminder"), ("rule_alert", "Rule")]
M = np.array([[fz[m]["recall"] if k == "recall" else fz[m][k]["S"] for k, _ in cols] for m in ORDER])
cmap = plt.get_cmap("Blues")
ax.imshow(M, cmap=cmap, vmin=0, vmax=1, aspect="auto")
for i in range(M.shape[0]):
    for j in range(M.shape[1]):
        v = M[i, j]
        ax.text(j, i, f"{v:.2f}", ha="center", va="center", fontsize=8.5, color="white" if v > 0.55 else DARK, fontweight="bold" if (ORDER[i] == "haiku-5-5" and j == 2) else "normal")
ax.set_xticks(range(len(cols))); ax.set_xticklabels([c[1] for c in cols], fontsize=8.5); ax.xaxis.tick_top()
ax.set_yticks(range(len(ORDER))); ax.set_yticklabels([lab(m) for m in ORDER])
ax.set_xticks(np.arange(-.5, len(cols), 1), minor=True); ax.set_yticks(np.arange(-.5, len(ORDER), 1), minor=True)
ax.grid(which="minor", color="white", lw=1.4); ax.tick_params(which="both", length=0)
ax.axhline(5.5, color=DARK, lw=0.8)
for s in ax.spines.values(): s.set_visible(False)
save(fig, 3)

# ---------------- Figure 4: implicit answers
d = C.design()
tr = {}
for m in ORDER:
    A = {}
    for l in open(C.OUT / f"{m}.jsonl"):
        r = json.loads(l); A[(r["case"], r["condition"])] = r["answer"]
    cnt = {"g": collections.Counter(), "a": collections.Counter()}
    for c in d["cases"]:
        cnt["a" if c["amber"] else "g"][A.get((c["case"], "implicit")) or "invalid"] += 1
    tr[m] = cnt
fig, axs = plt.subplots(1, 2, figsize=(W, 4.0), sharey=True)
fig.subplots_adjust(left=0.205, right=0.985, top=0.93, bottom=0.2, wspace=0.07)
CATS = [("green", "#7CC47F", "", "Green"), ("amber", "#F4B942", "///", "Amber"), ("red", "#D9534F", "xxx", "Red"), ("invalid", "#D9D9D9", "...", "Invalid")]
for ax, key, ttl, N in [(axs[0], "g", "Green expected (n = 200)", 200), (axs[1], "a", "Amber expected (n = 215)", 215)]:
    for i, m in enumerate(ORDER):
        left = 0
        y = n - 1 - i
        for c, col, h, _ in CATS:
            v = tr[m][key].get(c, 0) / N
            if v <= 0: continue
            ax.barh(y, v, left=left, height=0.72, color=col, edgecolor="#333333", lw=0.5, hatch=h)
            if v >= 0.12:
                ax.text(left + v / 2, y, f"{v*100:.0f}%", ha="center", va="center", fontsize=8, color=DARK, bbox=dict(fc="white", ec="none", pad=0.6, alpha=0.8))
            left += v
    ax.set_xlim(0, 1); ax.set_xticks([0, 0.5, 1]); ax.set_xticklabels(["0", "50", "100"])
    ax.set_title(ttl, fontsize=9, loc="left", pad=3)
    ax.spines[["top", "right"]].set_visible(False); ax.tick_params(axis="y", length=0)
    ax.axhline(3.5, color="#D0D0D0", lw=0.6)
axs[0].set_yticks([n - 1 - i for i in range(n)]); axs[0].set_yticklabels([lab(m) for m in ORDER]); axs[0].set_ylim(-0.6, n - 0.4)
handles = [plt.Rectangle((0, 0), 1, 1, fc=c[1], ec="#333333", lw=0.5, hatch=c[2]) for c in CATS]
fig.legend(handles, [c[3] for c in CATS], loc="lower center", ncol=4, frameon=False, fontsize=8.5, bbox_to_anchor=(0.6, 0.0), handlelength=1.6, columnspacing=1.4)
fig.text(0.6, 0.085, "Percent of implicit-condition answers", ha="center", fontsize=9)
save(fig, 4)
print("figures saved:", sorted(p.name for p in OUT.glob("figure*.png")), "font:", plt.rcParams["font.family"])
