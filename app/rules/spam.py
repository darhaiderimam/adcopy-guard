from __future__ import annotations

from typing import Any

from app.models import AdCopyInput, Finding
from app.rules.base import Rule, contains_phrase, field_label, present_text_fields


class SpamPhraseRule(Rule):
    def name(self) -> str:
        return "spam_phrases"

    def evaluate(self, ad: AdCopyInput, config: dict[str, Any]) -> list[Finding]:
        spam_cfg = config.get("spam") or {}
        phrases = [str(item) for item in (spam_cfg.get("phrases") or []) if str(item).strip()]
        extreme_at = int(spam_cfg.get("extreme_at", 3))
        if not phrases:
            return []

        matched: list[tuple[str, list[str]]] = []
        seen: set[str] = set()
        unique = 0
        for field, text in present_text_fields(ad):
            hits = [phrase for phrase in phrases if contains_phrase(text, phrase)]
            if not hits:
                continue
            matched.append((field, hits))
            for phrase in hits:
                key = phrase.lower()
                if key not in seen:
                    seen.add(key)
                    unique += 1

        if not matched:
            return []

        extreme = unique >= extreme_at
        severity = "error" if extreme else "warning"
        extra = " Too many urgency phrases to ship." if extreme else ""
        findings: list[Finding] = []
        for field, hits in matched:
            quoted = ", ".join(f'"{phrase}"' for phrase in hits)
            plural = "" if len(hits) == 1 else "s"
            findings.append(
                Finding(
                    rule=self.name(),
                    severity=severity,
                    message=(
                        f"Spam or urgency phrase{plural} in "
                        f"{field_label(field).lower()}: {quoted}.{extra}"
                    ),
                    field=field,
                )
            )
        return findings
