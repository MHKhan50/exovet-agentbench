"""Budget sweep of the LLM agents (v0.3.0): compact the run folders and compute every number in the paper.

Two steps:

    # 1. Copy the parts of full run folders that the analysis needs (agent rows only, plus one copy of the
    #    rule-policy predictions per budget, which are identical across runs at the same budget).
    python scripts/budget_sweep.py compact --runs /path/to/reports --out reports/budget-sweep

    # 2. Compute the tables and the figure from the compact folder. If reports/order-ablation exists (the same
    #    runs at budget 3.0 with the evidence groups listed in reverse order), it is compared with the default order.
    python scripts/budget_sweep.py analyse --sweep reports/budget-sweep --figures paper/figures

All comparisons are on the same 300 fold-1 KOIs the agents saw, paired, with 95% percentile intervals from
1,000 bootstrap resamples of host stars (kepid), seed 17.
"""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import balanced_accuracy_score, roc_auc_score

BUDGETS = ("2.0", "3.0", "4.0", "5.4")
MODELS = {"qwen2-5-3b": "qwen2.5:3b", "llama3-1-8b": "llama3.1:8b", "mistral-7b": "mistral:7b",
          "qwen2-5-7b": "qwen2.5:7b"}
RULES = ("signal_only", "fixed", "random", "adaptive", "full_information")
GROUPS = ("transit_geometry", "fit_quality", "stellar_context")
AGENT_STOP = "agent elected to stop"
COLOURS = {"qwen2.5:3b": "#E3A800", "llama3.1:8b": "#1F4E9C", "mistral:7b": "#C8102E", "qwen2.5:7b": "#5FA65A"}
N_BOOT, SEED = 1000, 17


