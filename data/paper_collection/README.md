# Paper Collection Data Store

This directory stores datasets and generated artifacts for the paper verification pipeline.

Source code lives in:

```text
src/paper_verification/
```

Data and artifacts live here:

```text
metadata/          arXiv search/download metadata
pdf/               downloaded PDFs
source/            downloaded LaTeX sources
parsed_json/       parsed paper structure
claims/            extracted and filtered quantitative claims
synthetic_errors/  injected M1-M4 benchmark artifacts
evaluation/        eval sets, labels, benchmark specs, reports
grounding/         future Retrieve-Ground-Verify outputs
predictions/       ad-hoc detector predictions
model_runs/        organized model outputs
figures/           report and benchmark figures
```

Do not place source code in this directory.
