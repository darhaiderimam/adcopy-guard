from __future__ import annotations

import re
from abc import ABC, abstractmethod
from typing import Any

from app.models import AdCopyInput, Finding

TEXT_FIELDS = ("primary_text", "headline", "description")

_PLATFORM_NAMES = {
    "meta": "Meta",
    "google": "Google",
    "tiktok": "TikTok",
}

_FIELD_LABELS = {
    "primary_text": "Primary text",
    "headline": "Headline",
    "description": "Description",
    "cta": "CTA",
    "platform": "Platform",
}

_WS = re.compile(r"\s+")


class Rule(ABC):
    @abstractmethod
    def name(self) -> str:
        ...

    @abstractmethod
    def evaluate(self, ad: AdCopyInput, config: dict[str, Any]) -> list[Finding]:
        ...


def platform_name(platform: str) -> str:
    return _PLATFORM_NAMES.get(platform, platform or "this platform")


def field_label(field: str) -> str:
    return _FIELD_LABELS.get(field, field.replace("_", " ").title())


def present_text_fields(ad: AdCopyInput) -> list[tuple[str, str]]:
    found: list[tuple[str, str]] = []
    for field in TEXT_FIELDS:
        value = getattr(ad, field) or ""
        if value.strip():
            found.append((field, value))
    return found


def contains_phrase(text: str, phrase: str) -> bool:
    needle = phrase.strip().lower()
    if not needle:
        return False
    hay = text.lower()
    parts = _WS.split(needle)
    body = r"\s+".join(re.escape(part) for part in parts)
    if re.search(r"[0-9a-z]", needle):
        pattern = rf"(?<![0-9a-z]){body}(?![0-9a-z])"
    else:
        pattern = body
    return re.search(pattern, hay) is not None


def normalize_cta(value: str) -> str:
    return _WS.sub(" ", value.strip()).lower()
