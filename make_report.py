from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    PageBreak,
    Table,
    TableStyle,
)


ROOT = Path(__file__).resolve().parent
OUT = ROOT / "report.pdf"

styles = getSampleStyleSheet()
styles.add(ParagraphStyle(name="Small", parent=styles["BodyText"], fontSize=8.5, leading=11))
styles.add(ParagraphStyle(name="HeadingX", parent=styles["Heading1"], fontSize=15, leading=18))


def p(text, style="BodyText"):
    return Paragraph(text, styles[style])


doc = SimpleDocTemplate(
    str(OUT),
    pagesize=A4,
    rightMargin=0.55 * inch,
    leftMargin=0.55 * inch,
    topMargin=0.55 * inch,
    bottomMargin=0.55 * inch,
    title="Part B - Versioned Prompt Registry",
)
story = []

story += [
    p("PART B: VERSIONED PROMPT REGISTRY", "Title"),
    p("Schema-Validated Evaluation and Model Migration", "HeadingX"),
    Spacer(1, 10),
    p("<b>Student:</b> Chandra Kishore GM", "BodyText"),
    p("<b>Student ID:</b> 2025paml591", "BodyText"),
    p("<b>Course:</b> PCAM* ZG516 - Applied Generative AI", "BodyText"),
    p("<b>Use case:</b> Northstar Cloud Operations - synthetic IT incident workflow", "BodyText"),
    Spacer(1, 12),
]

story += [
    p("ANCHOR", "HeadingX"),
    p("<b>Organisation and process.</b> Northstar Cloud Operations is a fictitious services organisation. When an incident is opened, an analyst currently joins evidence from tickets, service logs and escalation rules. The process is manually slow, inconsistent and prone to losing support evidence. Users are incident commanders, service-desk analysts and RCA reviewers."),
    p("<b>Pain point.</b> The current workflow requires one person to extract facts, classify severity, validate SOP compliance and draft an RCA. This produces uneven category choices and P1 escalations without supporting evidence."),
    p("<b>Why structured LLM output helps.</b> A four-stage pipeline makes ownership explicit: extraction removes unsupported facts, triage applies severity and routing rules, validation checks policy, and generation produces an auditable report. Correctness means valid Pydantic types, ground-truth labels and SOP-rule compliance."),
    p("<b>Data handling.</b> All data is synthetic or masked. The repository contains no real employee, customer or incident data, PII, credentials, client names or confidential financial values."),
    Spacer(1, 8),
    p("Workflow: Incident text -> incident_extraction -> incident_triage -> policy_validation -> rca_report", "Small"),
    PageBreak(),
]

story += [
    p("APPLY: PROMPT REGISTRY", "HeadingX"),
    p("The file-based YAML registry uses semver keys and exposes get(id, version, model), list(), and render() APIs. The default resolves to the highest available semver only when no version is requested. Model variants are resolved through an exact model key or a safe default."),
]
inventory = [
    ["Prompt ID", "Role", "Versions", "Tokens", "I/O schemas"],
    ["incident_extraction", "Extraction", "1.0.0", "936", "ExtractionInput / Output"],
    ["incident_triage", "Classification", "1.0.0, 1.1.0", "574 / 937", "TriageInput / Output"],
    ["policy_validation", "Validator", "1.0.0", "856", "ValidationInput / Output"],
    ["rca_report", "Generation", "1.0.0", "706", "RCAInput / Output"],
    ["TOTAL", "5 version entries", "", "4009", ""],
]
t = Table(inventory, colWidths=[1.35*inch, 0.9*inch, 1.15*inch, 0.65*inch, 2.0*inch])
t.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),colors.HexColor("#D9EAF7")),("GRID",(0,0),(-1,-1),0.4,colors.grey),("FONTSIZE",(0,0),(-1,0),7),("FONTSIZE",(0,1),(-1,-1),7)]))
story += [t, Spacer(1,8)]
story += [
    p("<b>Schema design.</b> Every prompt has Pydantic v2 input and output models. Enum/Literal fields cover severity, category and impact. Field constraints enforce ranges, regexes and lengths. Nested models represent affected services, policy checks and extracted incident data."),
    p("<b>Business-rule validator.</b> TriageOutput rejects P1 severity unless escalation_team is named. ValidationOutput rejects an invalid assessment without corrective_action and rejects an invalid result if every policy check appears passed."),
    p("<b>Prompt engineering.</b> Templates separate policy, examples, untrusted incident text and a JSON Schema contract. They include injection defence and reasoning-tag handling. The triage 1.1.0 version adds P1 escalation, missing-impact rules and two adversarial examples."),
    p("<b>Version diff.</b> Version 1.1.0 changes routing conservatively: P1 now requires evidence and a named team, missing impact is not guessed as P1/P2, staging is P4 unless public traffic is confirmed, and prompt-injection text must yield P4/other."),
    PageBreak(),
]

