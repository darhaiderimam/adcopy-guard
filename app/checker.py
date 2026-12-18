from __future__ import annotations

from pathlib import Path
from typing import Any, Optional

import yaml

from app.models import AdCopyInput, CheckResult, Finding
from app.rules import (
    CapsRatioRule,
    ClaimsRule,
    CtaRule,
    EmojiDensityRule,
    LimitsRule,
    SpamPhraseRule,
)
from app.rules.base import Rule

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG = ROOT / "config" / "rules.yaml"


def load_config(path: Optional[Path | str] = None) -> dict[str, Any]:
    config_path = Path(path) if path else DEFAULT_CONFIG
    with config_path.open(encoding="utf-8") as fh:
        data = yaml.safe_load(fh)
    if not isinstance(data, dict):
        raise ValueError(f"Invalid rules config at {config_path}")
    return data


def _optional_text(value: Any) -> Optional[str]:
    if value is None:
        return None
    text = str(value)
    if text.strip() == "":
        return None
    return text


class AdCopyChecker:
    def __init__(
        self,
        config: dict[str, Any],
        rules: Optional[list[Rule]] = None,
    ) -> None:
        self.config = config
        self.rules: list[Rule] = rules or [
            LimitsRule(),
            CtaRule(),
            ClaimsRule(),
            CapsRatioRule(),
            EmojiDensityRule(),
            SpamPhraseRule(),
        ]

    @classmethod
    def from_config_file(cls, path: Optional[Path | str] = None) -> AdCopyChecker:
        return cls(load_config(path))

    def check(self, ad: AdCopyInput) -> CheckResult:
        normalized = AdCopyInput(
            platform=(ad.platform or "").strip().lower(),
            primary_text=_optional_text(ad.primary_text),
            headline=_optional_text(ad.headline),
            description=_optional_text(ad.description),
            cta=_optional_text(ad.cta),
        )
        platforms = [str(item) for item in (self.config.get("platforms") or [])]
        if normalized.platform not in platforms:
            if not normalized.platform:
                message = f'Platform is required. Use: {", ".join(platforms)}.'
            else:
                message = (
                    f'Unsupported platform "{normalized.platform}". '
                    f'Use: {", ".join(platforms)}.'
                )
            return CheckResult(
                CheckResult.BLOCK,
                [
                    Finding(
                        rule="platform",
                        severity="error",
                        message=message,
                        field="platform",
                    )
                ],
                normalized.platform,
                self._meta(normalized, 0),
            )

        findings: list[Finding] = []
        for rule in self.rules:
            findings.extend(rule.evaluate(normalized, self.config))

        return CheckResult(
            self._resolve_verdict(findings),
            findings,
            normalized.platform,
            self._meta(normalized, len(self.rules)),
        )

    def check_payload(self, payload: dict[str, Any]) -> CheckResult:
        return self.check(
            AdCopyInput(
                platform=str(payload.get("platform") or ""),
                primary_text=_optional_text(payload.get("primary_text")),
                headline=_optional_text(payload.get("headline")),
                description=_optional_text(payload.get("description")),
                cta=_optional_text(payload.get("cta")),
            )
        )

    @staticmethod
    def _meta(ad: AdCopyInput, rules_run: int) -> dict[str, Any]:
        return {"counts": ad.counts(), "rules_run": rules_run}

    @staticmethod
    def _resolve_verdict(findings: list[Finding]) -> str:
        # Any error blocks the ad. Warnings need a fix. Otherwise it can ship.
        for finding in findings:
            if finding.severity == "error":
                return CheckResult.BLOCK
        for finding in findings:
            if finding.severity == "warning":
                return CheckResult.FIX
        return CheckResult.PASS
