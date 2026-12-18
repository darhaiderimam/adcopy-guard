from __future__ import annotations

from typing import Any, Optional

from app.models import AdCopyInput, Finding
from app.rules.base import TEXT_FIELDS, Rule, field_label, platform_name


class LimitsRule(Rule):
    def name(self) -> str:
        return "limits"

    def evaluate(self, ad: AdCopyInput, config: dict[str, Any]) -> list[Finding]:
        required = set(
            (config.get("required_fields") or {}).get(ad.platform) or []
        )
        platform_limits = (config.get("limits") or {}).get(ad.platform) or {}
        platform = platform_name(ad.platform)
        findings: list[Finding] = []

        for field in TEXT_FIELDS:
            raw = getattr(ad, field)
            text = raw or ""
            label = field_label(field)
            if field in required and not text.strip():
                findings.append(
                    Finding(
                        rule=self.name(),
                        severity="error",
                        message=f"{label} is required for {platform} ads.",
                        field=field,
                    )
                )
                continue
            if not text:
                continue

            spec = platform_limits.get(field) or {}
            if "hard" not in spec and "soft" not in spec:
                continue

            hard: Optional[int] = int(spec["hard"]) if "hard" in spec else None
            soft: Optional[int] = (
                int(spec["soft"]) if "soft" in spec else hard
            )
            length = len(text)

            if hard is not None and length > hard:
                findings.append(
                    Finding(
                        rule=self.name(),
                        severity="error",
                        message=(
                            f"{label} is {length} characters — over the "
                            f"{platform} hard limit of {hard}."
                        ),
                        field=field,
                    )
                )
            elif soft is not None and length > soft:
                hard_note = f" (hard limit {hard})" if hard is not None else ""
                findings.append(
                    Finding(
                        rule=self.name(),
                        severity="warning",
                        message=(
                            f"{label} is {length} characters — over the "
                            f"{platform} soft limit of {soft}{hard_note}."
                        ),
                        field=field,
                    )
                )

        return findings
