# Pilot Detector Evaluation

Detector: `ollama_gemma4_e2b_it_q4_mini`

## Overall

| Metric | Value |
|---|---:|
| total_labels | 220 |
| evaluated_labels | 30 |
| total_predictions | 30 |
| missing_predictions | 0 |
| tp | 10 |
| fp | 1 |
| fn | 10 |
| tn | 9 |
| precision | 90.9% |
| recall | 50.0% |
| f1 | 64.5% |

## By Benchmark Group

| Group | TP | FP | FN | TN | P | R | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|
| M2 | 3 | 0 | 7 | 0 | 100.0% | 30.0% | 46.2% |
| M3 | 7 | 0 | 3 | 0 | 100.0% | 70.0% | 82.4% |
| general_numeric_clean | 0 | 0 | 0 | 4 | 0.0% | 0.0% | 0.0% |
| metric_or_percentage_clean | 0 | 0 | 0 | 3 | 0.0% | 0.0% | 0.0% |
| table_linked_clean | 0 | 1 | 0 | 2 | 0.0% | 0.0% | 0.0% |

## By Expected Detector Family

| Family | TP | FP | FN | TN | P | R | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|
| LLM_or_hybrid_semantic_reasoning | 5 | 0 | 1 | 0 | 100.0% | 83.3% | 90.9% |
| R1_numeric_range_bound | 3 | 0 | 7 | 0 | 100.0% | 30.0% | 46.2% |
| R8_text_table_numeric_mismatch | 2 | 0 | 2 | 0 | 100.0% | 50.0% | 66.7% |
| none_clean_claim | 0 | 1 | 0 | 9 | 0.0% | 0.0% | 0.0% |

## Notes

- The detector input file excludes oracle fields such as `original_text` and `original_value`.
- Positives and negatives are evaluated from the same pilot benchmark label file.
- This report uses `--matched-only`, so only samples with predictions are included in metric calculations.
