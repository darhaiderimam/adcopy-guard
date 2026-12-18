from __future__ import annotations

from typing import Any

from app.models import AdCopyInput, Finding
from app.rules.base import Rule, normalize_cta, platform_name


class CtaRule(Rule):
    def name(self) -> str:
        return "cta"

    def evaluate(self, ad: AdCopyInput, config: dict[str, Any]) -> list[Finding]:
        required = set(
            (config.get("required_fields") or {}).get(ad.platform) or []
        )
        allowed = [
            str(item)
            for item in ((config.get("ctas") or {}).get(ad.platform) or [])
            if str(item).strip()
        ]
        platform = platform_name(ad.platform)
        cta = ad.cta or ""

        if not cta.strip():
            if "cta" in required:
                return [
                    Finding(
                        rule=self.name(),
                        severity="error",
                        message=f"CTA is required for {platform} ads.",
                        field="cta",
                    )
                ]
            return []

        allowed_norm = {normalize_cta(item): item for item in allowed}
        if normalize_cta(cta) in allowed_norm:
            return []

        shown = " ".join(cta.split())
        if allowed:
            choices = ", ".join(allowed)
            message = (
                f'CTA "{shown}" is not allowed for {platform}. '
                f"Use one of: {choices}."
            )
        else:
            message = f'CTA "{shown}" is not allowed for {platform}.'

        return [
            Finding(
                rule=self.name(),
                severity="error",
                message=message,
                field="cta",
            )
        ]
