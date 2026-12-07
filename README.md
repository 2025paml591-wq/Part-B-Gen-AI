# Part B: Versioned Prompt Registry

**Student:** Chandra Kishore GM  
**Student ID:** 2025paml591

Synthetic-but-realistic IT incident operations pipeline for the fictitious organisation
Northstar Cloud Operations. All data is anonymised and synthetic.

## Pipeline

`incident_extraction -> incident_triage -> policy_validation -> rca_report`

- 4 prompts, with 2 versions of `incident_triage`
- Pydantic v2 input/output schemas
- YAML prompt registry with semver metadata and model variants
- 24-case JSONL golden set with 6 edge/adversarial cases
- Reproducible cross-model evaluation

## Setup

```bash
python -m pip install -r requirements.txt
ollama pull qwen2.5:0.5b
ollama pull deepseek-r1:1.5b
ollama pull gpt-oss:20b-cloud
```

The three model names are allowed open-weight families. Ollama must expose
`http://localhost:11434`. For hosted OpenAI-compatible endpoints, edit
`models/config.yaml` and set `base_url` and `api_key_env`.

Current provider status:
- Qwen `qwen2.5:0.5b`: downloaded locally and evaluated.
- DeepSeek `deepseek-r1:1.5b`: downloaded locally and evaluated successfully.
- OpenAI `gpt-oss:20b-cloud`: open-weight remote Ollama model; requires `ollama signin`
  and available Ollama account credits. The local 20b download is not used.

## Run one model

```bash
python evaluate.py --model qwen2.5-0.5b --prompt-version 1.0.0
```

## Run the complete supported matrix

```bash
python evaluate.py --all --output eval/results
```

This command runs every prompt through each of the three configured open-weight
models, writes per-case logs and summary CSV/JSON files, and uses fixed seed 42
and temperature 0.0.

## Verify registry inventory

```bash
python token_count.py
```

## Repository map

- `registry/` - YAML prompts and registry API
- `schemas/` - Pydantic v2 I/O contracts
- `data/golden_set.jsonl` - ground-truth cases
- `eval/` - evaluator and metrics
- `models/config.yaml` - provider and model configuration
- `report.pdf` - eight-page-or-fewer report

## AI-assistant declaration

The repository boilerplate and initial test fixtures were generated with AI
coding assistance. The use case, organisation rules, golden-set labels and
analytical recommendations were author-defined and checked against synthetic
SOP expectations.
