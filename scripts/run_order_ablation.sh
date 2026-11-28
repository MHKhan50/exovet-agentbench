#!/bin/zsh
# Order ablation (v0.3.0): budget 3.0, cost-aware prompt, evidence groups listed in reverse order,
# four local models, the same 300 fold-1 KOIs as the budget sweep. Run from the repository root
# with data/processed/koi_prepared.csv in place and Ollama running. Takes about 1.5 hours on a 16 GB laptop.
set -e
setopt nonomatch
RUNS=ablation-runs
for m in qwen2.5:3b llama3.1:8b mistral:7b qwen2.5:7b; do
  tag=${${m//[:.]/-}}; out=$RUNS/agent-$tag-costaware-b3.0
  [ -f $out/metrics.csv ] && { echo "$m already done"; continue; }
  ollama list | awk '{print $1}' | grep -qx "$m" || ollama pull $m
  caffeinate -i python -m exovet_agentbench run --input data/processed/koi_prepared.csv --output $out --folds 5 \
    --seed 17 --max-budget 3.0 --include-ollama --ollama-model $m --ollama-sample-limit 300 \
    --ollama-prompt cost_aware --ollama-group-order reversed
  echo "order ablation $m done ($(date))"
done
python scripts/budget_sweep.py compact --runs $RUNS --out reports/order-ablation
