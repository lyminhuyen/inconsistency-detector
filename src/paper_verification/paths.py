"""Shared repository and data paths for the paper verification pipeline."""

from __future__ import annotations

from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[2]
DATA_ROOT = REPO_ROOT / "data" / "paper_collection"

METADATA_DIR = DATA_ROOT / "metadata"
PDF_DIR = DATA_ROOT / "pdf"
SOURCE_DIR = DATA_ROOT / "source"
PARSED_JSON_DIR = DATA_ROOT / "parsed_json"
CLAIMS_DIR = DATA_ROOT / "claims"
SYNTHETIC_ERRORS_DIR = DATA_ROOT / "synthetic_errors"
EVALUATION_DIR = DATA_ROOT / "evaluation"
GROUNDING_DIR = DATA_ROOT / "grounding"
PREDICTIONS_DIR = DATA_ROOT / "predictions"
MODEL_RUNS_DIR = DATA_ROOT / "model_runs"
FIGURES_DIR = DATA_ROOT / "figures"
