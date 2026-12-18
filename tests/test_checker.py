from __future__ import annotations

import json
from pathlib import Path

from app.checker import AdCopyChecker
from app.models import AdCopyInput, CheckResult

ROOT = Path(__file__).resolve().parents[1]
PASS_COPY = {
    "platform": "meta",
    "primary_text": "Spring jackets are back. Free shipping on orders over $50 this week.",
    "headline": "New spring styles",
    "description": "Shop the edit",
    "cta": "Shop Now",
}


def _load(name: str) -> dict:
    return json.loads((ROOT / "examples" / name).read_text(encoding="utf-8"))


def _meta(**overrides: str | None) -> AdCopyInput:
    data: dict[str, str | None] = dict(PASS_COPY)
    data.update(overrides)
    return AdCopyInput(**data)


class TestAdCopyChecker:
    def setup_method(self) -> None:
        self.checker = AdCopyChecker.from_config_file()

    def test_config_limits_match_spec(self) -> None:
        limits = self.checker.config["limits"]
        assert limits["meta"]["primary_text"] == {"soft": 125, "hard": 2200}
        assert limits["meta"]["headline"] == {"soft": 27, "hard": 40}
        assert limits["meta"]["description"] == {"soft": 27, "hard": 30}
        assert limits["google"]["headline"] == {"soft": 30, "hard": 30}
        assert limits["google"]["description"] == {"soft": 90, "hard": 90}
        assert limits["tiktok"]["primary_text"] == {"soft": 80, "hard": 100}
        assert limits["tiktok"]["headline"] == {"soft": 20, "hard": 40}

    def test_meta_pass(self) -> None:
        result = self.checker.check(_meta())
        assert result.verdict == CheckResult.PASS
        assert result.findings == []
        data = result.to_dict()
        assert data["summary"] == {"errors": 0, "warnings": 0, "info": 0}
        assert data["meta"]["rules_run"] == 6
        assert data["meta"]["counts"]["headline"] == len(PASS_COPY["headline"])

    def test_example_files(self) -> None:
        passed = self.checker.check_payload(_load("meta_pass.json"))
        blocked = self.checker.check_payload(_load("meta_block.json"))
        assert passed.verdict == CheckResult.PASS
        assert blocked.verdict == CheckResult.BLOCK
        assert blocked.to_dict()["summary"]["errors"] >= 1

    def test_platform_case_insensitive(self) -> None:
        payload = dict(PASS_COPY)
        payload["platform"] = "Meta"
        payload["cta"] = "shop now"
        result = self.checker.check_payload(payload)
        assert result.platform == "meta"
        assert result.verdict == CheckResult.PASS

    def test_soft_limit_is_fix(self) -> None:
        result = self.checker.check(_meta(headline="h" * 28))
        assert result.verdict == CheckResult.FIX
        findings = [f for f in result.findings if f.rule == "limits"]
        assert len(findings) == 1
        assert findings[0].severity == "warning"
        assert findings[0].field == "headline"
        assert "soft limit" in findings[0].message

    def test_hard_limit_is_block(self) -> None:
        result = self.checker.check(_meta(headline="h" * 41))
        assert result.verdict == CheckResult.BLOCK
        findings = [f for f in result.findings if f.rule == "limits"]
        assert len(findings) == 1
        assert findings[0].severity == "error"
        assert "hard limit" in findings[0].message

    def test_primary_at_hard_limit_is_still_over_soft(self) -> None:
        result = self.checker.check(_meta(primary_text="p" * 2200))
        assert result.verdict == CheckResult.FIX
        assert any(f.field == "primary_text" and f.severity == "warning" for f in result.findings)

        over = self.checker.check(_meta(primary_text="p" * 2201))
        assert over.verdict == CheckResult.BLOCK
        limit_findings = [
            f for f in over.findings if f.rule == "limits" and f.field == "primary_text"
        ]
        assert len(limit_findings) == 1
        assert limit_findings[0].severity == "error"

    def test_exact_soft_limit_passes(self) -> None:
        result = self.checker.check(_meta(primary_text="p" * 125))
        assert result.verdict == CheckResult.PASS

    def test_empty_required_fields_block(self) -> None:
        result = self.checker.check_payload({"platform": "meta"})
        assert result.verdict == CheckResult.BLOCK
        fields = {f.field for f in result.findings if f.severity == "error"}
        assert {"primary_text", "headline", "cta"} <= fields

    def test_invalid_cta_blocks(self) -> None:
        result = self.checker.check(_meta(cta="Buy Immediately"))
        assert result.verdict == CheckResult.BLOCK
        assert any(f.rule == "cta" and f.severity == "error" for f in result.findings)

    def test_banned_claim_blocks(self) -> None:
        result = self.checker.check(_meta(description="Risk-free"))
        assert result.verdict == CheckResult.BLOCK
        assert any(
            f.rule == "claims" and f.field == "description" and "risk-free" in f.message
            for f in result.findings
        )

    def test_hash_one_claim_blocks(self) -> None:
        result = self.checker.check(
            _meta(primary_text="We are the #1 shop for spring jackets in town.")
        )
        assert result.verdict == CheckResult.BLOCK
        assert any("#1" in f.message for f in result.findings)

    def test_cure_does_not_match_inside_other_words(self) -> None:
        result = self.checker.check(
            _meta(primary_text="Secure checkout for the spring jacket drop this week.")
        )
        assert result.verdict == CheckResult.PASS
        assert not any(f.rule == "claims" for f in result.findings)

    def test_caps_ratio_is_warning(self) -> None:
        result = self.checker.check(
            _meta(primary_text="SAVE ON YOUR NEXT ORDER WITH FREE SHIPPING THIS WEEK ONLY")
        )
        assert result.verdict == CheckResult.FIX
        assert any(f.rule == "caps_ratio" and f.severity == "warning" for f in result.findings)
        assert not any(f.severity == "error" for f in result.findings)

    def test_emoji_count_is_warning(self) -> None:
        result = self.checker.check(
            _meta(primary_text="New jackets this week " + ("🔥" * 4))
        )
        assert result.verdict == CheckResult.FIX
        assert any(f.rule == "emoji" and "4 emojis" in f.message for f in result.findings)

    def test_single_spam_phrase_is_fix(self) -> None:
        result = self.checker.check(
            _meta(primary_text="Act now to see the spring jackets in store this week.")
        )
        assert result.verdict == CheckResult.FIX
        spam = [f for f in result.findings if f.rule == "spam_phrases"]
        assert len(spam) == 1
        assert spam[0].severity == "warning"

    def test_extreme_spam_is_block(self) -> None:
        result = self.checker.check(
            _meta(
                primary_text=(
                    "Act now. Click here. Limited time only on the spring jacket drop."
                )
            )
        )
        assert result.verdict == CheckResult.BLOCK
        assert any(
            f.rule == "spam_phrases" and f.severity == "error" for f in result.findings
        )

    def test_error_overrides_warning(self) -> None:
        result = self.checker.check(
            _meta(primary_text="Act now " + ("p" * 30), headline="h" * 41)
        )
        assert result.verdict == CheckResult.BLOCK
        assert any(f.severity == "warning" for f in result.findings)
        assert any(f.severity == "error" for f in result.findings)

    def test_google_pass_and_hard_limit(self) -> None:
        clean = self.checker.check(
            AdCopyInput(
                platform="google",
                headline="Trail running shoes",
                description="d" * 90,
            )
        )
        assert clean.verdict == CheckResult.PASS

        blocked = self.checker.check(
            AdCopyInput(
                platform="google",
                headline="h" * 31,
                description="Lightweight shoes for daily miles.",
            )
        )
        assert blocked.verdict == CheckResult.BLOCK
        assert any(f.field == "headline" and "hard limit" in f.message for f in blocked.findings)

    def test_google_rejects_cta_outside_allow_list(self) -> None:
        result = self.checker.check(
            AdCopyInput(
                platform="google",
                headline="Trail running shoes",
                description="Lightweight daily trainers for wet roads.",
                cta="Watch More",
            )
        )
        assert result.verdict == CheckResult.BLOCK
        assert any(f.rule == "cta" for f in result.findings)

    def test_google_ignores_primary_text_length(self) -> None:
        result = self.checker.check(
            AdCopyInput(
                platform="google",
                primary_text="g" * 500,
                headline="Trail shoes",
                description="Daily trainers for wet roads.",
            )
        )
        assert result.verdict == CheckResult.PASS
        assert not any(f.rule == "limits" for f in result.findings)

    def test_tiktok_soft_and_hard(self) -> None:
        soft = self.checker.check(
            AdCopyInput(
                platform="tiktok",
                primary_text="t" * 90,
                cta="Download",
            )
        )
        assert soft.verdict == CheckResult.FIX
        assert any(f.severity == "warning" and f.field == "primary_text" for f in soft.findings)

        hard = self.checker.check(
            AdCopyInput(
                platform="tiktok",
                primary_text="New trail shoes for wet roads.",
                headline="h" * 41,
                cta="Shop now",
            )
        )
        assert hard.verdict == CheckResult.BLOCK

        headline_soft = self.checker.check(
            AdCopyInput(
                platform="tiktok",
                primary_text="New trail shoes for wet roads.",
                headline="h" * 21,
                cta="Shop now",
            )
        )
        assert headline_soft.verdict == CheckResult.FIX

    def test_unsupported_platform(self) -> None:
        result = self.checker.check_payload({"platform": "sms", "primary_text": "Hello"})
        assert result.verdict == CheckResult.BLOCK
        assert result.findings[0].rule == "platform"
        assert result.to_dict()["meta"]["rules_run"] == 0

    def test_payload_shape(self) -> None:
        data = self.checker.check(_meta()).to_dict()
        assert set(data) == {"verdict", "platform", "findings", "summary", "meta"}
        assert set(data["summary"]) == {"errors", "warnings", "info"}
        assert set(data["meta"]) == {"counts", "rules_run"}
        assert set(data["meta"]["counts"]) == {"primary_text", "headline", "description"}
