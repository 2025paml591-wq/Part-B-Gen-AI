from __future__ import annotations

import importlib
from pathlib import Path
from typing import Any

import yaml
from jinja2 import StrictUndefined, Template

from schemas.contracts import SCHEMA_TYPES


class PromptRegistry:
    def __init__(self, registry_dir: str | Path | None = None) -> None:
        if registry_dir is None:
            registry_dir = Path(__file__).resolve().parent / "prompts"
        self.registry_dir = Path(registry_dir)
        self._entries: dict[tuple[str, str], dict[str, Any]] = {}
        self._load()

    def _load(self) -> None:
        for path in sorted(self.registry_dir.glob("*.yaml")):
            raw = yaml.safe_load(path.read_text(encoding="utf-8"))
            key = (raw["id"], raw["version"])
            raw["_path"] = str(path)
            self._entries[key] = raw

    def get(self, prompt_id: str, version: str | None = None, model: str | None = None) -> dict[str, Any]:
        if version:
            entry = self._entries.get((prompt_id, version))
        else:
            matches = [e for (pid, _), e in self._entries.items() if pid == prompt_id]
            entry = max(matches, key=lambda e: tuple(map(int, e["version"].split(".")))) if matches else None
        if entry is None:
            raise KeyError(f"Prompt {prompt_id}@{version or 'latest'} not found")

        entry = dict(entry)
        entry["model_variant"] = {}
        if model:
            variants = entry.get("model_variants", {})
            entry["model_variant"] = variants.get(model, variants.get("default", {}))
        entry["input_model"] = SCHEMA_TYPES[entry["input_schema"]]
        entry["output_model"] = SCHEMA_TYPES[entry["output_schema"]]
        return entry

    def list(self) -> list[dict[str, Any]]:
        return [
            {
                "id": entry["id"],
                "version": entry["version"],
                "owner": entry["owner"],
                "task_type": entry["task_type"],
            }
            for entry in sorted(self._entries.values(), key=lambda e: (e["id"], e["version"]))
        ]

    def render(self, entry: dict[str, Any], variables: dict[str, Any]) -> str:
        validated = entry["input_model"].model_validate(variables)
        rendered_vars = dict(validated.model_dump(mode="json"))
        rendered_vars["output_json_schema"] = entry["output_model"].model_json_schema()
        template = Template(entry["template"], undefined=StrictUndefined)
        return template.render(**rendered_vars)
