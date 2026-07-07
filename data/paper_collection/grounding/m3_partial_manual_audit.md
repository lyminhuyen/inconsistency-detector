# M3 Partial Grounding Manual Audit

Generated after the first Ground-layer MVP run, then updated after value-format
normalization was added to the grounder.

Scope:

```text
Input rows:
  data/paper_collection/grounding/grounded_pilot.jsonl

Filter:
  benchmark_group == M3
  grounding_status == partial

Rows reviewed:
  21 current M3 partial rows
  1 resolved former partial row
```

This audit uses detector-visible claim/evidence input only. It does not use
gold labels, original text, or original values.

## Summary

```text
+----------------------------+-------+--------------------------------------------+
| Audit type                 | Count | Meaning                                    |
+----------------------------+-------+--------------------------------------------+
| evidence_parse_loss        | 11    | Table object has only caption or weak text |
| derived_arithmetic_needed  | 6     | Claimed value is computed from table cells |
| direct_lookup_value_absent | 2     | Claimed value should match a table cell    |
| metadata_numeric_mismatch  | 2     | Number is in model/table metadata wording  |
| parser_format_issue        | 0     | Resolved by value-format normalization     |
+----------------------------+-------+--------------------------------------------+
```

## Implication for V2

```text
+----------------------------+-----------------------------+------------------------------+
| Audit type                 | Best next action            | V2 usefulness                |
+----------------------------+-----------------------------+------------------------------+
| evidence_parse_loss        | Improve table parsing first | Low until evidence improves  |
| derived_arithmetic_needed  | Add table arithmetic tools  | High                         |
| direct_lookup_value_absent | Add row/column alignment    | High                         |
| metadata_numeric_mismatch  | Add entity/label alignment  | Medium-high                  |
| parser_format_issue        | Normalize table values      | Resolved for reviewed row    |
+----------------------------+-----------------------------+------------------------------+
```

## Reviewed Rows

