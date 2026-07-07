# Paper Verification Source Layout

Code is grouped by research-pipeline role:

```text
data/           crawl, download, and parse paper sources
claims/         extract and filter quantitative claims
benchmark/      inject synthetic errors and build eval sets
grounding/      claim-evidence grounding schema and extraction
detectors/      rule, LLM-direct, API, grounded, and hybrid detectors
evaluation/     score predictions and audit errors
```

Run modules directly from their pipeline group, for example:

```bash
python3 src/paper_verification/detectors/rule_based_detect_errors.py
python3 src/paper_verification/evaluation/evaluate_pilot_predictions.py
```

The next method work should live under:

```text
detectors/      grounded verifier and hybrid verifier
```
