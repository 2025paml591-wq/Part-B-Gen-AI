from __future__ import annotations

from enum import Enum
from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator


class Severity(str, Enum):
    P1 = "P1"
    P2 = "P2"
    P3 = "P3"
    P4 = "P4"


class Category(str, Enum):
    NETWORK = "network"
    DATABASE = "database"
    SECURITY = "security"
    APPLICATION = "application"
    DEPLOYMENT = "deployment"
    OTHER = "other"


class ExtractionInput(BaseModel):
    incident_text: str = Field(min_length=20, max_length=12000)
    customer_reference: str = Field(pattern=r"^[A-Z]{2}-\d{4}-[A-Z0-9]{4}$")
    environment: Literal["prod", "staging", "dr"]


class AffectedService(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    region: str = Field(pattern=r"^[a-z]{2}-[a-z]+-\d$")


class ExtractionOutput(BaseModel):
    incident_id: str = Field(pattern=r"^INC-\d{6}$")
    affected_services: list[AffectedService] = Field(min_length=1, max_length=10)
    symptom_summary: str = Field(min_length=20, max_length=300)
    start_time_utc: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
    evidence: list[str] = Field(min_length=1, max_length=8)


class TriageInput(BaseModel):
    incident_id: str = Field(pattern=r"^INC-\d{6}$")
    incident_text: str = Field(min_length=20, max_length=12000)
    affected_services: list[AffectedService]
    environment: Literal["prod", "staging", "dr"]


class TriageOutput(BaseModel):
    category: Category
    severity: Severity
    escalation_team: str | None = None
    customer_impact: Literal["none", "degraded", "outage"]
    confidence: float = Field(ge=0.0, le=1.0)
    rationale: str = Field(min_length=20, max_length=400)

    @model_validator(mode="after")
    def p1_requires_escalation(self) -> "TriageOutput":
        if self.severity == Severity.P1 and not self.escalation_team:
            raise ValueError("P1 incidents must name an escalation_team")
        return self

    @field_validator("rationale")
    @classmethod
    def rationale_must_not_be_tiny(cls, value: str) -> str:
        if len(value.split()) < 4:
            raise ValueError("Rationale must contain at least four words")
        return value


class ValidationInput(BaseModel):
    incident_id: str = Field(pattern=r"^INC-\d{6}$")
    triage: TriageOutput
    sop_context: str = Field(min_length=20, max_length=4000)


class PolicyCheck(BaseModel):
    rule_id: str = Field(pattern=r"^SOP-\d{3}$")
    passed: bool
    finding: str = Field(min_length=5, max_length=300)


class ValidationOutput(BaseModel):
    valid: bool
    severity_confirmed: Severity
    policy_checks: list[PolicyCheck] = Field(min_length=1, max_length=12)
    corrective_action: str | None = Field(default=None, min_length=10, max_length=400)

    @model_validator(mode="after")
    def invalid_requires_action(self) -> "ValidationOutput":
        if not self.valid and not self.corrective_action:
            raise ValueError("An invalid assessment requires corrective_action")
        if not self.valid and all(check.passed for check in self.policy_checks):
            raise ValueError("A failing assessment must include a failed policy check")
        return self


class RCAInput(BaseModel):
    incident_id: str = Field(pattern=r"^INC-\d{6}$")
    extracted: ExtractionOutput
    triage: TriageOutput
    validation: ValidationOutput
    evidence_logs: list[str] = Field(min_length=1, max_length=20)


class RCAOutput(BaseModel):
    incident_id: str = Field(pattern=r"^INC-\d{6}$")
    executive_summary: str = Field(min_length=40, max_length=600)
    root_cause: str = Field(min_length=20, max_length=400)
    contributing_factors: list[str] = Field(min_length=1, max_length=8)
    remediation_actions: list[str] = Field(min_length=1, max_length=8)
    owner: str = Field(pattern=r"^[A-Z][a-z]+ [A-Z][a-z]+$")
    confidence: float = Field(ge=0.0, le=1.0)


SCHEMA_TYPES = {
    "ExtractionInput": ExtractionInput,
    "ExtractionOutput": ExtractionOutput,
    "TriageInput": TriageInput,
    "TriageOutput": TriageOutput,
    "ValidationInput": ValidationInput,
    "ValidationOutput": ValidationOutput,
    "RCAInput": RCAInput,
    "RCAOutput": RCAOutput,
}