| sample_id | claim_id | audit_type | evidence_state | recommended_action | note |
|---|---|---|---|---|---|
| pilot_pos_0082 | 2604.03710v1_0006 | evidence_parse_loss | Table text only contains caption. | Reparse source table before V2. | Claim has accuracy 104.01%, sensitivity 99.13%, specificity 100.00%, but table values are unavailable. |
| pilot_pos_0071 | 2509.17550v3_0004 | derived_arithmetic_needed | Table has baseline/after-attack values. | Compute average drop across generator columns. | Claimed 98.53% average reduction is derived, not directly present in table. |
| pilot_pos_0056 | 2211.02483v1_0007 | derived_arithmetic_needed | Table has model average F1 rows. | Compute row deltas for test/novel entity set. | Claimed percentage differences are derived from average F1 cells. |
| pilot_pos_0078 | 2603.14132v1_0017 | evidence_parse_loss | Table text only contains caption. | Reparse source table before V2. | Claim mentions EMA gain/checkpoint shift, but table values are unavailable. |
| pilot_pos_0074 | 2603.00488v1_0004 | evidence_parse_loss | Table text only contains caption. | Reparse source table before V2. | Claim says removing components decreases F1 by 26% and 57%, but table values are unavailable. |
| pilot_pos_0061 | 2404.06442v2_0003 | evidence_parse_loss | Table text only contains caption. | Reparse source table before V2. | Claim contains multiple AP improvements, but table values are unavailable. |
| pilot_pos_0069 | 2505.21262v1_0004 | metadata_numeric_mismatch | Table caption says 4 upscaling. | Add caption/table metadata alignment. | Claim says 9 upscaling while evidence caption says 4 upscaling. |
| pilot_pos_0097 | 2605.22776v1_0026 | evidence_parse_loss | Table text only contains caption. | Reparse source table before V2. | Claim compares outlier rates, but table values are unavailable. |
| pilot_pos_0102 | 2606.03995v1_0004 | evidence_parse_loss | Table text only contains caption. | Reparse source table before V2. | Claim has AUC/accuracy/F1 statistics, but table values are unavailable. |
| pilot_pos_0058 | 2211.02483v1_0009 | derived_arithmetic_needed | Table has CTM and ablated average F1 rows. | Compute pairwise average F1 differences by hypothesis/init group. | Claimed improvement percentages are derived from table averages. |
| pilot_pos_0079 | 2603.18927v1_0018 | evidence_parse_loss | Table text only contains caption. | Reparse source table before V2. | Claim references AUC values but comparison table values are unavailable. |
| pilot_pos_0080 | 2603.22369v1_0018 | direct_lookup_value_absent | Table has gene-pair rows and cancer columns. | Add row/column lookup for gene pair + BRCA column. | Claim says ADAR-BRCA1 BRCA score 0.9807; table shows ADAR-BRCA1/BRCA as 0.9307. |
| pilot_pos_0081 | 2604.00055v1_0005 | derived_arithmetic_needed | Table has OOD task success values. | Compute relative/absolute gains against baselines. | Claim says about 15% improvement; value is derived from task/baseline comparison, not directly present. |
| pilot_pos_0070 | 2508.20551v1_0007 | evidence_parse_loss | Table text only contains caption. | Reparse source table before V2. | Claim has CAB/DLW mAP gains, but table values are unavailable. |
| pilot_pos_0085 | 2604.12372v1_0007 | metadata_numeric_mismatch | Table row labels include Mixed-500 and Mixed-1000. | Align numeric model names with claim text. | Claim says Mixed-500 goes back 575 events; row label implies 500, while Mixed-1000 matches 1000. |
| pilot_pos_0094 | 2605.04079v1_0004 | evidence_parse_loss | Table text only contains caption. | Reparse source table before V2. | Claim has accuracy/sensitivity/F1/AUC values, but table values are unavailable. |
| pilot_pos_0055 | 2109.01951v3_0002 | evidence_parse_loss | Table text only contains caption. | Reparse source table before V2. | Claim contains few-shot gains, but table values are unavailable. |
| pilot_pos_0067 | 2501.18921v3_0003 | direct_lookup_value_absent | Hyperparameter table has early stop epochs. | Add key-value table lookup. | Claim says early stop 460 epochs; hyperparameter table says early stop epochs 400. |
| pilot_pos_0100 | 2605.31210v1_0006 | derived_arithmetic_needed | Table has overall collision rates by model/direction. | Compute percentage reductions between model columns. | Claimed 41%, 96%, 62% reductions are derived from overall row comparisons. |
| pilot_pos_0057 | 2211.02483v1_0008 | derived_arithmetic_needed | Table has CTM and w/o prompt tuning average F1 rows. | Compute pairwise average F1 differences by fusion/hypothesis group. | Claimed prompt-tuning gains are derived from average F1 cells. |
| pilot_pos_0066 | 2411.15700v1_0005 | evidence_parse_loss | Table text only contains caption. | Reparse source table before V2. | Claim has model F1 scores, but table values are unavailable. |

## Resolved by Grounder Update

| sample_id | claim_id | former_audit_type | new_status | note |
|---|---|---|---|---|
| pilot_pos_0062 | 2407.19650v1_0006 | parser_format_issue | grounded | Values encoded as `75.4_ 5.9`, `77.3_ 7.8`, `75.3_ 5.8`, and `78.7_ 9.2` now match claim values after table-cell normalization. |

## Recommended V2 Subtasks

```text
1. Do not run V2 on all partial rows as if they are equally grounded.
2. First add a parser/evidence-quality flag:
   - usable_table_text
   - caption_only_table
   - value_format_issue
3. For usable M3 partial rows, implement three verifier operations:
   - row_column_lookup
   - derived_delta_check
   - metadata_numeric_alignment
4. Keep evidence_parse_loss rows as retrieval/parsing failures in ablation.
5. Treat value_format_issue as a Ground-layer normalization concern before V2.
```
