from __future__ import annotations

import re
from typing import Any

from app.models import AdCopyInput, Finding
from app.rules.base import Rule, field_label, present_text_fields

# Pictographs, emoticons, flags, dingbats, and a few symbols common in ads.
# Skin tones and variation selectors are stripped so one emoji stays one emoji.
_EMOJI_RE = re.compile(
    "["
    "\U0001F1E0-\U0001F1FF"
    "\U0001F300-\U0001F5FF"
    "\U0001F600-\U0001F64F"
    "\U0001F680-\U0001F6FF"
    "\U0001F700-\U0001F77F"
    "\U0001F780-\U0001F7FF"
    "\U0001F800-\U0001F8FF"
    "\U0001F900-\U0001F9FF"
    "\U0001FA00-\U0001FAFF"
    "\u2600-\u26FF"
    "\u2700-\u27BF"
    "\u2B50"
    "\u2B55"
    "\u203C"
    "\u2049"
    "]"
)
_EMOJI_SKIP = re.compile("[\U0001F3FB-\U0001F3FF\uFE0F\u200D]")


def emoji_count(text: str) -> int:
    return len(_EMOJI_RE.findall(_EMOJI_SKIP.sub("", text)))


class EmojiDensityRule(Rule):
    def name(self) -> str:
        return "emoji"

    def evaluate(self, ad: AdCopyInput, config: dict[str, Any]) -> list[Finding]:
        cfg = config.get("emoji") or {}
        max_count = int(cfg.get("max_count", 3))
        max_ratio = float(cfg.get("max_ratio", 0.12))
        min_chars = int(cfg.get("min_chars", 12))

        per_field: list[tuple[str, int, float, bool, bool]] = []
        for field, text in present_text_fields(ad):
            count = emoji_count(text)
            total = len(text)
            ratio = (count / total) if total else 0.0
            over_count = count > max_count
            over_ratio = total >= min_chars and ratio > max_ratio
            per_field.append((field, count, ratio, over_count, over_ratio))

        findings: list[Finding] = []
        flagged = False
        for field, count, ratio, over_count, over_ratio in per_field:
            if not over_count and not over_ratio:
                continue
            flagged = True
            label = field_label(field)
            if over_count:
                message = f"{label} has {count} emojis (limit {max_count})."
            else:
                message = (
                    f"{label} emoji density is {ratio * 100:.0f}% "
                    f"(keep under {max_ratio * 100:.0f}%)."
                )
            findings.append(
                Finding(
                    rule=self.name(),
                    severity="warning",
                    message=message,
                    field=field,
                )
            )

        total_count = sum(item[1] for item in per_field)
        if total_count > max_count and not flagged and per_field:
            field, count, _, _, _ = max(per_field, key=lambda item: item[1])
            findings.append(
                Finding(
                    rule=self.name(),
                    severity="warning",
                    message=(
                        f"Ad copy has {total_count} emojis across fields "
                        f"(limit {max_count})."
                    ),
                    field=field,
                )
            )
        return findings
