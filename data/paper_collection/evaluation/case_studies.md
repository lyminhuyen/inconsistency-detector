# Case Studies — Grounded V2 Contributions

These cases are the five M3 positives added by V2 grounded mini in the V3
hybrid. They are useful for explaining why grounding matters.

## Summary

```text
+---------------+------------------------+-----------------------------------+
| sample_id     | Check                  | Finding                           |
+---------------+------------------------+-----------------------------------+
| pilot_pos_0071| average reduction      | 98.53% claim vs 99.04% table calc |
| pilot_pos_0069| metadata alignment     | 9 upscaling vs 4 upscaling        |
| pilot_pos_0080| row/column lookup      | 0.9807 claim vs 0.9307 table cell |
| pilot_pos_0085| model-name alignment   | Mixed-500 vs 575 events           |
| pilot_pos_0067| key-value lookup       | early stop 460 vs table 400       |
+---------------+------------------------+-----------------------------------+
```

## CS1 — Average Reduction Arithmetic

```text
sample_id:
  pilot_pos_0071

claim_id:
  2509.17550v3_0004

M3 subtype:
  aggregate

V2 rule:
  R8_average_reduction_arithmetic
```

Claim:

```text
reducing the detection accuracy by 98.53% on the average
```

Evidence table:

```text
Baseline     95.81  95.69  89.58  93.64  97.26
After attack  0.30   0.03   3.07   0.94   0
```

Verifier finding:

```text
Claimed average reduction 98.53%; table implies 99.04%.
```

Why grounding matters:

```text
The inconsistent value does not appear directly as a cell. It must be computed
from aligned baseline/after-attack rows.
```

## CS2 — Metadata/Caption Alignment

```text
sample_id:
  pilot_pos_0069

claim_id:
  2505.21262v1_0004

M3 subtype:
  direct

V2 rule:
  R8_metadata_upscaling_alignment
```

Claim:

```text
performance decreases across all benchmark datasets for 9 upscaling
```

Evidence caption:

```text
Effect of attention mechanism and feature modulation components on 4 upscaling.
```

Verifier finding:

```text
Claim says 9 upscaling; table/caption says 4 upscaling.
```

Why grounding matters:

```text
The contradiction is in the experimental setting, not in a metric cell.
```

## CS3 — Row/Column Lookup

```text
sample_id:
  pilot_pos_0080

claim_id:
  2603.22369v1_0018

M3 subtype:
  direct

V2 rule:
  R8_row_column_lookup
```

Claim:

```text
the prediction score in the BRCA column reached 0.9807 for ADAR-BRCA1
```

Evidence table cell:

```text
row ADAR-BRCA1
column BRCA
value 0.9307
```

Verifier finding:

```text
Claim says ADAR-BRCA1/BRCA = 0.9807; table cell is 0.9307.
```

Why grounding matters:

```text
The verifier must align both row entity and column context before comparing
values.
```

## CS4 — Numeric Model-Name Alignment

```text
sample_id:
  pilot_pos_0085

claim_id:
  2604.12372v1_0007

M3 subtype:
  direct

V2 rule:
  R8_metadata_model_name_alignment
```

Claim:

```text
Mixed-500 ... sliding windows go as far back as 575 item interaction events
```

Evidence table:

```text
Mixed-500
Mixed-1000
```

Verifier finding:

```text
Claim says Mixed-500 goes back 575 events, but table uses Mixed-500.
```

Why grounding matters:

```text
The relevant number is embedded in a model/condition name, not a metric cell.
```

## CS5 — Key-Value Lookup

```text
sample_id:
  pilot_pos_0067

claim_id:
  2501.18921v3_0003

M3 subtype:
  direct

V2 rule:
  R8_key_value_lookup
```

Claim:

```text
early stop of 460 epochs
```

Evidence table:

```text
early stop epochs | 400
```

Verifier finding:

```text
Claim says early stop 460 epochs; table row says 400.
```

Why grounding matters:

```text
The verifier must map a prose hyperparameter claim to a key-value row in the
table.
```

## Use In Report

These cases illustrate three grounded verification capabilities:

```text
1. derived arithmetic from evidence rows
2. row/column and key-value lookup
3. metadata/scope alignment
```

They should be presented as examples of V2/V3 MVP behavior, not as evidence
that the full M3 problem is solved.
