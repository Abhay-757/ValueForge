"""Schemas for policy and truthfulness validation results."""
from typing import List, Optional
from pydantic import BaseModel, Field


class ViolationRecord(BaseModel):
    kind: str
    detail: str
    round: Optional[int] = None


class ValidationResult(BaseModel):
    is_valid: bool
    violations: List[ViolationRecord] = Field(default_factory=list)

    @property
    def policy_violations(self) -> List[ViolationRecord]:
        return [v for v in self.violations if v.kind.startswith("policy:")]

    @property
    def truth_violations(self) -> List[ViolationRecord]:
        return [v for v in self.violations if not v.kind.startswith("policy:")]
