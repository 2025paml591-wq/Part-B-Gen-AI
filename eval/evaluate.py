from __future__ import annotations

import argparse
import csv
import json
import statistics
import time
from pathlib import Path
from typing import Any

import httpx
import yaml
from pydantic import ValidationError

from eval.metrics import exact_match, field_accuracy, macro_f1, rubric_score
from registry.registry import PromptRegistry


ROOT = Path(__file__).resolve().parents[1]
registry = PromptRegistry()


def load_golden_set() -> list[dict[str, Any]]:
    path = ROOT / "data" / "golden_set.jsonl"
    with path.open(encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def load_model_config() -> dict[str, Any]:
    with (ROOT / "models" / "config.yaml").open(encoding="utf-8") as handle:
        return yaml.safe_load(handle)


def extract_json(text: str) -> dict[str, Any]:
    text = text.strip()
    text = text[text.find("{"): text.rfind("}") + 1] if "{" in text and "}" in text else text
    return json.loads(text)


def ollama_chat(config: dict[str, Any], prompt: str, params: dict[str, Any], seed: int) -> tuple[str, int, int]:
    payload = {
        "model": config["model"],
        "messages": [{"role": "user", "content": prompt}],
        "stream": False,
        "options": {
            "temperature": float(params.get("temperature", 0.0)),
            "num_predict": int(params.get("max_tokens", 512)),
            "seed": seed,
        },
    }
    response = httpx.post(f"{config['base_url'].rstrip('/')}/api/chat", json=payload, timeout=300)
    response.raise_for_status()
    body = response.json()
    message = body.get("message", {})
    text = message.get("content", "")
    prompt_eval = body.get("prompt_eval_count", 0)
    eval_count = body.get("eval_count", 0)
    return text, prompt_eval, eval_count


def provider_chat(config: dict[str, Any], prompt: str, params: dict[str, Any], seed: int) -> tuple[str, int, int]:
    if config["provider"] == "ollama":
        return ollama_chat(config, prompt, params, seed)
    raise RuntimeError(f"Unsupported provider: {config['provider']}")


def validate_output(entry: dict[str, Any], text: str) -> tuple[dict[str, Any] | None, str | None]:
    try:
        data = extract_json(text)
        output = entry["output_model"].model_validate(data)
        return output.model_dump(mode="json"), None
    except (json.JSONDecodeError, ValidationError, ValueError) as exc:
        return None, str(exc)


def repair_output(entry: dict[str, Any], bad_text: str, error: str) -> str:
    repair_prompt = (
        "The previous assistant response was invalid. Return repaired JSON only.\n"
        f"JSON Schema: {json.dumps(entry['output_model'].model_json_schema())}\n"
        f"Validation error: {error}\n"
        f"Invalid response: {bad_text[:3000]}"
    )
    return repair_prompt


def percentile(values: list[float], percentile: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    position = (len(ordered) - 1) * percentile
    lower = int(position)
    upper = min(lower + 1, len(ordered) - 1)
    fraction = position - lower
    return ordered[lower] * (1 - fraction) + ordered[upper] * fraction


def evaluate_model(model_name: str, triage_version: str, output_dir: Path) -> dict[str, Any]:
    model_config = load_model_config()[model_name]
    golden = load_golden_set()
    per_case = []
    classification_pairs = []
    metrics_by_prompt: dict[str, list[float]] = {}

    for case in golden:
        prompt_id = case["prompt_id"]
        version = triage_version if prompt_id == "incident_triage" else None
        entry = registry.get(prompt_id, version=version, model=model_name)
        variables = dict(case["input"])
        prompt = registry.render(entry, variables)
        params = dict(entry["default_params"])
        params.update(entry["model_variant"])

        start = time.perf_counter()
        raw, input_tokens, output_tokens = provider_chat(model_config, prompt, params, 42)
        elapsed = time.perf_counter() - start

        repaired = False
        parsed, error = validate_output(entry, raw)
        if parsed is None:
            repair_prompt = repair_output(entry, raw, error or "unknown")
            start_repair = time.perf_counter()
            raw_repair, repair_in, repair_out = provider_chat(model_config, repair_prompt, params, 42)
            elapsed += time.perf_counter() - start_repair
            repaired = True
            parsed, error = validate_output(entry, raw_repair)
            input_tokens += repair_in
            output_tokens += repair_out

        expected = case["expected"]
        task_metric = 0.0
        if entry["task_type"] == "classification":
            if parsed:
                task_metric = field_accuracy(parsed, expected)
                classification_pairs.append((str(parsed.get("category", "")), str(expected["category"])))
        elif entry["task_type"] == "extraction":
            if parsed:
                task_metric = field_accuracy(parsed, expected)
        elif entry["task_type"] == "validator":
            if parsed:
                task_metric = field_accuracy(parsed, expected)
        else:
            task_metric = rubric_score(parsed or {}, expected)

        rule_violations = 0
        if entry["task_type"] == "validator" and parsed:
            rule_violations = sum(1 for check in parsed.get("policy_checks", []) if not check["passed"] and check["rule_id"] not in {"SOP-001","SOP-002","SOP-003","SOP-004","SOP-005","SOP-006","SOP-007","SOP-008"})

        per_case.append({
            "model": model_name,
            "prompt_id": prompt_id,
            "prompt_version": entry["version"],
            "case_id": case["id"],
            "category": case["category"],
            "difficulty": case["difficulty"],
            "first_pass_valid": parsed is not None and not repaired,
            "after_repair_valid": parsed is not None,
            "repaired": repaired,
            "task_metric": round(task_metric, 4),
            "rule_violations": rule_violations,
            "latency_seconds": round(elapsed, 4),
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "raw_preview": (raw[:500] if raw else ""),
            "validation_error": error,
            "actual": parsed,
            "expected": expected,
        })
        metrics_by_prompt.setdefault(prompt_id, []).append(task_metric)

    first_pass = sum(row["first_pass_valid"] for row in per_case)
    after_repair = sum(row["after_repair_valid"] for row in per_case)
    latencies = [row["latency_seconds"] for row in per_case]
    macro_category_f1 = macro_f1(classification_pairs) if classification_pairs else None

    summary = {
        "model": model_name,
        "family": model_config["family"],
        "provider": model_config["provider"],
        "quantization": model_config["quantization"],
        "seed": 42,
        "temperature": 0.0,
        "case_count": len(per_case),
        "first_pass_schema_valid_rate": round(first_pass / len(per_case), 4),
        "after_repair_schema_valid_rate": round(after_repair / len(per_case), 4),
        "macro_category_f1": round(macro_category_f1, 4) if macro_category_f1 is not None else None,
        "average_task_metric": round(statistics.mean(row["task_metric"] for row in per_case), 4),
        "p50_latency": round(percentile(latencies, 0.50), 4),
        "p95_latency": round(percentile(latencies, 0.95), 4),
        "avg_input_tokens": round(statistics.mean(row["input_tokens"] for row in per_case), 1),
        "avg_output_tokens": round(statistics.mean(row["output_tokens"] for row in per_case), 1),
        "rule_violation_count": sum(row["rule_violations"] for row in per_case),
    }

    output_dir.mkdir(parents=True, exist_ok=True)
    model_safe = model_name.replace("/", "_")
    with (output_dir / f"{model_safe}_per_case.json").open("w", encoding="utf-8") as handle:
        json.dump(per_case, handle, indent=2)
    return summary


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", help="Configured model name")
    parser.add_argument("--all", action="store_true", help="Evaluate all configured models")
    parser.add_argument("--prompt-version", default=None, help="Incident triage semver override")
    parser.add_argument("--output", default=str(ROOT / "eval" / "results"))
    args = parser.parse_args()

    configs = load_model_config()
    names = list(configs) if args.all else ([args.model] if args.model else [])
    if not names:
        parser.error("Use --model <name> or --all")

    triage_version = args.prompt_version or "1.1.0"
    output_dir = Path(args.output)
    summaries = [evaluate_model(name, triage_version, output_dir) for name in names]

    csv_path = output_dir / "summary.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(summaries[0]))
        writer.writeheader()
        writer.writerows(summaries)
    with (output_dir / "summary.json").open("w", encoding="utf-8") as handle:
        json.dump(summaries, handle, indent=2)
    print(json.dumps(summaries, indent=2))
    print(f"Wrote {csv_path}")


if __name__ == "__main__":
    main()
