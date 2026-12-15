"""Draws Figures 2 and 3 from the values reported in Tables 1 and 3 (no model or data download needed).

  python paper/make_extra_figures.py
"""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

BLUE, YELLOW, RED, GREEN = "#1f5fbf", "#e3a800", "#d62728", "#5fa65a"
OUT = Path(__file__).resolve().parent / "figures"
plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False})

# Table 1: (budget, policy) -> (cost, AUC, lo, hi)
RULES = {("5.4", "Fixed"): (3.86, 0.863, 0.853, 0.874), ("5.4", "Random"): (4.03, 0.864, 0.853, 0.874),
         ("5.4", "Adaptive"): (3.83, 0.863, 0.853, 0.874), ("4.0", "Fixed"): (2.77, 0.858, 0.848, 0.868),
         ("4.0", "Random"): (3.02, 0.861, 0.850, 0.871), ("4.0", "Adaptive"): (2.97, 0.861, 0.851, 0.871),
         ("3.0", "Fixed"): (1.90, 0.857, 0.845, 0.867), ("3.0", "Random"): (2.10, 0.832, 0.819, 0.843),
         ("3.0", "Adaptive"): (1.94, 0.856, 0.844, 0.865)}
# Table 3: model -> (balanced accuracy default, reversed, delta lo, delta hi)
ORDER = {"llama3.1:8b": (0.792, 0.707), "qwen2.5:7b": (0.701, 0.787), "qwen2.5:3b": (0.707, 0.695),
         "mistral:7b": (0.701, 0.704)}


def cost_auc():
    fig, ax = plt.subplots(figsize=(6.4, 3.6), dpi=200)
    mk = {"Fixed": "s", "Random": "^", "Adaptive": "o"}
    col = {"5.4": BLUE, "4.0": GREEN, "3.0": YELLOW}
    for (b, p), (c, a, lo, hi) in RULES.items():
        ax.errorbar(c, a, yerr=[[a - lo], [hi - a]], fmt=mk[p], color=col[b], ms=6, capsize=2, lw=0.8)
    ax.errorbar(1.0, 0.805, yerr=[[0.012], [0.012]], fmt="D", color=RED, ms=6, capsize=2, lw=0.8)
    ax.errorbar(5.4, 0.867, yerr=[[0.010], [0.010]], fmt="D", color=RED, ms=6, capsize=2, lw=0.8)
    ax.annotate("signal only", (1.0, 0.805), xytext=(8, -3), textcoords="offset points", fontsize=8)
    ax.annotate("full information", (5.4, 0.867), xytext=(-20, 9), textcoords="offset points", fontsize=8)
    for b, c in col.items():
        ax.plot([], [], "o", color=c, label=f"budget {b}")
    for p, m in mk.items():
        ax.plot([], [], m, color="black", mfc="none", label=p.lower())
    ax.set_xlabel("mean acquisition cost (normalised, maximum 5.4)")
    ax.set_ylabel("ROC AUC [95% CI]")
    ax.set_xlim(0.6, 5.9); ax.grid(alpha=0.3)
    ax.legend(ncol=2, fontsize=7.5, frameon=False, loc="lower right")
    fig.tight_layout(); fig.savefig(OUT / "fig_cost_auc_rules.png"); fig.savefig(OUT / "fig_cost_auc_rules.pdf")


def order_test():
    fig, ax = plt.subplots(figsize=(6.4, 2.9), dpi=200)
    for i, (m, (d, r)) in enumerate(ORDER.items()):
        ax.plot([d, r], [i, i], color="0.6", lw=1.5, zorder=1)
        ax.scatter(d, i, color=BLUE, s=45, zorder=2, label="default order" if i == 0 else None)
        ax.scatter(r, i, color=RED, s=45, zorder=2, label="reversed order" if i == 0 else None)
    ax.axvline(0.789, color=GREEN, ls="--", lw=1.2, label="adaptive rule (0.789)")
    ax.set_yticks(range(len(ORDER)), list(ORDER)); ax.invert_yaxis()
    ax.set_xlabel("balanced accuracy, budget 3.0 (300 KOIs)")
    ax.set_xlim(0.68, 0.81); ax.grid(axis="x", alpha=0.3)
    ax.legend(fontsize=7.5, frameon=False, ncol=3, loc="lower center", bbox_to_anchor=(0.5, 1.0))
    fig.tight_layout(); fig.savefig(OUT / "fig_order_test.png"); fig.savefig(OUT / "fig_order_test.pdf")


if __name__ == "__main__":
    cost_auc(); order_test(); print("wrote figures")