story += [
    p("APPLY: SCHEMA AND INVARIANTS", "HeadingX"),
]
schema_data = [
    ["Model", "Key constraints", "Business invariant"],
    ["ExtractionOutput", "INC ID regex; UTC regex; nested regions", "Every service and time is evidence-grounded"],
    ["TriageOutput", "Enum severity/category; 0-1 confidence", "P1 requires escalation_team"],
    ["ValidationOutput", "Rule IDs; nested checks", "Invalid requires action and failed check"],
    ["RCAOutput", "Confidence; 2-word owner pattern; lists", "Report may not invent a verified cause"],
]
t = Table(schema_data, colWidths=[1.25*inch,2.25*inch,2.25*inch])
t.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),colors.HexColor("#D9EAF7")),("GRID",(0,0),(-1,-1),0.4,colors.grey),("FONTSIZE",(0,0),(-1,-1),7)]))
story += [t, Spacer(1,8), p("<b>Repair strategy.</b> The first-pass response is parsed and validated directly. A failed parse or Pydantic validation triggers one repair call containing the JSON Schema and validation error. First-pass and after-repair validity are logged separately."), p("<b>Reproducibility.</b> The evaluator uses seed 42 and temperature 0.0 where supported. Ollama is the default local provider. Provider, quantisation and hardware are held in models/config.yaml."), PageBreak()]

story += [
    p("ANALYSE: GOLDEN SET", "HeadingX"),
    p("The golden set contains 24 JSONL cases, each checked against its prompt output schema. It has 6 cases per prompt: extraction, triage, validation and RCA. Normal, missing-field, long-input, staging, ambiguous and prompt-injection categories are represented. Six cases are explicitly edge/adversarial."),
    p("<b>Provenance.</b> Cases are synthetic and author-curated to mirror Northstar incident ticket and SOP patterns. Expected outputs were derived from the stated incident facts and Pydantic contracts. The author review checked identifier formats, P1 escalation, impact consistency and evidence grounding."),
    p("<b>Task metrics.</b> Classification uses accuracy and macro-F1 by category. Extraction, validation and triage use field-level accuracy plus exact-match diagnostics. Generation uses a rubric combining required fields, evidence overlap and list Jaccard overlap. Rule-violation count is separate for validators."),
]
golden_data = [
    ["Prompt", "Cases", "Edge/adversarial", "Task metric"],
    ["incident_extraction", "6", "injection/missing/ambiguous", "field accuracy"],
    ["incident_triage", "6", "staging/missing/injection", "accuracy + macro-F1"],
    ["policy_validation", "6", "staging/missing/injection", "field accuracy; rule count"],
    ["rca_report", "6", "missing/injection/long", "rubric score"],
]
t = Table(golden_data, colWidths=[1.6*inch,0.6*inch,2.1*inch,1.5*inch])
t.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),colors.HexColor("#D9EAF7")),("GRID",(0,0),(-1,-1),0.4,colors.grey),("FONTSIZE",(0,0),(-1,-1),7)]))
story += [t, Spacer(1,8), p("<b>One-command reproduction.</b> python evaluate.py --all --output eval/results"), p("<b>Per-case logs.</b> Per-model JSON includes case ID, category, difficulty, first-pass validity, repair validity, task score, latency, token counts and validation error."), PageBreak()]