# ---------------------------------------------------------------- compact
def compact(runs: Path, out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    for b in BUDGETS:
        if not list(runs.glob(f"agent-*-costaware-b{b}")):
            continue
        first = sorted(runs.glob(f"agent-*-costaware-b{b}"))[0]
        rules = pd.read_csv(first / "predictions.csv")
        rules = rules[rules.policy != "ollama"]
        for other in sorted(runs.glob(f"agent-*-costaware-b{b}"))[1:]:
            x = pd.read_csv(other / "predictions.csv")
            x = x[x.policy != "ollama"]
            if not x.reset_index(drop=True).equals(rules.reset_index(drop=True)):
                raise SystemExit(f"rule-policy predictions differ between runs at budget {b}: {other.name}")
        rules.to_csv(out / f"rule_policies_b{b}.csv.gz", index=False)
    for run in sorted(runs.glob("agent-*")):
        dst = out / "agents" / run.name
        dst.mkdir(parents=True, exist_ok=True)
        p = pd.read_csv(run / "predictions.csv")
        p[p.policy == "ollama"].to_csv(dst / "agent_predictions.csv", index=False)
        with open(run / "acquisition_traces.jsonl") as src, open(dst / "agent_traces.jsonl", "w") as f:
            for line in src:
                if json.loads(line)["policy"] == "ollama":
                    f.write(line)
        for name in ("metrics.csv", "run_metadata.json", "summary.md"):
            shutil.copy(run / name, dst / name)
    print("compact folder:", out)


# ---------------------------------------------------------------- analyse
def scores(frame: pd.DataFrame) -> dict:
    y, yhat, p = frame.target.to_numpy(), frame.prediction.to_numpy(), frame.probability_candidate.to_numpy()
    return {"accuracy": float((y == yhat).mean()), "balanced_accuracy": float(balanced_accuracy_score(y, yhat)),
            "roc_auc": float(roc_auc_score(y, p)), "cost": float(frame.acquisition_cost.mean())}


def paired(a: pd.DataFrame, b: pd.DataFrame, rng: np.random.Generator) -> dict:
    """a minus b on the same KOIs; bootstrap over host stars."""
    a = a.set_index("sample_id").sort_index()
    b = b.set_index("sample_id").loc[a.index]
    stars = a.kepid.to_numpy()
    uniq = np.unique(stars)
    rows = {s: np.flatnonzero(stars == s) for s in uniq}
    point = {k: scores(a.reset_index())[k] - scores(b.reset_index())[k] for k in ("accuracy", "balanced_accuracy",
                                                                                  "roc_auc", "cost")}
    boot = {k: [] for k in point}
    for _ in range(N_BOOT):
        idx = np.concatenate([rows[s] for s in rng.choice(uniq, len(uniq))])
        sa, sb = a.iloc[idx].reset_index(), b.iloc[idx].reset_index()
        if sa.target.nunique() < 2:
            continue
        x, y = scores(sa), scores(sb)
        for k in point:
            boot[k].append(x[k] - y[k])
    out = {}
    for k, v in point.items():
        lo, hi = np.percentile(boot[k], [2.5, 97.5])
        out.update({f"d_{k}": v, f"d_{k}_lo": lo, f"d_{k}_hi": hi})
    return out


def behaviour(trace_file: Path) -> dict:
    eps = [json.loads(l) for l in open(trace_file)]
    own_stop = guard = 0
    second = {g: 0 for g in GROUPS}
    for e in eps:
        acts = e["trace"]
        bought = [s["group"] for s in acts if s["action"] == "acquire"]
        if len(bought) > 1:
            second[bought[1]] += 1
        guard += any(s["action"] == "budget_guard" for s in acts)
        own_stop += any(s["action"] == "stop" and s.get("reason") == AGENT_STOP for s in acts)
    n = len(eps)
    return {"episodes": n, "agent_stopped_itself": own_stop, "budget_guard_episodes": guard,
            **{f"second_group_{g}": second[g] for g in GROUPS}}


def analyse(sweep: Path, figures: Path) -> None:
    rng = np.random.default_rng(SEED)
    rows, rule_rows = [], []
    for b in BUDGETS:
        rules = pd.read_csv(sweep / f"rule_policies_b{b}.csv.gz")
        for pol in RULES:
            rule_rows.append({"budget": float(b), "policy": pol, "n": int((rules.policy == pol).sum()),
                              **scores(rules[rules.policy == pol])})
        for prompt in ("costaware", "neutral"):
            for key, name in MODELS.items():
                d = sweep / "agents" / f"agent-{key}-{prompt}-b{b}"
                if not d.exists():
                    continue
                agent = pd.read_csv(d / "agent_predictions.csv")
                ids = set(agent.sample_id)
                same = rules[rules.sample_id.isin(ids)]
                ad, full, fixed = (same[same.policy == p] for p in ("adaptive", "full_information", "fixed"))
                if len(ad) != len(agent):
                    raise SystemExit(f"{d.name}: {len(agent)} agent rows but {len(ad)} adaptive rows")
                row = {"budget": float(b), "prompt": prompt, "model": name, "n": len(agent), **scores(agent),
                       "adaptive_accuracy": scores(ad)["accuracy"],
                       "adaptive_balanced_accuracy": scores(ad)["balanced_accuracy"],
                       "adaptive_roc_auc": scores(ad)["roc_auc"], "adaptive_cost": scores(ad)["cost"],
                       "fixed_cost": scores(fixed)["cost"], "full_balanced_accuracy": scores(full)["balanced_accuracy"],
                       **paired(agent, ad, rng), **behaviour(d / "agent_traces.jsonl")}
                rows.append(row)
    res = pd.DataFrame(rows)
    out = sweep / "results"
    out.mkdir(exist_ok=True)
    res.round(4).to_csv(out / "agents_vs_adaptive.csv", index=False)
    pd.DataFrame(rule_rows).round(4).to_csv(out / "rule_policies_by_budget.csv", index=False)
    show = res[["budget", "prompt", "model", "accuracy", "balanced_accuracy", "roc_auc", "cost", "adaptive_accuracy",
                "adaptive_balanced_accuracy", "adaptive_cost", "d_accuracy", "d_accuracy_lo", "d_accuracy_hi",
                "d_balanced_accuracy", "d_balanced_accuracy_lo", "d_balanced_accuracy_hi", "agent_stopped_itself",
                "budget_guard_episodes", "second_group_transit_geometry", "second_group_fit_quality",
                "second_group_stellar_context"]]
    print(show.round(3).to_string(index=False))
    figure(res, figures)
    rule_intervals(sweep, out, rng)
    ablation = sweep.parent / "order-ablation"
    if ablation.exists():
        order_ablation(sweep, ablation, out, rng)


def rule_intervals(sweep: Path, out: Path, rng: np.random.Generator) -> None:
    """Rule policies on all KOIs: ROC AUC and its paired difference to full information, host-star bootstrap."""
    rows = []
    for b in BUDGETS:
        r = pd.read_csv(sweep / f"rule_policies_b{b}.csv.gz")
        full = r[r.policy == "full_information"].set_index("sample_id").sort_index()
        stars = full.kepid.to_numpy()
        uniq = np.unique(stars)
        where = {s: np.flatnonzero(stars == s) for s in uniq}
        draws = [np.concatenate([where[s] for s in rng.choice(uniq, len(uniq))]) for _ in range(N_BOOT)]
        y, pf = full.target.to_numpy(), full.probability_candidate.to_numpy()
        for pol in ("signal_only", "fixed", "random", "adaptive"):
            p = r[r.policy == pol].set_index("sample_id").loc[full.index]
            pp = p.probability_candidate.to_numpy()
            auc, d = roc_auc_score(y, pp), roc_auc_score(y, pp) - roc_auc_score(y, pf)
            boot = np.array([(roc_auc_score(y[ix], pp[ix]), roc_auc_score(y[ix], pp[ix]) - roc_auc_score(y[ix], pf[ix]))
                             for ix in draws])
            rows.append({"budget": float(b), "policy": pol, **scores(p.reset_index()), "auc_lo": np.percentile(boot[:, 0], 2.5),
                         "auc_hi": np.percentile(boot[:, 0], 97.5), "d_auc_vs_full": d,
                         "d_auc_lo": np.percentile(boot[:, 1], 2.5), "d_auc_hi": np.percentile(boot[:, 1], 97.5)})
    pd.DataFrame(rows).round(4).to_csv(out / "rule_policies_auc_vs_full.csv", index=False)


def same_predictions(a: pd.DataFrame, b: pd.DataFrame) -> bool:
    """Equal row for row; probabilities may differ in the last floating-point digit across machines."""
    if list(a.columns) != list(b.columns) or len(a) != len(b):
        return False
    for c in a.columns:
        if pd.api.types.is_float_dtype(a[c]):
            if not np.allclose(a[c].to_numpy(), b[c].to_numpy(), rtol=0, atol=1e-12, equal_nan=True):
                return False
        elif not a[c].reset_index(drop=True).equals(b[c].reset_index(drop=True)):
            return False
    return True


def order_ablation(sweep: Path, ablation: Path, out: Path, rng: np.random.Generator) -> None:
    """Budget 3.0, cost-aware prompt: groups listed in the default order against the reversed order."""
    a = pd.read_csv(ablation / "rule_policies_b3.0.csv.gz")
    b = pd.read_csv(sweep / "rule_policies_b3.0.csv.gz")
    if not same_predictions(a, b):
        raise SystemExit("rule policies of the order ablation differ from the sweep: different data or code")
    rows = []
    for key, name in MODELS.items():
        run = f"agent-{key}-costaware-b3.0"
        if not (ablation / "agents" / run).exists():
            continue
        dflt = pd.read_csv(sweep / "agents" / run / "agent_predictions.csv")
        rev = pd.read_csv(ablation / "agents" / run / "agent_predictions.csv")
        meta = json.loads((ablation / "agents" / run / "run_metadata.json").read_text())
        if meta.get("ollama_group_order") != "reversed":
            raise SystemExit(f"{run}: ollama_group_order is {meta.get('ollama_group_order')!r}, expected 'reversed'")
        bd, br = (behaviour(d / "agents" / run / "agent_traces.jsonl") for d in (sweep, ablation))
        rows.append({"model": name, **{f"default_{k}": v for k, v in scores(dflt).items()},
                     **{f"reversed_{k}": v for k, v in scores(rev).items()},
                     **{f"default_{k}": v for k, v in bd.items() if k.startswith("second")},
                     **{f"reversed_{k}": v for k, v in br.items() if k.startswith("second") or k == "agent_stopped_itself"},
                     **{f"rev_minus_default_{k}": v for k, v in paired(rev, dflt, rng).items()}})
    res = pd.DataFrame(rows)
    res.round(4).to_csv(out / "order_ablation_b3.0.csv", index=False)
    print("\nOrder ablation, budget 3.0 (cost-aware prompt)")
    print(res.round(3).T.to_string())


def figure(res: pd.DataFrame, figures: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    ca = res[res.prompt == "costaware"]
    fig, axes = plt.subplots(1, 2, figsize=(9.6, 3.6))
    budgets = [float(b) for b in BUDGETS]
    offs = dict(zip(MODELS.values(), (-0.09, -0.03, 0.03, 0.09)))
    ad = ca.groupby("budget").adaptive_balanced_accuracy.first().reindex(budgets)
    adc = ca.groupby("budget").adaptive_cost.first().reindex(budgets)
    for ax, col, ref, label in ((axes[0], "balanced_accuracy", ad, "Balanced accuracy"),
                                (axes[1], "cost", adc, "Mean acquisition cost")):
        ax.plot(budgets, ref.values, color="black", lw=1.2, ls="--", marker="s", ms=4, label="Adaptive rule", zorder=1)
        for name in MODELS.values():
            m = ca[ca.model == name].set_index("budget").reindex(budgets)
            ax.plot([b + offs[name] for b in budgets], m[col].values, color=COLOURS[name], lw=1.6, marker="o", ms=5,
                    label=name, zorder=2)
        ax.set_xticks(budgets)
        ax.set_xlabel("Budget (normalised units)")
        ax.set_ylabel(label)
        ax.grid(axis="y", color="#dddddd", lw=0.6)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
    axes[1].plot(budgets, budgets, color="#999999", lw=0.8, ls=":", label="Budget")
    axes[0].legend(frameon=False, fontsize=8, loc="lower right")
    axes[1].legend(frameon=False, fontsize=8, loc="upper left")
    fig.tight_layout()
    figures.mkdir(parents=True, exist_ok=True)
    for ext in ("pdf", "png"):
        fig.savefig(figures / f"fig_budget_sweep.{ext}", dpi=200, bbox_inches="tight")
    print("figure:", figures / "fig_budget_sweep.pdf")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("compact")
    c.add_argument("--runs", type=Path, required=True)
    c.add_argument("--out", type=Path, default=Path("reports/budget-sweep"))
    a = sub.add_parser("analyse")
    a.add_argument("--sweep", type=Path, default=Path("reports/budget-sweep"))
    a.add_argument("--figures", type=Path, default=Path("paper/figures"))
    args = ap.parse_args()
    compact(args.runs, args.out) if args.cmd == "compact" else analyse(args.sweep, args.figures)


if __name__ == "__main__":
    main()
