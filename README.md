# Quantitative Inconsistency Detection in Scientific Papers

Master's thesis workspace for Lý Minh Uyên.

## Current Framing

The project is currently framed as:

```text
Evidence-grounded quantitative consistency verification
```

Working method name:

```text
Retrieve-Ground-Verify
```

The goal is to detect quantitative inconsistencies in scientific paper results
using evidence available inside the current paper, not by comparing against an
oracle original version.

## Core Contributions

```
┌─────┬─────────────────────────────────────┬──────────────────────────────┐
│ ID  │ Contribution                         │ Output                       │
├─────┼─────────────────────────────────────┼──────────────────────────────┤
│ C1  │ Detectability-aware benchmark        │ eval set + labels + protocol │
│ C2  │ Evidence-grounded verifier           │ structured verifier method   │
│ C3  │ Ablation across detector variants    │ rule/direct/structured/hybrid│
└─────┴─────────────────────────────────────┴──────────────────────────────┘
```

## Repository Layout

```
src/paper_verification/
├── data/           # crawl, download, LaTeX parsing
├── claims/         # numerical claim extraction and filtering
├── benchmark/      # synthetic injection and pilot eval set construction
├── grounding/      # claim-evidence grounding schema and extraction
├── detectors/      # rule, LLM-direct, API, future grounded/hybrid verifiers
└── evaluation/     # prediction evaluation and audits
```

Run code through the organized submodules under `src/paper_verification/`.
The old `src/paper_collection/` package name is no longer used.

Runtime data and generated outputs are local-only for now:

```
data/paper_collection/pdf/
data/paper_collection/source/
data/paper_collection/parsed_json/
data/paper_collection/metadata/
data/paper_collection/claims/
data/paper_collection/predictions/
data/paper_collection/model_runs/* raw outputs
data/paper_collection/evaluation/
data/paper_collection/synthetic_errors/
data/paper_collection/grounding/
```

## Current Status

```
┌─────────────────────────────┬────────────────────────────────────────────────┐
│ Component                   │ Current status                                  │
├─────────────────────────────┼────────────────────────────────────────────────┤
│ Fair pilot benchmark         │ Done: 220 samples, labels separated from input │
│ Rule baseline                │ Done: R1, R3, R6 MVP                           │
│ LLM direct baseline          │ Done: Gemma 4 E2B IT Q4 on 220 samples         │
│ MiMo API baseline            │ Scaffold done, blocked by 401 auth             │
│ Grounded verifier            │ Not done                                       │
│ True hybrid detector         │ Not done                                       │
│ RAG/evidence retrieval       │ Discussed, not implemented                     │
└─────────────────────────────┴────────────────────────────────────────────────┘
```

Current pilot evidence:

```
┌─────────────────────────┬───────────┬────────┬──────┬───────────┐
│ Detector                │ Precision │ Recall │ F1   │ M3 recall │
├─────────────────────────┼───────────┼────────┼──────┼───────────┤
│ V0 Rule-only            │ 97.3%     │ 59.2%  │ 73.6%│ 8.0%      │
│ V1 Gemma LLM-direct     │ 77.9%     │ 44.2%  │ 56.4%│ 66.0%     │
└─────────────────────────┴───────────┴────────┴──────┴───────────┘
```

## Important Notes

Do not claim the current Gemma run is Chain-of-Thought or a true hybrid
detector. It is an LLM-direct structured JSON baseline.

Do not call the rule base itself a benchmark. The benchmark is the packaged eval
set, hidden labels, protocol, and metrics.

Project memory, journals, diagrams, report drafts, and generated visuals are
kept local and are not part of this repository snapshot.