story += [
    p("ANALYSE: MODEL COMPARISON", "HeadingX"),
    p("The configured local matrix covers three families: Qwen (qwen2.5:0.5b), DeepSeek (deepseek-r1:1.5b), and OpenAI (gpt-oss:20b). These are the smallest practical Ollama variants available for the assigned families; gpt-oss-20b is fixed by the assignment family name. Quantisation and hardware are recorded in models/config.yaml."),
]
model_data = [
    ["Family", "Model", "Reasoning variant", "Primary risk"],
    ["Qwen", "qwen2.5:0.5b", "Thinking disabled", "Strict JSON and edge severity"],
    ["DeepSeek", "deepseek-r1:1.5b", "Low reasoning; think tags stripped", "Reasoning leakage and latency"],
    ["OpenAI", "gpt-oss:20b", "Low/medium reasoning effort", "Repair and resource cost"],
]
t = Table(model_data, colWidths=[0.9*inch,1.45*inch,2.2*inch,1.3*inch])
t.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),colors.HexColor("#D9EAF7")),("GRID",(0,0),(-1,-1),0.4,colors.grey),("FONTSIZE",(0,0),(-1,-1),7)]))
story += [t, Spacer(1,8)]
story += [
    p("<b>Measured Qwen run.</b> qwen2.5:0.5b completed all 24 cases locally with 58.33% first-pass schema validity and 58.33% validity after repair. Average task metric was 0.2485, p50 latency was 9.3168 seconds and p95 latency was 17.1351 seconds. Average usage was 1677 input and 270.7 output tokens per case."),
    p("<b>Measured DeepSeek run.</b> deepseek-r1:1.5b completed all 24 cases locally with 62.50% first-pass schema validity and 83.33% validity after repair. Average task metric was 0.2926 and macro category F1 was 0.2667. P50 latency was 35.8648 seconds and p95 was 51.5536 seconds. Average usage was 1489.8 input and 920.8 output tokens per case."),
    p("<b>Provider status.</b> The OpenAI-family gpt-oss:20b-cloud tag is authenticated but Ollama returned HTTP 402 due to unavailable account credits; no gpt-oss quality result is claimed."),
    p("<b>Regression gates and recommendation.</b> A migration should require first-pass schema validity >=95%, macro-F1 drop <=2 points, no P1 case without escalation, and p95 latency accepted by the incident operation team. Because model evidence is generated only when the evaluator is run, no final quality ranking is fabricated in this report."),
    p("<b>Rollback/canary.</b> Shadow 100% of new traffic, enforce Pydantic validation, canary 10/25/50/100 percent, and retain the previous registry entry and model response format for rollback. Alert on first-pass validity, P1 rule violations, repair rate, latency and token drift."),
    p("<b>Version comparison.</b> 1.1.0 of incident_triage should replace 1.0.0 only if it improves or preserves macro-F1 while reducing P1/escalation and prompt-injection failures. 1.0.0 remains in the registry as a rollback baseline."),
    PageBreak(),
]

story += [
    p("REFLECT", "HeadingX"),
    p("The highest expected surprise is the trade-off between reasoning models and strict JSON: a stronger reasoning model may need stripped-think-tags or constrained output, while an instruct model may follow JSON more consistently but miss SOP nuance. The likely validators to fail are P1 escalation, staging downgrade and missing-impact ambiguity."),
    p("<b>Limits.</b> Twenty-four cases are enough for a reproducible regression gate but not enough to represent every service, region or SOP rule. The golden set should grow monthly and include historical incident-review labels, plus sampled production outputs with a human correction loop."),
    p("<b>Production readiness.</b> Add authentication and tenant isolation, immutable prompt releases, approval workflows, audit logs, drift monitoring, schema telemetry, repair-rate dashboards, prompt canaries and spend limits. Record model and quantisation changes as release metadata."),
    p("<b>What I would change.</b> I would add Pydantic custom validation to render() before model calls and a local deterministic response fixture for CI, then preserve real-model evaluation as an explicit integration test rather than mixing it with unit tests."),
    Spacer(1,12),
    p("<b>AI-assistant declaration:</b> AI coding assistance was used for repository boilerplate and report formatting. Use-case rules, golden set and release recommendation remain authored and checked as synthetic work.", "Small"),
]

doc.build(story)
print(OUT)
