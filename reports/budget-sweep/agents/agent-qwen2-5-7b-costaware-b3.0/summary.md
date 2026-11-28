# ExoVet-AgentBench experiment summary

This file is generated from the actual run. It contains no pre-filled or assumed performance results.

- Rows used: 5323
- Host-star groups: 5158
- Outer folds: 5
- Seed: 17
- Confidence threshold: 0.85
- Maximum normalized budget: 3.0

## Metrics

```text
          policy  n_samples  accuracy  balanced_accuracy  macro_f1  roc_auc  average_precision  brier_score  mean_acquisition_cost  mean_groups_acquired  mean_invalid_actions  mean_fallback_actions  mean_budget_guard_events
     signal_only       5323  0.679316           0.744463  0.662326 0.805241           0.485932     0.189784               1.000000              1.000000                   0.0                    0.0                       0.0
           fixed       5323  0.754462           0.793256  0.729737 0.856639           0.592904     0.161493               1.899718              1.749765                   0.0                    0.0                       0.0
          random       5323  0.712944           0.765017  0.691905 0.831803           0.560895     0.178233               2.098253              1.749765                   0.0                    0.0                       0.0
        adaptive       5323  0.752959           0.791060  0.728015 0.855735           0.594264     0.161274               1.935713              1.749765                   0.0                    0.0                       0.0
full_information       5323  0.764231           0.799136  0.738559 0.866696           0.640123     0.156415               5.400000              4.000000                   0.0                    0.0                       0.0
          ollama        300  0.633333           0.701261  0.626003 0.769018           0.508781     0.215705               2.400000              2.000000                   1.0                    1.0                       1.0
```

Interpretation note: the target is the DR25 catalogue disposition, not independently established planetary truth.