# Pilot Detector Evaluation

Detector: `rule_based_pilot_v1`

## Overall

| Metric | Value |
|---|---:|
| total_labels | 220 |
| evaluated_labels | 220 |
| total_predictions | 220 |
| missing_predictions | 0 |
| tp | 71 |
| fp | 2 |
| fn | 49 |
| tn | 98 |
| precision | 97.3% |
| recall | 59.2% |
| f1 | 73.6% |

## By Benchmark Group

| Group | TP | FP | FN | TN | P | R | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|
| M1 | 2 | 0 | 1 | 0 | 100.0% | 66.7% | 80.0% |
| M2 | 48 | 0 | 2 | 0 | 100.0% | 96.0% | 98.0% |
| M3 | 4 | 0 | 46 | 0 | 100.0% | 8.0% | 14.8% |
| M4 | 17 | 0 | 0 | 0 | 100.0% | 100.0% | 100.0% |
| general_numeric_clean | 0 | 0 | 0 | 20 | 0.0% | 0.0% | 0.0% |
| metric_or_percentage_clean | 0 | 1 | 0 | 34 | 0.0% | 0.0% | 0.0% |
| significance_clean | 0 | 0 | 0 | 10 | 0.0% | 0.0% | 0.0% |
| table_linked_clean | 0 | 1 | 0 | 34 | 0.0% | 0.0% | 0.0% |

## By Expected Detector Family

| Family | TP | FP | FN | TN | P | R | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|
| LLM_or_hybrid_semantic_reasoning | 1 | 0 | 20 | 0 | 100.0% | 4.8% | 9.1% |
| R1_numeric_range_bound | 48 | 0 | 2 | 0 | 100.0% | 96.0% | 98.0% |
| R3_improvement_arithmetic | 2 | 0 | 1 | 0 | 100.0% | 66.7% | 80.0% |
| R6_significance_pvalue | 17 | 0 | 0 | 0 | 100.0% | 100.0% | 100.0% |
| R8_text_table_numeric_mismatch | 3 | 0 | 26 | 0 | 100.0% | 10.3% | 18.8% |
| none_clean_claim | 0 | 2 | 0 | 98 | 0.0% | 0.0% | 0.0% |

## Notes

- The detector input file excludes oracle fields such as `original_text` and `original_value`.
- Positives and negatives are evaluated from the same pilot benchmark label file.
- Rule MVP implements R1 numeric range/bound, R6 significance/p-value, and R3 arithmetic.
- R8 text-table matching is not implemented yet, so M3 direct/aggregate recall is expected to be low.
