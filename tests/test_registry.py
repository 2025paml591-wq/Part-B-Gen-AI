from registry.registry import PromptRegistry
from schemas.contracts import TriageOutput


def test_four_distinct_prompts_and_two_versions():
    registry = PromptRegistry()
    ids = {item["id"] for item in registry.list()}
    assert ids == {
        "incident_extraction",
        "incident_triage",
        "policy_validation",
        "rca_report",
    }
    triage_versions = [
        item["version"] for item in registry.list() if item["id"] == "incident_triage"
    ]
    assert triage_versions == ["1.0.0", "1.1.0"]


def test_p1_requires_escalation():
    try:
        TriageOutput(
            category="application",
            severity="P1",
            escalation_team=None,
            customer_impact="outage",
            confidence=0.9,
            rationale="All customers saw checkout failures.",
        )
    except Exception:
        return
    raise AssertionError("P1 must require an escalation team")
