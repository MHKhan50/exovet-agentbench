# ExoVet-AgentBench

**Budgeted Agentic Evidence Acquisition for Kepler Exoplanet Candidate Vetting**
Version: `0.3.0` · [![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24407523.svg)](https://doi.org/10.5281/zenodo.24407523) · Python `3.9+` · Lightweight CPU workflow

## Project overview

ExoVet-AgentBench studies whether a tool-using agent can request only the most useful groups of astronomical evidence before predicting a Kepler DR25 Supplemental catalogue disposition. The benchmark treats evidence inspection as a sequential, cost-aware decision problem.

The agent starts with inexpensive transit signal metrics, then may request transit geometry, model-fit quality or stellar context. It can stop when its predictive confidence reaches a threshold or its normalized evidence budget is exhausted. A local Ollama policy is available as an optional comparator; deterministic policies run without any language model.

**Important scientific boundary:** the target is the Kepler DR25 Supplemental catalogue disposition (`CANDIDATE` versus `FALSE POSITIVE`). It is not physical confirmation of an exoplanet. Do not use this package to confirm candidates or allocate telescope time.

## Why this research question?

Recent active-feature-acquisition literature frames sequential feature requests as cost-aware decision-making. Exoplanet vetting research continues to study classification, reliability and candidate prioritization, including cross-instrument models. This project connects those areas through a reproducible evidence-acquisition environment with explicit costs, tool traces, grouped validation and leakage controls. It is an exploratory research question, not a claim that no prior work exists.

## Research questions

1. Can sequential evidence acquisition approach full-information predictive performance at lower normalized acquisition cost?
2. Does confidence-conditioned information-gain acquisition outperform fixed and random evidence ordering at matched budgets?
3. Can a small local LLM choose valid evidence requests under explicit tool and budget constraints?
4. When the budget forces a single choice, does the agent choose by the evidence or by the position of a group in the prompt?

See `docs/EXPERIMENT_PROTOCOL.md` before running experiments.

## Results (v0.3.0)

**Paper:** *Told the Price, Buying Everything: Small LLM Agents in Cost-Aware Evidence Acquisition for Kepler Candidate Vetting* — [`paper/main.pdf`](paper/main.pdf).

5,323 KOIs (1,377 candidates), five folds grouped by host star; 95% intervals from 1,000 host-star bootstrap resamples.

| Budget | Policy | Mean cost | ROC AUC | Balanced accuracy |
|---|---|---|---|---|
| – | Signal only | 1.00 | 0.805 [0.793, 0.817] | 0.744 |
| – | Full information | 5.40 | 0.867 [0.857, 0.877] | 0.799 |
| 5.4 | Adaptive | 3.83 | 0.863 [0.853, 0.874] | 0.799 |
| 4.0 | Adaptive | 2.97 | 0.861 [0.851, 0.871] | 0.795 |
| 3.0 | Adaptive | 1.94 | 0.856 [0.844, 0.865] | 0.791 |

- Stopping at 85% confidence saves 29% of the cost with the same balanced accuracy (difference −0.001 [−0.002, 0.000]);
  the information-gain order equals the fixed order.
- **Four local LLM agents** (`qwen2.5:3b`, `qwen2.5:7b`, `mistral:7b`, `llama3.1:8b`; 300 fold-1 KOIs; budgets 2.0,
  3.0, 4.0 and 5.4): no agent stopped by itself in 7,200 episodes. At 5.4 all bought everything (cost 5.40 against
  the rule's 4.33, same accuracy).
- **Budget 3.0, one optional group affordable:** `llama3.1:8b` chose transit geometry and matched the rule; the other
  three lost 8 to 9 points of balanced accuracy.
- **Ordering test** (groups listed in reverse): `llama3.1:8b` again took the first group listed and lost 8.5 points;
  `qwen2.5:7b` switched to geometry and gained 8.5; only `mistral:7b` kept its (middle) choice.

Runs: `reports/run-02` (rule policies), `reports/agent-*` (v0.2 agent runs), `reports/budget-sweep` (agent rows and
traces for all 20 sweep runs, rule policies per budget, results) and `reports/order-ablation`. Recompute every
number in the paper with `python scripts/budget_sweep.py analyse`.

![Accuracy against evidence budget](paper/figures/fig_budget_sweep.png)

![Cost-accuracy area by policy](paper/figures/fig_cost_auc.png)

![ROC AUC against acquisition cost for the rule policies](paper/figures/fig_cost_auc_rules.png)

*Rule policies: ROC AUC with 95% intervals against the mean cost of the evidence bought. Adaptive stopping reaches
almost the full-information AUC at a lower cost.*

![Balanced accuracy with the evidence groups listed in default and reversed order](paper/figures/fig_order_test.png)

*Ordering test at budget 3.0: changing only the order in which the groups are listed moves `llama3.1:8b` and
`qwen2.5:7b` by about 8.5 points in opposite directions.*

## Repository structure

```text
exovet-agentbench/
├── src/exovet_agentbench/    # dataset, models, agent policies, evaluation, CLI
├── tests/                    # offline unit and end-to-end smoke tests
├── docs/                     # methodology, protocol, data dictionary, ethics, references
├── data/                     # empty raw/processed directories; data is downloaded separately
├── reports/                  # generated experiment outputs
├── .github/workflows/        # Python CI
├── CITATION.cff
├── LICENSE
├── pyproject.toml
└── README.md
```

## Requirements

- Python 3.9 or newer
- macOS, Linux or Windows
- 1–2 GB free disk space is ample for code, environment and the small catalogue CSV; no GPU is required
- Optional: Ollama with a local model such as `qwen2.5:3b`

The project uses pinned NumPy, pandas and scikit-learn versions (see `pyproject.toml` and `requirements.txt`). It does not require PyTorch, TensorFlow, a cloud API key or a GPU.

## Setup in VS Code

Open the extracted `ExoVet-AgentBench-v0.1.0` folder in VS Code, then open **Terminal → New Terminal**.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
pytest -q
```

On Windows PowerShell, activate with `.venv\Scripts\Activate.ps1` instead of the `source` command.

## Download and prepare the real dataset

The dataset is not included in this release. It is retrieved directly from the NASA Exoplanet Archive TAP service. The downloader records the exact query, UTC retrieval time, returned row count and SHA-256 checksum.

```bash
python -m exovet_agentbench download --output data/raw/koi_dr25.csv
python -m exovet_agentbench prepare --input data/raw/koi_dr25.csv --output data/processed/koi_prepared.csv
```

The fixed source table is `q1_q17_dr25_sup_koi`; the target column is `koi_disposition`. The pipeline retains `CANDIDATE` and `FALSE POSITIVE` rows only. It excludes the original pipeline disposition (`koi_pdisposition`), explicit DR25 disposition score, false-positive flags, comments and provenance from model inputs. The Supplemental table combines automated and human vetting; it is not a uniform sample for occurrence-rate estimation.

## Run the benchmark

```bash
python -m exovet_agentbench run \
  --input data/processed/koi_prepared.csv \
  --output reports/run-01 \
  --folds 5 \
  --seed 17
```

For a quick pilot, cap the number of rows (this changes the evaluation sample and must be reported):

```bash
python -m exovet_agentbench run --input data/processed/koi_prepared.csv --output reports/pilot-01 --folds 3 --seed 17 --max-samples 1200
```

The run writes:

- `metrics.csv` — predictive and acquisition metrics by policy
- `predictions.csv` — per-object predictions and acquisition costs
- `acquisition_traces.jsonl` — auditable sequential tool-use traces
- `run_metadata.json` — settings, versions, class counts and split details
- `summary.md` — generated metric table and interpretation boundary

No benchmark performance numbers are pre-filled in this repository. Run the experiment on the downloaded archive snapshot before reporting results.

## Optional local Ollama agent

Start Ollama locally and make sure the model is available. The default model matches the lightweight local-model setup documented for this research workstation.

```bash
ollama list
python -m exovet_agentbench run \
  --input data/processed/koi_prepared.csv \
  --output reports/ollama-pilot-01 \
  --folds 5 \
  --seed 17 \
  --include-ollama \
  --ollama-model qwen2.5:3b \
  --ollama-sample-limit 50
```

The Ollama agent sees only evidence groups already acquired, the current model probability, remaining budget and available group names. It does not receive the hidden feature groups or target. Invalid actions are logged and fall back to the deterministic adaptive policy; attempted over-budget requests are intercepted by the environment guard. The default LLM sample limit is small; do not compare its metrics with full-test metrics unless all policies are evaluated on the same sample.

## GitHub repository

Create the public repository with this exact name:

`MHKhan50/exovet-agentbench`

After tests and data/experiment review, the intended SSH publishing commands are:

```bash
git init
git add .
git commit -m "Initial release: ExoVet-AgentBench v0.1.0"
git branch -M main
git remote add origin git@github.com:MHKhan50/exovet-agentbench.git
git push -u origin main
```

The dataset is excluded from Git by `.gitignore`; commit the downloader manifests and experiment outputs only if they are appropriate for the repository and do not contain unreviewed large data files.

## Testing

```bash
pytest -q
python -m compileall -q src tests
```

The tests use small temporary in-memory fixtures to verify software behaviour. Those fixtures are not astronomical observations and are not used as research data. A passing test suite verifies code paths, not the scientific validity of a result.

## Research documentation

- `docs/PROJECT_RATIONALE.md`
- `docs/METHODOLOGY.md`
- `docs/EXPERIMENT_PROTOCOL.md`
- `docs/DATA_DICTIONARY.md`
- `docs/ETHICS_AND_LIMITATIONS.md`
- `docs/REFERENCES.md`

## Limitations

- The target is a catalogue disposition, not physical truth.
- The classifier is a linear model on tabular features; light curves and pixel data were not used, and a stronger model might change which groups are worth buying.
- Costs are normalised and chosen by the author, not measured.
- The agents ran on 300 KOIs from one fold, once each at temperature 0, so the intervals reflect KOI sampling, not run-to-run variation. Four models of 3 to 8 billion parameters were tested.
- The ordering test used one alternative order (the reverse), not a full permutation design.
- Because the classifier, not the agent, gives the label, the benchmark tests the acquisition decision only. The probabilities shown to the agents were not calibrated to the 25.9% candidate share (expected calibration error 0.14 to 0.17).

## Citation

```bibtex
@misc{hussain2026exovet,
  author    = {Hussain, Muzammal},
  title     = {{Told the Price, Buying Everything: Small LLM Agents in Cost-Aware Evidence Acquisition for Kepler Candidate Vetting}},
  year      = {2026},
  publisher = {Zenodo},
  doi       = {10.5281/zenodo.24471823},
  url       = {https://doi.org/10.5281/zenodo.24471823}
}
```

Software (code, notebooks, results): [doi:10.5281/zenodo.24407523](https://doi.org/10.5281/zenodo.24407523).

See `CITATION.cff`. Cite the NASA archive dataset with DOI [10.26133/NEA5](https://doi.org/10.26133/NEA5) and the DR25 catalogue paper with DOI [10.3847/1538-4365/aab4f9](https://doi.org/10.3847/1538-4365/aab4f9). Record the dataset retrieval timestamp and checksum from the generated manifest.

## License

The software in this repository is released under the MIT License. The NASA Exoplanet Archive dataset is not bundled; its source terms and acknowledgement guidance remain applicable.

## Authors

**Muzammal Hussain**

Software engineer, data scientist and AI researcher based in Glasgow, United Kingdom (ORCID: [0009-0001-2570-5686](https://orcid.org/0009-0001-2570-5686)).
