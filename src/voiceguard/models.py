from dataclasses import dataclass, asdict
from typing import Any


class InputValidationError(ValueError):
    pass


@dataclass(frozen=True)
class Turn:
    speaker: str
    text: str


@dataclass(frozen=True)
class CallRecord:
    call_id: str
    timestamp: str
    agent_id: str
    transcript: tuple[Turn, ...]
    resolution: str

    @classmethod
    def from_dict(cls, raw: Any) -> "CallRecord":
        if not isinstance(raw, dict):
            raise InputValidationError("record must be a JSON object")
        required = ("call_id", "timestamp", "agent_id", "transcript", "resolution")
        missing = [key for key in required if key not in raw]
        if missing:
            raise InputValidationError(f"missing required fields: {', '.join(missing)}")
        for key in ("call_id", "timestamp", "agent_id"):
            if not isinstance(raw[key], str) or not raw[key].strip():
                raise InputValidationError(f"{key} must be a non-empty string")
        if not isinstance(raw["resolution"], str) or raw["resolution"] not in {"resolved", "unresolved", "not_applicable"}:
            raise InputValidationError("resolution must be resolved, unresolved, or not_applicable")
        if not isinstance(raw["transcript"], list):
            raise InputValidationError("transcript must be a list")
        turns = []
        for index, item in enumerate(raw["transcript"]):
            if not isinstance(item, dict):
                raise InputValidationError(f"transcript[{index}] must be an object")
            speaker, text = item.get("speaker"), item.get("text")
            if not isinstance(speaker, str) or speaker not in {"agent", "user"}:
                raise InputValidationError(f"transcript[{index}].speaker must be agent or user")
            if not isinstance(text, str):
                raise InputValidationError(f"transcript[{index}].text must be a string")
            turns.append(Turn(speaker=speaker, text=text))
        return cls(raw["call_id"], raw["timestamp"], raw["agent_id"], tuple(turns), raw["resolution"])


@dataclass(frozen=True)
class Finding:
    rule_id: str
    severity: str
    speaker: str
    evidence: str
    description: str

    def to_dict(self):
        return asdict(self)
