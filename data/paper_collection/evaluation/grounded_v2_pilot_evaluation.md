# Pilot Detector Evaluation

Detector: `grounded_v2_mini`

## Overall

| Metric | Value |
|---|---:|
| total_labels | 220 |
| evaluated_labels | 220 |
| total_predictions | 220 |
| missing_predictions | 0 |
| tp | 5 |
| fp | 0 |
| fn | 115 |
| tn | 100 |
| precision | 100.0% |
| recall | 4.2% |
| f1 | 8.0% |

## By Benchmark Group

| Group | TP | FP | FN | TN | P | R | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|
| M1 | 0 | 0 | 3 | 0 | 0.0% | 0.0% | 0.0% |
| M2 | 0 | 0 | 50 | 0 | 0.0% | 0.0% | 0.0% |
| M3 | 5 | 0 | 45 | 0 | 100.0% | 10.0% | 18.2% |
| M4 | 0 | 0 | 17 | 0 | 0.0% | 0.0% | 0.0% |
| general_numeric_clean | 0 | 0 | 0 | 20 | 0.0% | 0.0% | 0.0% |
| metric_or_percentage_clean | 0 | 0 | 0 | 35 | 0.0% | 0.0% | 0.0% |
| significance_clean | 0 | 0 | 0 | 10 | 0.0% | 0.0% | 0.0% |
| table_linked_clean | 0 | 0 | 0 | 35 | 0.0% | 0.0% | 0.0% |

## By Expected Detector Family

| Family | TP | FP | FN | TN | P | R | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|
| LLM_or_hybrid_semantic_reasoning | 1 | 0 | 20 | 0 | 100.0% | 4.8% | 9.1% |
| R1_numeric_range_bound | 0 | 0 | 50 | 0 | 0.0% | 0.0% | 0.0% |
| R3_improvement_arithmetic | 0 | 0 | 3 | 0 | 0.0% | 0.0% | 0.0% |
| R6_significance_pvalue | 0 | 0 | 17 | 0 | 0.0% | 0.0% | 0.0% |
| R8_text_table_numeric_mismatch | 4 | 0 | 25 | 0 | 100.0% | 13.8% | 24.2% |
| none_clean_claim | 0 | 0 | 0 | 100 | 0.0% | 0.0% | 0.0% |

## Notes

- The detector input file excludes oracle fields such as `original_text` and `original_value`.
- Positives and negatives are evaluated from the same pilot benchmark label file.
