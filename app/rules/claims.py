from __future__ import annotations

from typing import Any

from app.models import AdCopyInput, Finding
from app.rules.base import Rule, contains_phrase, field_label, present_text_fields


class ClaimsRule(Rule):
    def name(self) -> str:
        return "claims"

    def evaluate(self, ad: AdCopyInput, config: dict[str, Any]) -> list[Finding]:
        claims = [str(item) for item in (config.get("banned_claims") or []) if str(item).strip()]
        if not claims:
            return []

        targets: list[tuple[str, str]] = present_text_fields(ad)
        if ad.cta and ad.cta.strip():
            targets.append(("cta", ad.cta))

        findings: list[Finding] = []
        for field, text in targets:
            hits = [claim for claim in claims if contains_phrase(text, claim)]
            if not hits:
                continue
            quoted = ", ".join(f'"{claim}"' for claim in hits)
            plural = "" if len(hits) == 1 else "s"
            label = field_label(field).lower()
            findings.append(
                Finding(
                    rule=self.name(),
                    severity="error",
                    message=f"Banned claim{plural} in {label}: {quoted}.",
                    field=field,
                )
            )
        return findings
