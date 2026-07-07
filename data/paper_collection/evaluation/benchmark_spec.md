# Detectability-Aware Quantitative Inconsistency Benchmark

This file defines the benchmark, not the detector.

## Definition

```text
Benchmark = dataset + labels + evaluation protocol + metrics
```

Important correction:

```text
9 rule-base != benchmark
9 rule-base = error taxonomy / synthetic error generation rules / possible baseline logic
```

## Literature Gap

Current literature appears to cover neighboring tasks rather than the exact
benchmark target:

```text
Existing works either:
  - detect broad inconsistencies in scientific papers,
  - verify scientific claims against given evidence,
  - check statistical reports in narrow formats,
  - or align text/table numbers in financial documents.

However, document-wide numerical inconsistency detection inside scientific
papers remains under-defined.
```

This benchmark targets that missing formulation by packaging:

```text
claim/evidence inputs
hidden labels
detectability constraints
positive and negative examples
evaluation protocol
```

## Current Pilot Benchmark

```
┌────────────────────┬────────────────────────────────────────────────────────┐
│ Item               │ Current value                                          │
├────────────────────┼────────────────────────────────────────────────────────┤
│ Detector input      │ paper_collection/evaluation/pilot_eval_set.jsonl      │
│ Hidden labels       │ paper_collection/evaluation/pilot_eval_labels.jsonl   │
│ Total samples       │ 220                                                    │
│ Positive samples    │ 120                                                    │
│ Negative samples    │ 100                                                    │
│ Label level         │ Claim-level                                            │
│ Main metrics        │ Precision, Recall, F1                                  │
└────────────────────┴────────────────────────────────────────────────────────┘
```

## Detector Input Protocol

Detector may see:

```text
claim_text
paper_id
section_title
referenced_labels
evidence_table_ids
evidence_tables
values extracted from current claim
```

Detector must not see:

```text
original_text
original_value
gold label
source_error_id
injection rule answer
```

## Labels

Each label records:

```text
sample_id
paper_id
claim_id
is_inconsistent
label
error_type
injection_mode or negative_bucket
expected_detector_family
```

## Benchmark Groups

```
┌───────┬──────────────────────────────┬─────────────────────────────────────┐
│ Group │ Meaning                      │ Expected detector type              │
├───────┼──────────────────────────────┼─────────────────────────────────────┤
│ M1    │ Arithmetic mismatch           │ Rule/program arithmetic             │
│ M2    │ Domain/range violation        │ Rule/domain bound                   │
│ M3    │ Text-table or semantic mismatch│ LLM/evidence-grounded verifier     │
│ M4    │ Significance/p-value mismatch │ Rule/statistical check              │
│ NEG   │ Clean quantitative claims     │ Should not be flagged               │
└───────┴──────────────────────────────┴─────────────────────────────────────┘
```

M1-M4 are benchmark/error groups, not detector modules.

## Detectability Criterion

A positive sample is fair only if the inconsistency is detectable from the
current detector-visible document context.

Core question:

```text
If original_text is removed, can a human/LLM/rule find evidence from the current
claim/evidence that the number or interpretation is inconsistent?
```

If not, the case is oracle-only and should not be used as a primary positive
evaluation sample.

## Evaluation Protocol

All detectors should produce JSONL predictions with at least:

```json
{
  "sample_id": "...",
  "detected": true,
  "predicted_error_type": "text_table_mismatch",
  "confidence": 0.0,
  "findings": []
}
```

Metrics are computed overall and by benchmark group:

```text
TP, FP, FN, TN
Precision
Recall
F1
```

Required breakdowns:

```text
overall
by M1/M2/M3/M4/NEG
by expected detector family
clean false positives
table-linked clean false positives
```

## Current Baseline Results

```
┌─────────────────────────┬───────────┬────────┬──────┬───────────┬──────────┐
│ Detector                │ Precision │ Recall │ F1   │ M3 recall │ Clean FP │
├─────────────────────────┼───────────┼────────┼──────┼───────────┼──────────┤
│ Rule-only               │ 97.3%     │ 59.2%  │ 73.6%│ 8.0%      │ 2/100    │
│ Gemma LLM-direct        │ 77.9%     │ 44.2%  │ 56.4%│ 66.0%     │ 15/100   │
└─────────────────────────┴───────────┴────────┴──────┴───────────┴──────────┘
```

## Open Benchmark Risks

```
┌─────┬──────────────────────────────┬──────────────────────────────────────┐
│ ID  │ Risk                         │ Mitigation                           │
├─────┼──────────────────────────────┼──────────────────────────────────────┤
│ R1  │ Rule-generated circularity    │ Separate generator, baseline, metric │
│ R2  │ Oracle-only positives         │ Enforce detectability criterion      │
│ R3  │ Noisy M3 aggregate labels     │ Manual audit sample                  │
│ R4  │ Too few clean negatives       │ Expand clean claims later            │
│ R5  │ Retrieval vs reasoning mixed  │ Add evidence retrieval ablation      │
└─────┴──────────────────────────────┴──────────────────────────────────────┘
```

## Next Benchmark Work

```text
1. Keep pilot 220 frozen for V2/V3 ablation.
2. Add manual audit notes for a sample of FP/FN cases.
3. Add retrieval setting metadata if RAG/evidence retrieval is implemented.
4. Expand benchmark only after V2/V3 behavior is understood.
```
