from __future__ import annotations

from typing import Any, Literal, Optional

from pydantic import BaseModel, Field

Severity = Literal["info", "warning", "error"]
Verdict = Literal["PASS", "FIX", "BLOCK"]


class AdCopyInput(BaseModel):
    platform: str
    primary_text: Optional[str] = None
    headline: Optional[str] = None
    description: Optional[str] = None
    cta: Optional[str] = None

    def counts(self) -> dict[str, int]:
        return {
            "primary_text": len(self.primary_text or ""),
            "headline": len(self.headline or ""),
            "description": len(self.description or ""),
        }


class Finding(BaseModel):
    rule: str
    severity: Severity
    message: str
    field: Optional[str] = None


class CheckRequest(BaseModel):
    platform: str = Field(..., description="meta, google, or tiktok")
    primary_text: Optional[str] = Field(
        default=None, description="Primary text or ad body"
    )
    headline: Optional[str] = None
    description: Optional[str] = None
    cta: Optional[str] = None


class FindingSummary(BaseModel):
    errors: int
    warnings: int
    info: int


class CheckResponse(BaseModel):
    verdict: Verdict
    platform: str
    findings: list[Finding] = Field(default_factory=list)
    summary: FindingSummary
    meta: dict[str, Any] = Field(default_factory=dict)


class CheckResult:
    PASS: Verdict = "PASS"
    FIX: Verdict = "FIX"
    BLOCK: Verdict = "BLOCK"

    def __init__(
        self,
        verdict: Verdict,
        findings: list[Finding],
        platform: str,
        meta: Optional[dict[str, Any]] = None,
    ) -> None:
        self.verdict = verdict
        self.findings = findings
        self.platform = platform
        self.meta = meta or {}

    def to_dict(self) -> dict[str, Any]:
        return {
            "verdict": self.verdict,
            "platform": self.platform,
            "findings": [finding.model_dump() for finding in self.findings],
            "summary": {
                "errors": sum(1 for f in self.findings if f.severity == "error"),
                "warnings": sum(1 for f in self.findings if f.severity == "warning"),
                "info": sum(1 for f in self.findings if f.severity == "info"),
            },
            "meta": self.meta,
        }
