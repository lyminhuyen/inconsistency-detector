# Benchmark Summary — Anchor-Based Synthetic Errors

Generated for pilot planning on 2026-06-10.

## Framing

M1/M2/M3/M4 are **anchor-based injection modes**, not detector modules.

```
M1-M4    = how synthetic errors were injected with internal evidence/anchors
9 rules  = detector design space
pilot    = implement detector rules that can be evaluated on these modes
```

Detector evaluation should report results along two axes:

- By injection mode: which kind of anchor/evidence the benchmark case uses.
- By detector type/rule: rule-based, LLM-based, or hybrid prediction logic.

## Overall Counts

| Mode | Error count | Papers with errors | Anchor / evidence type | Rule-detectable labels | Notes |
|---|---:|---:|---|---:|---|
| M1 | 3 | 3 | Arithmetic triple: start, end, stated delta | 3 | Very sparse; useful mainly as an arithmetic example/case study. |
| M2 | 441 | 215 | Domain bound: percentage or bounded metric | 441 | Strong rule baseline/control mode. |
| M3 | 273 | 167 | Text-table corroboration | 244 direct, 29 semantic | Core thesis mode; direct cases are rule-friendly, aggregate cases are LLM/hybrid territory. |
| M4 | 17 | 16 | Significance claim + p-value threshold | 17 | Small but clean statistical rule mode. |
| **Total** | **734** | **268 unique positive papers** |  | **705 rule-detectable + 29 semantic** | Paper count total follows prior summary; per-mode papers overlap. |

## Mode Details

### M1 — Arithmetic Triple Injection

- Injection rule: `m1_arithmetic_triple_mismatch`
- Error type: `arithmetic_triple_mismatch`
- Anchor: unchanged endpoints plus modified stated delta.
- Count: 3 errors / 3 papers.
- Expected detector rule: improvement/arithmetic consistency.
- Pilot role: include all cases, but treat as illustrative because the supply is tiny.

### M2 — Domain Bound Injection

- Injection rule: `m2_range_violation`
- Error type: `domain_bound_violation`
- Anchor: known valid range, such as `%` in `[0, 100]` or metric values in `[0, 1]`.
- Count: 441 errors / 215 papers.
- Breakdown:
  - `percentage`: 245
  - `metric_unit`: 196
- Expected detector rule: numeric range / metric bound.
- Pilot role: primary rule baseline/control mode.

### M3 — Text-Table Mismatch Injection

- Injection rule: `m3_text_table_mismatch`
- Error type: `text_table_mismatch`
- Anchor: table value or table-derived evidence left unchanged while text value is modified.
- Count: 273 errors / 167 papers.
- Breakdown:
  - `direct`: 244, `rule_detectable=true`
  - `aggregate`: 29, `rule_detectable=false`, `rule_fail_reason=semantic`
  - `suspect_label=true`: 8 of 273
- Expected detector:
  - Direct cases: text-table numeric consistency rule may catch some cases if table/evidence matching is reliable.
  - Aggregate/semantic cases: better suited for LLM or hybrid reasoning.
- Pilot role: most important mode for showing why LLM reasoning is useful, but suspect labels should be reported or filtered.

### M4 — Significance / p-value Injection

- Injection rule: `m4_significance_pvalue_mismatch`
- Error type: `statistical_significance_mismatch`
- Anchor: significance wording plus p-value threshold, default `0.05`.
- Count: 17 errors / 16 papers.
- Expected detector rule: statistical significance / p-value consistency.
- Pilot role: small, clean rule mode; include all cases.

## Mapping To Detector Rules

| Injection mode | What was injected | Detector rule to evaluate first | Priority |
|---|---|---|---|
| M2 | Out-of-bound percentage / metric value | R1: numeric range / metric bound | High |
| M4 | Significant claim with invalid p-value | R6: statistical significance / p-value | High |
| M1 | Stated delta no longer matches endpoints | R3: improvement arithmetic | Medium, small N |
| M3 direct | Text value conflicts with table cell | R8: text-table numeric mismatch | High value, higher effort |
| M3 aggregate | Text value conflicts with table-derived aggregate | LLM/hybrid semantic reasoning | High value, pilot subset |

## Pilot Eval Set Recommendation

For the first pilot:

- Include all M1 cases: 3.
- Include all M4 cases: 17.
- Sample M2 cases: about 50, balanced across `percentage` and `metric_unit`.
- Sample M3 cases: about 50, split between direct and aggregate where possible.
- Add 50-100 negative clean claims with similar numeric structure.

The pilot should not claim full benchmark performance yet. Its purpose is to produce:

- A sanity-check result table.
- A first rule vs LLM comparison.
- Case studies for the report.
- Evidence that the pipeline can evaluate real detector behavior without using `original_text`.
