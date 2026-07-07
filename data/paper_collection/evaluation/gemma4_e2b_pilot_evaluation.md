# Pilot Detector Evaluation

Detector: `ollama_gemma4_e2b_it_q4`

## Overall

| Metric | Value |
|---|---:|
| total_labels | 220 |
| evaluated_labels | 220 |
| total_predictions | 220 |
| missing_predictions | 0 |
| tp | 53 |
| fp | 15 |
| fn | 67 |
| tn | 85 |
| precision | 77.9% |
| recall | 44.2% |
| f1 | 56.4% |

## By Benchmark Group

| Group | TP | FP | FN | TN | P | R | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|
| M1 | 0 | 0 | 3 | 0 | 0.0% | 0.0% | 0.0% |
| M2 | 20 | 0 | 30 | 0 | 100.0% | 40.0% | 57.1% |
| M3 | 33 | 0 | 17 | 0 | 100.0% | 66.0% | 79.5% |
| M4 | 0 | 0 | 17 | 0 | 0.0% | 0.0% | 0.0% |
| general_numeric_clean | 0 | 0 | 0 | 20 | 0.0% | 0.0% | 0.0% |
| metric_or_percentage_clean | 0 | 0 | 0 | 35 | 0.0% | 0.0% | 0.0% |
| significance_clean | 0 | 0 | 0 | 10 | 0.0% | 0.0% | 0.0% |
| table_linked_clean | 0 | 15 | 0 | 20 | 0.0% | 0.0% | 0.0% |

## By Expected Detector Family

| Family | TP | FP | FN | TN | P | R | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|
| LLM_or_hybrid_semantic_reasoning | 15 | 0 | 6 | 0 | 100.0% | 71.4% | 83.3% |
| R1_numeric_range_bound | 20 | 0 | 30 | 0 | 100.0% | 40.0% | 57.1% |
| R3_improvement_arithmetic | 0 | 0 | 3 | 0 | 0.0% | 0.0% | 0.0% |
| R6_significance_pvalue | 0 | 0 | 17 | 0 | 0.0% | 0.0% | 0.0% |
| R8_text_table_numeric_mismatch | 18 | 0 | 11 | 0 | 100.0% | 62.1% | 76.6% |
| none_clean_claim | 0 | 15 | 0 | 85 | 0.0% | 0.0% | 0.0% |

## Notes

- The detector input file excludes oracle fields such as `original_text` and `original_value`.
- Positives and negatives are evaluated from the same pilot benchmark label file.
