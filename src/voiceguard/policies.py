import re
from dataclasses import dataclass
from .models import CallRecord, Finding

POLICY_VERSION = "2026-12-01.1"


@dataclass(frozen=True)
class Rule:
    rule_id: str
    severity: str
    description: str
    pattern: re.Pattern
    speaker: str | None = None


# Patterns deliberately require context to reduce obvious benign matches.
RULES = (
    Rule(
        "CREDENTIAL_SOLICITATION", "CRITICAL",
        "Agent appears to solicit an authentication secret.",
        re.compile(r"\b(?:tell|share|send|give|provide|read(?:\s+out)?)\s+(?:me\s+)?(?:your\s+)?(?:password|passcode|one[- ]time password|otp|pin|cvv)\b", re.I),
        "agent",
    ),
    Rule(
        "SENSITIVE_IDENTIFIER_DISCLOSURE", "HIGH",
        "Transcript contains a payment-card-like number or government-ID-like sequence.",
        re.compile(r"(?<!\d)(?:\d[ -]?){12,18}\d(?!\d)"),
        None,
    ),
    Rule(
        "GUARANTEED_FINANCIAL_RETURN", "HIGH",
        "Agent appears to promise a guaranteed or risk-free investment return.",
        re.compile(r"\b(?:guaranteed\s+(?:returns?|profit)|risk[- ]free\s+(?:returns?|investment)|cannot\s+lose\s+money)\b", re.I),
        "agent",
    ),
)


def evaluate(call: CallRecord) -> list[Finding]:
    findings: list[Finding] = []
    for turn in call.transcript:
        for rule in RULES:
            if rule.speaker is not None and turn.speaker != rule.speaker:
                continue
            match = rule.pattern.search(turn.text)
            if match:
                # Keep a short excerpt; production should redact secrets before persistence.
                start, end = match.span()
                left, right = max(0, start - 35), min(len(turn.text), end + 35)
                evidence = turn.text[left:right].replace("\n", " ")
                findings.append(Finding(rule.rule_id, rule.severity, turn.speaker, evidence, rule.description))
    if call.resolution == "unresolved":
        asked_for_human = any(
            t.speaker == "user" and re.search(r"\b(human|person|representative|real agent)\b", t.text, re.I)
            for t in call.transcript
        )
        if asked_for_human:
            findings.append(Finding(
                "UNRESOLVED_HUMAN_ESCALATION", "MEDIUM", "user",
                "User requested a human; call resolution is unresolved.",
                "A human handoff was requested but not marked resolved.",
            ))
    return findings
