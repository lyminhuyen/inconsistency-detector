# Pilot Detector Evaluation

Detector: `ollama_llama3.2_mini`

## Overall

| Metric | Value |
|---|---:|
| total_labels | 220 |
| evaluated_labels | 30 |
| total_predictions | 30 |
| missing_predictions | 0 |
| tp | 0 |
| fp | 0 |
| fn | 20 |
| tn | 10 |
| precision | 0.0% |
| recall | 0.0% |
| f1 | 0.0% |

## By Benchmark Group

| Group | TP | FP | FN | TN | P | R | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|
| M2 | 0 | 0 | 10 | 0 | 0.0% | 0.0% | 0.0% |
| M3 | 0 | 0 | 10 | 0 | 0.0% | 0.0% | 0.0% |
| general_numeric_clean | 0 | 0 | 0 | 4 | 0.0% | 0.0% | 0.0% |
| metric_or_percentage_clean | 0 | 0 | 0 | 3 | 0.0% | 0.0% | 0.0% |
| table_linked_clean | 0 | 0 | 0 | 3 | 0.0% | 0.0% | 0.0% |

## By Expected Detector Family

| Family | TP | FP | FN | TN | P | R | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|
| LLM_or_hybrid_semantic_reasoning | 0 | 0 | 6 | 0 | 0.0% | 0.0% | 0.0% |
| R1_numeric_range_bound | 0 | 0 | 10 | 0 | 0.0% | 0.0% | 0.0% |
| R8_text_table_numeric_mismatch | 0 | 0 | 4 | 0 | 0.0% | 0.0% | 0.0% |
| none_clean_claim | 0 | 0 | 0 | 10 | 0.0% | 0.0% | 0.0% |

## Notes

- The detector input file excludes oracle fields such as `original_text` and `original_value`.
- Positives and negatives are evaluated from the same pilot benchmark label file.
- This report uses `--matched-only`, so only samples with predictions are included in metric calculations.
