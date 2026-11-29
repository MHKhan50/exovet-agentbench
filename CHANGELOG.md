# Changelog

## 0.3.0 — 2026-11-29

- Budget sweep: four local models (`qwen2.5:3b`, `llama3.1:8b`, `mistral:7b`, `qwen2.5:7b`) with the cost-aware
  prompt at budgets 2.0, 3.0, 4.0 and 5.4, and with the neutral prompt at 5.4, on the same 300 fold-1 KOIs; agent
  rows and one copy of the rule-policy predictions per budget in `reports/budget-sweep/`.
- `scripts/budget_sweep.py`: paired host-star bootstrap of every agent against the adaptive rule, agent behaviour
  from the traces, budget-sweep figure.
- `--ollama-group-order reversed` lists the available groups in reverse order, to test whether a model's choice
  follows the position of a group in the prompt; `scripts/run_order_ablation.sh` runs it at budget 3.0.
- Ordering test results (`reports/order-ablation`) and rule-policy AUC intervals at every budget.
- Paper v2: four models, budget sweep, ordering test; new Tables 2 and 3 and Figure 1.

## 0.2.1 — 2026-11-20

- Paper: related work (Robovetter, Autovetter, Astronet, tool overuse); cost comparison on the same 300 KOIs
  (5.40 against 4.33, 25% more); balanced accuracy of the agents at budget 4.0 (0.785).

## 0.2.0 — 2026-11-20

- DR25 transit fits joined to the Supplemental dispositions; empty DR25 columns dropped; fit-quality group uses the
  odd-even depth significance; empty features rejected.
- Cost-aware prompt condition for the Ollama agent (`--ollama-prompt cost_aware`).
- Results: rule policies on 5,323 KOIs and LLM agents (two models, two prompts, budgets 5.4 and 4.0) on 300 KOIs in
  `reports/`; paper in `paper/`.

## 0.1.0 — 2026-11-16

- Initial release of a grouped, cost-aware evidence-acquisition benchmark for Kepler DR25 KOI dispositions.
- Added NASA TAP downloader, provenance manifests and leakage-screened preparation pipeline.
- Added signal-only, fixed-order, random-order, adaptive information-gain and full-information policies.
- Added optional guarded local Ollama policy adapter.
- Added grouped cross-validation, metrics, prediction traces, documentation and offline tests.
- No empirical benchmark results are claimed in this release.
