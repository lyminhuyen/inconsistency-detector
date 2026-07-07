# Pilot Detector Comparison

Evaluation set: `data/paper_collection/evaluation/pilot_eval_set.jsonl`

Labels: `data/paper_collection/evaluation/pilot_eval_labels.jsonl`

All detectors see only the current claim/evidence fields. They do not see
`original_text`, `original_value`, or gold labels.

## Overall

| Detector | TP | FP | FN | TN | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|
| V0 rule_based_pilot_v1 | 71 | 2 | 49 | 98 | 97.3% | 59.2% | 73.6% |
| V1 ollama_gemma4_e2b_it_q4 | 53 | 15 | 67 | 85 | 77.9% | 44.2% | 56.4% |
| V2 grounded_v2_mini | 5 | 0 | 115 | 100 | 100.0% | 4.2% | 8.0% |
| V3 hybrid_v3_rule_first_grounded | 76 | 2 | 44 | 98 | 97.4% | 63.3% | 76.8% |
| ollama_llama3.2_mini | 0 | 0 | 20 | 10 | 0.0% | 0.0% | 0.0% |

## Key Benchmark Groups

| Detector | M1 Recall | M2 Recall | M3 Recall | M4 Recall | Clean FP |
|---|---:|---:|---:|---:|---:|
| V0 rule_based_pilot_v1 | 66.7% | 96.0% | 8.0% | 100.0% | 2/100 |
| V1 ollama_gemma4_e2b_it_q4 | 0.0% | 40.0% | 66.0% | 0.0% | 15/100 |
| V2 grounded_v2_mini | 0.0% | 0.0% | 10.0% | 0.0% | 0/100 |
| V3 hybrid_v3_rule_first_grounded | 66.7% | 96.0% | 18.0% | 100.0% | 2/100 |
| ollama_llama3.2_mini | n/a | 0.0% | 0.0% | n/a | 0/10 |

## Interpretation

- The rule detector is strongest on deterministic constraint families:
  domain/range bounds, arithmetic patterns, and p-value significance checks.
- Gemma 4 E2B is weaker overall, but it is much stronger on M3, where the task
  requires reading a claim against evidence tables or semantic context.
- V2 grounded mini is deliberately narrow and precision-first. It catches only
  five M3 cases, but all five have evidence traces and no clean false positives.
- V3 rule-first hybrid improves recall over V0 from 59.2% to 63.3%, and M3
  recall from 8.0% to 18.0%, while keeping the same clean false positive count.
- This supports a hybrid thesis direction: use rules for high-precision simple
  constraints, and use evidence-grounded verification for text-table or semantic
  inconsistency cases.
- Gemma produces more false positives on clean table-linked claims, so an LLM
  detector should require stricter evidence grounding before flagging an error.
