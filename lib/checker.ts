import rulesConfig from "@/config/rules.json";
import { fieldCounts, optionalText } from "@/lib/helpers";
import { RULE_RUNNERS } from "@/lib/rules";
import type {
  AdCopyInput,
  CheckResult,
  Finding,
  RulesConfig,
  Verdict,
} from "@/lib/types";

const config = rulesConfig as RulesConfig;

function resolveVerdict(findings: Finding[]): Verdict {
  if (findings.some((f) => f.severity === "error")) return "BLOCK";
  if (findings.some((f) => f.severity === "warning")) return "FIX";
  return "PASS";
}

function summarize(findings: Finding[]) {
  return {
    errors: findings.filter((f) => f.severity === "error").length,
    warnings: findings.filter((f) => f.severity === "warning").length,
    info: findings.filter((f) => f.severity === "info").length,
  };
}

export function checkAdCopy(raw: AdCopyInput): CheckResult {
  const ad: AdCopyInput = {
    platform: (raw.platform || "").trim().toLowerCase(),
    primary_text: optionalText(raw.primary_text),
    headline: optionalText(raw.headline),
    description: optionalText(raw.description),
    cta: optionalText(raw.cta),
  };

  if (!config.platforms.includes(ad.platform)) {
    const message = !ad.platform
      ? `Platform is required. Use: ${config.platforms.join(", ")}.`
      : `Unsupported platform "${ad.platform}". Use: ${config.platforms.join(", ")}.`;
    const findings: Finding[] = [
      {
        rule: "platform",
        severity: "error",
        message,
        field: "platform",
      },
    ];
    return {
      verdict: "BLOCK",
      platform: ad.platform,
      findings,
      summary: summarize(findings),
      meta: { counts: fieldCounts(ad), rules_run: 0 },
    };
  }

  const findings = RULE_RUNNERS.flatMap((run) => run(ad, config));
  return {
    verdict: resolveVerdict(findings),
    platform: ad.platform,
    findings,
    summary: summarize(findings),
    meta: { counts: fieldCounts(ad), rules_run: RULE_RUNNERS.length },
  };
}

export function getRulesConfig(): RulesConfig {
  return config;
}
