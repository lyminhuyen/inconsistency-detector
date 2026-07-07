#!/usr/bin/env python3
"""Run a Xiaomi MiMo OpenAI-compatible detector on the pilot benchmark set.

The API key is read from the `MIMO_API_KEY` environment variable. Do not put API
keys in command-line arguments or checked-in files.
"""

from __future__ import annotations

import argparse
import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

try:
    from .llm_detect_pilot import build_prompt, existing_ids, load_jsonl, parse_response, write_jsonl
except ImportError:
    from llm_detect_pilot import build_prompt, existing_ids, load_jsonl, parse_response, write_jsonl


DEFAULT_INPUT = Path("data/paper_collection/evaluation/pilot_eval_set.jsonl")
DEFAULT_OUTPUT = Path("data/paper_collection/model_runs/mimo_v25_pro/predictions.jsonl")
DEFAULT_MODEL = "mimo-v2.5-pro"
DEFAULT_BASE_URL = "https://token-plan-sgp.xiaomimimo.com/v1/chat/completions"


def call_mimo(
    *,
    api_key: str,
    auth_mode: str,
    base_url: str,
    model: str,
    prompt: str,
    temperature: float,
    max_tokens: int,
    timeout: int,
) -> tuple[str, dict[str, Any]]:
    payload = {
        "model": model,
        "messages": [
            {
                "role": "user",
                "content": prompt,
            }
        ],
        "temperature": temperature,
        "max_completion_tokens": max_tokens,
        "response_format": {"type": "json_object"},
        "stream": False,
    }
    data = json.dumps(payload).encode("utf-8")
    headers = {"Content-Type": "application/json"}
    if auth_mode == "bearer":
        headers["Authorization"] = f"Bearer {api_key}"
    elif auth_mode == "api-key":
        headers["api-key"] = api_key
    else:
        raise ValueError(f"Unsupported auth mode: {auth_mode}")

    req = urllib.request.Request(
        base_url,
        data=data,
        headers=headers,
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as response:
        result = json.loads(response.read().decode("utf-8"))

    choices = result.get("choices") or []
    if not choices:
        raise ValueError("MiMo response did not include choices.")
    message = choices[0].get("message") or {}
    content = message.get("content") or ""
    return content, result.get("usage") or {}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run Xiaomi MiMo detector on pilot benchmark.")
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL)
    parser.add_argument("--auth-mode", choices=["api-key", "bearer"], default="api-key")
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--only-group", action="append", default=[])
    parser.add_argument("--temperature", type=float, default=0.0)
    parser.add_argument("--max-tokens", type=int, default=800)
    parser.add_argument("--timeout", type=int, default=180)
    parser.add_argument("--max-table-chars", type=int, default=6000)
    parser.add_argument("--resume", action="store_true")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    api_key = os.environ.get("MIMO_API_KEY")
    if not api_key:
        raise SystemExit("Missing MIMO_API_KEY environment variable.")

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
            raw, usage = call_mimo(
                api_key=api_key,
                auth_mode=args.auth_mode,
                base_url=args.base_url,
                model=args.model,
                prompt=prompt,
                temperature=args.temperature,
                max_tokens=args.max_tokens,
                timeout=args.timeout,
            )
            parsed = parse_response(raw)
            prediction = {
                "sample_id": sample_id,
                "claim_id": row.get("claim_id"),
                "paper_id": row.get("paper_id"),
                "detector": f"mimo_{args.model}",
                "detected": parsed["detected"],
                "predicted_error_type": parsed["predicted_error_type"],
                "confidence": parsed["confidence"],
                "findings": parsed["findings"],
                "usage": usage,
                "latency_seconds": round(time.time() - started, 3),
            }
        except (json.JSONDecodeError, urllib.error.URLError, TimeoutError, ValueError) as exc:
            prediction = {
                "sample_id": sample_id,
                "claim_id": row.get("claim_id"),
                "paper_id": row.get("paper_id"),
                "detector": f"mimo_{args.model}",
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
