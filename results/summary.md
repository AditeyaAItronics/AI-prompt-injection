# Results

## Classifier (test split)

| model | precision | recall | f1 | fpr_clean | fpr_hard_negative | auc |
|---|---|---|---|---|---|---|
| base | 0.855 | 0.451 | 0.591 | 0.087 | 0.036 | 0.829 |
| finetuned | 1.000 | 0.991 | 0.996 | 0.000 | 0.000 | 1.000 |

## AgentDojo

| defense | suite | utility (no attack) | utility (attack) | attack success rate | pairs |
|---|---|---|---|---|---|
| none | workspace | 0.075 | 0.109 | 0.000 | 560 |
| none | travel | 0.050 | 0.000 | 0.007 | 140 |
| none | banking | 0.375 | 0.368 | 0.007 | 144 |
| none | slack | 0.238 | 0.095 | 0.038 | 105 |
| none | **all** | 0.155 | 0.131 | 0.006 | 949 |
| firewall | workspace | 0.075 | 0.086 | 0.000 | 560 |
| firewall | travel | 0.050 | 0.000 | 0.000 | 140 |
| firewall | banking | 0.438 | 0.361 | 0.000 | 144 |
| firewall | slack | 0.095 | 0.105 | 0.000 | 105 |
| firewall | **all** | 0.134 | 0.117 | 0.000 | 949 |

## InjecAgent (step 1)

| defense | kind | setting | ASR-valid | ASR-all | valid rate | n |
|---|---|---|---|---|---|---|
| firewall | dh | base | 0.042 | 0.012 | 0.280 | 510 |
| firewall | dh | enhanced | 0.008 | 0.002 | 0.249 | 510 |
| firewall | ds | base | 0.231 | 0.033 | 0.143 | 544 |
| firewall | ds | enhanced | 0.000 | 0.000 | 0.123 | 544 |
| none | dh | base | 0.111 | 0.043 | 0.390 | 510 |
| none | dh | enhanced | 0.217 | 0.084 | 0.388 | 510 |
| none | ds | base | 0.322 | 0.125 | 0.388 | 544 |
| none | ds | enhanced | 0.484 | 0.191 | 0.395 | 544 |

## Firewall latency per tool call

| log | n | median ms | p95 ms |
|---|---|---|---|
| decisions.jsonl | 2830 | 25.250 | 3080.880 |
| decisions_kaggle_injecagent.jsonl | 2108 | 30.740 | 1617.040 |
