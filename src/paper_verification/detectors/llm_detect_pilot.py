#!/usr/bin/env python3
"""Run an Ollama LLM detector on the pilot benchmark set.

The input is `pilot_eval_set.jsonl`, which deliberately excludes gold labels and
oracle fields. Each prediction is written in the same JSONL shape used by the
pilot evaluator.
"""

from __future__ import annotations

import argparse
import json
import re
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any


DEFAULT_INPUT = Path("data/paper_collection/evaluation/pilot_eval_set.jsonl")
DEFAULT_OUTPUT = Path("data/paper_collection/predictions/llama32_pilot_predictions.jsonl")
DEFAULT_MODEL = "llama3.2:latest"
OLLAMA_GENERATE_URL = "http://127.0.0.1:11434/api/generate"


SYSTEM_INSTRUCTION = """You are evaluating a scientific paper result claim.
Your job is to detect quantitative inconsistency using only the claim text and
the provided evidence tables. Do not assume access to the original unmodified
paper or hidden labels.

Return strict JSON with this schema:
{
  "detected": true or false,
  "predicted_error_type": "text_table_mismatch" | "arithmetic_mismatch" | "domain_bound_violation" | "statistical_significance_mismatch" | "unsupported_numeric_claim" | null,
  "confidence": number from 0 to 1,
  "findings": [
    {
      "evidence": "short evidence from claim/table",
      "reasoning": "short explanation"
    }
  ]
}

Detection guidance:
- Mark detected=true only when the current document itself provides evidence of
  an inconsistency.
- If a number merely looks surprising but no internal evidence contradicts it,
  mark detected=false.
- Basic mathematical/domain constraints count as internal evidence. For example:
  a percentage above 100%, a negative sample count, or an F1/accuracy/precision/
  recall/AUC value above 1.0 when reported as a decimal should be detected even
  if no table is provided.
- Text-table mismatch means the claim reports a value/ranking/difference that
  conflicts with the supplied table.
- Arithmetic mismatch means the claim's stated change/delta is inconsistent
  with the numbers in the same claim.
- Domain bound violation means values violate basic numeric constraints, such
  as percentages outside [0, 100] or bounded metrics above 1.0 when reported as
  decimals.
- Statistical significance mismatch means the prose interpretation conflicts
  with a reported p-value threshold.
"""


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    with path.open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")


def compact_table(table: dict[str, Any], max_chars: int) -> str:
    text = table.get("table_text") or ""
    if len(text) > max_chars:
        text = text[:max_chars].rstrip() + "\n[truncated]"
    caption = table.get("caption") or ""
    label = table.get("label") or ""
    table_id = table.get("table_id") or ""
    return f"table_id: {table_id}\nlabel: {label}\ncaption: {caption}\n{text}".strip()


def build_prompt(row: dict[str, Any], max_table_chars: int) -> str:
    tables = row.get("evidence_tables") or []
    if tables:
        evidence = "\n\n".join(compact_table(table, max_table_chars) for table in tables)
    else:
        evidence = "No evidence table is provided for this claim."

    referenced = row.get("referenced_labels")
    if isinstance(referenced, list):
        referenced_text = ", ".join(str(item) for item in referenced)
    else:
        referenced_text = "none"

    return f"""{SYSTEM_INSTRUCTION}

Sample metadata:
- sample_id: {row.get("sample_id")}
- paper_id: {row.get("paper_id")}
- section_title: {row.get("section_title")}
- referenced_labels: {referenced_text}

Claim text:
{row.get("claim_text", "")}

Evidence tables:
{evidence}
"""


def call_ollama(model: str, prompt: str, temperature: float, timeout: int) -> str:
    payload = {
        "model": model,
        "prompt": prompt,
        "stream": False,
        "format": "json",
        "options": {
            "temperature": temperature,
            "num_ctx": 8192,
        },
    }
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        OLLAMA_GENERATE_URL,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as response:
        result = json.loads(response.read().decode("utf-8"))
    return result.get("response", "")


def parse_response(raw: str) -> dict[str, Any]:
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", raw, flags=re.DOTALL)
        if not match:
            raise
        parsed = json.loads(match.group(0))

    detected = bool(parsed.get("detected"))
    predicted_type = parsed.get("predicted_error_type")
    if not detected:
        predicted_type = None

    try:
        confidence = float(parsed.get("confidence", 0.0))
    except (TypeError, ValueError):
        confidence = 0.0
    confidence = max(0.0, min(1.0, confidence))

    findings = parsed.get("findings")
    if not isinstance(findings, list):
        findings = []

    return {
        "detected": detected,
        "predicted_error_type": predicted_type,
        "confidence": confidence,
        "findings": findings,
    }


def existing_ids(path: Path) -> set[str]:
    if not path.exists():
        return set()
    return {row["sample_id"] for row in load_jsonl(path)}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run Ollama LLM detector on pilot benchmark.")
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--only-group", action="append", default=[])
    parser.add_argument("--temperature", type=float, default=0.0)
    parser.add_argument("--timeout", type=int, default=180)
    parser.add_argument("--max-table-chars", type=int, default=6000)
    parser.add_argument("--resume", action="store_true")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    rows = load_jsonl(args.input)
    if args.only_group:
        wanted = set(args.only_group)
        rows = [
            row
            for row in rows
            if row.get("benchmark_group") in wanted or row.get("benchmark_subgroup") in wanted
        ]
    if args.limit is not None:
        rows = rows[: args.limit]

    done = existing_ids(args.output) if args.resume else set()
    predictions = load_jsonl(args.output) if args.resume and args.output.exists() else []

    for index, row in enumerate(rows, start=1):
        sample_id = row["sample_id"]
        if sample_id in done:
            continue

        prompt = build_prompt(row, args.max_table_chars)
        started = time.time()
        try:
            raw = call_ollama(args.model, prompt, args.temperature, args.timeout)
            parsed = parse_response(raw)
            prediction = {
                "sample_id": sample_id,
                "claim_id": row.get("claim_id"),
                "paper_id": row.get("paper_id"),
                "detector": f"ollama_{args.model}",
                "detected": parsed["detected"],
                "predicted_error_type": parsed["predicted_error_type"],
                "confidence": parsed["confidence"],
                "findings": parsed["findings"],
                "latency_seconds": round(time.time() - started, 3),
            }
        except (json.JSONDecodeError, urllib.error.URLError, TimeoutError) as exc:
            prediction = {
                "sample_id": sample_id,
                "claim_id": row.get("claim_id"),
                "paper_id": row.get("paper_id"),
                "detector": f"ollama_{args.model}",
                "detected": False,
                "predicted_error_type": None,
                "confidence": 0.0,
                "findings": [],
                "error": str(exc),
                "latency_seconds": round(time.time() - started, 3),
            }

        predictions.append(prediction)
        write_jsonl(args.output, predictions)
        print(
            f"[{index}/{len(rows)}] {sample_id}: "
            f"detected={prediction['detected']} "
            f"type={prediction['predicted_error_type']} "
            f"conf={prediction['confidence']}"
        )

    print(f"Wrote {len(predictions)} predictions to {args.output}")


if __name__ == "__main__":
    main()
