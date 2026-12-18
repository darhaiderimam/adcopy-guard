from __future__ import annotations

import re
from typing import Any

from app.models import AdCopyInput, Finding
from app.rules.base import Rule, field_label, present_text_fields


class CapsRatioRule(Rule):
    def name(self) -> str:
        return "caps_ratio"

    def evaluate(self, ad: AdCopyInput, config: dict[str, Any]) -> list[Finding]:
        caps_cfg = config.get("caps") or {}
        max_ratio = float(caps_cfg.get("max_ratio", 0.4))
        min_letters = int(caps_cfg.get("min_letters", 10))
        findings: list[Finding] = []

        for field, text in present_text_fields(ad):
            letters = re.findall(r"[A-Za-z]", text)
            total = len(letters)
            if total < min_letters:
                continue
            upper = sum(1 for char in letters if char.isupper())
            ratio = upper / total
            if ratio <= max_ratio:
                continue
            findings.append(
                Finding(
                    rule=self.name(),
                    severity="warning",
                    message=(
                        f"{field_label(field)} is {ratio * 100:.0f}% ALL CAPS "
                        f"(keep under {max_ratio * 100:.0f}%)."
                    ),
                    field=field,
                )
            )
        return findings
