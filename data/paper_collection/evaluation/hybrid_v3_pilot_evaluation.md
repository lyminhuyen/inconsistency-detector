# Pilot Detector Evaluation

Detector: `hybrid_v3_rule_first_grounded`

## Overall

| Metric | Value |
|---|---:|
| total_labels | 220 |
| evaluated_labels | 220 |
| total_predictions | 220 |
| missing_predictions | 0 |
| tp | 76 |
| fp | 2 |
| fn | 44 |
| tn | 98 |
| precision | 97.4% |
| recall | 63.3% |
| f1 | 76.8% |

## By Benchmark Group

| Group | TP | FP | FN | TN | P | R | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|
| M1 | 2 | 0 | 1 | 0 | 100.0% | 66.7% | 80.0% |
| M2 | 48 | 0 | 2 | 0 | 100.0% | 96.0% | 98.0% |
| M3 | 9 | 0 | 41 | 0 | 100.0% | 18.0% | 30.5% |
| M4 | 17 | 0 | 0 | 0 | 100.0% | 100.0% | 100.0% |
| general_numeric_clean | 0 | 0 | 0 | 20 | 0.0% | 0.0% | 0.0% |
| metric_or_percentage_clean | 0 | 1 | 0 | 34 | 0.0% | 0.0% | 0.0% |
| significance_clean | 0 | 0 | 0 | 10 | 0.0% | 0.0% | 0.0% |
| table_linked_clean | 0 | 1 | 0 | 34 | 0.0% | 0.0% | 0.0% |

## By Expected Detector Family

| Family | TP | FP | FN | TN | P | R | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|
| LLM_or_hybrid_semantic_reasoning | 2 | 0 | 19 | 0 | 100.0% | 9.5% | 17.4% |
| R1_numeric_range_bound | 48 | 0 | 2 | 0 | 100.0% | 96.0% | 98.0% |
| R3_improvement_arithmetic | 2 | 0 | 1 | 0 | 100.0% | 66.7% | 80.0% |
| R6_significance_pvalue | 17 | 0 | 0 | 0 | 100.0% | 100.0% | 100.0% |
| R8_text_table_numeric_mismatch | 7 | 0 | 22 | 0 | 100.0% | 24.1% | 38.9% |
| none_clean_claim | 0 | 2 | 0 | 98 | 0.0% | 0.0% | 0.0% |

## Notes

- The detector input file excludes oracle fields such as `original_text` and `original_value`.
- Positives and negatives are evaluated from the same pilot benchmark label file.
