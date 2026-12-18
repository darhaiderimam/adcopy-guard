import {
  TEXT_FIELDS,
  containsPhrase,
  fieldLabel,
  normalizeCta,
  platformName,
  presentTextFields,
} from "@/lib/helpers";
import type {
  AdCopyInput,
  Finding,
  RulesConfig,
  TextField,
} from "@/lib/types";

const EMOJI_RE =
  /[\u{1F1E0}-\u{1F1FF}\u{1F300}-\u{1F5FF}\u{1F600}-\u{1F64F}\u{1F680}-\u{1F6FF}\u{1F700}-\u{1F77F}\u{1F780}-\u{1F7FF}\u{1F800}-\u{1F8FF}\u{1F900}-\u{1F9FF}\u{1FA00}-\u{1FAFF}\u{2600}-\u{26FF}\u{2700}-\u{27BF}\u{2B50}\u{2B55}\u{203C}\u{2049}]/gu;
const EMOJI_SKIP = /[\u{1F3FB}-\u{1F3FF}\u{FE0F}\u{200D}]/gu;

function emojiCount(text: string): number {
  return (text.replace(EMOJI_SKIP, "").match(EMOJI_RE) ?? []).length;
}

export function runLimits(ad: AdCopyInput, config: RulesConfig): Finding[] {
  const required = new Set(config.required_fields[ad.platform] ?? []);
  const platformLimits = config.limits[ad.platform] ?? {};
  const platform = platformName(ad.platform);
  const findings: Finding[] = [];

  for (const field of TEXT_FIELDS) {
    const text = ad[field] ?? "";
    const label = fieldLabel(field);
    if (required.has(field) && !text.trim()) {
      findings.push({
        rule: "limits",
        severity: "error",
        message: `${label} is required for ${platform} ads.`,
        field,
      });
      continue;
    }
    if (!text) continue;

    const spec = platformLimits[field as TextField];
    if (!spec || (spec.hard == null && spec.soft == null)) continue;

    const hard = spec.hard;
    const soft = spec.soft ?? hard;
    const length = text.length;

    if (hard != null && length > hard) {
      findings.push({
        rule: "limits",
        severity: "error",
        message: `${label} is ${length} characters — over the ${platform} hard limit of ${hard}.`,
        field,
      });
    } else if (soft != null && length > soft) {
      const hardNote = hard != null ? ` (hard limit ${hard})` : "";
      findings.push({
        rule: "limits",
        severity: "warning",
        message: `${label} is ${length} characters — over the ${platform} soft limit of ${soft}${hardNote}.`,
        field,
      });
    }
  }

  return findings;
}

export function runCta(ad: AdCopyInput, config: RulesConfig): Finding[] {
  const required = new Set(config.required_fields[ad.platform] ?? []);
  const allowed = (config.ctas[ad.platform] ?? []).filter((item) => item.trim());
  const platform = platformName(ad.platform);
  const cta = ad.cta ?? "";

  if (!cta.trim()) {
    if (required.has("cta")) {
      return [
        {
          rule: "cta",
          severity: "error",
          message: `CTA is required for ${platform} ads.`,
          field: "cta",
        },
      ];
    }
    return [];
  }

  const allowedNorm = new Map(
    allowed.map((item) => [normalizeCta(item), item] as const),
  );
  if (allowedNorm.has(normalizeCta(cta))) return [];

  const shown = cta.trim().replace(/\s+/g, " ");
  const message = allowed.length
    ? `CTA "${shown}" is not allowed for ${platform}. Use one of: ${allowed.join(", ")}.`
    : `CTA "${shown}" is not allowed for ${platform}.`;

  return [
    {
      rule: "cta",
      severity: "error",
      message,
      field: "cta",
    },
  ];
}

export function runClaims(ad: AdCopyInput, config: RulesConfig): Finding[] {
  const claims = config.banned_claims.filter((c) => c.trim());
  if (!claims.length) return [];

  const targets: Array<[string, string]> = [...presentTextFields(ad)];
  if (ad.cta?.trim()) targets.push(["cta", ad.cta]);

  const findings: Finding[] = [];
  for (const [field, text] of targets) {
    const hits = claims.filter((claim) => containsPhrase(text, claim));
    if (!hits.length) continue;
    const quoted = hits.map((c) => `"${c}"`).join(", ");
    const plural = hits.length === 1 ? "" : "s";
    findings.push({
      rule: "claims",
      severity: "error",
      message: `Banned claim${plural} in ${fieldLabel(field).toLowerCase()}: ${quoted}.`,
      field: field as Finding["field"],
    });
  }
  return findings;
}

export function runCaps(ad: AdCopyInput, config: RulesConfig): Finding[] {
  const maxRatio = config.caps.max_ratio;
  const minLetters = config.caps.min_letters;
  const findings: Finding[] = [];

  for (const [field, text] of presentTextFields(ad)) {
    const letters = text.match(/[A-Za-z]/g) ?? [];
    if (letters.length < minLetters) continue;
    const upper = letters.filter((c) => c === c.toUpperCase()).length;
    const ratio = upper / letters.length;
    if (ratio <= maxRatio) continue;
    findings.push({
      rule: "caps_ratio",
      severity: "warning",
      message: `${fieldLabel(field)} is ${Math.round(ratio * 100)}% ALL CAPS (keep under ${Math.round(maxRatio * 100)}%).`,
      field,
    });
  }
  return findings;
}

export function runEmoji(ad: AdCopyInput, config: RulesConfig): Finding[] {
  const { max_count, max_ratio, min_chars } = config.emoji;
  const perField: Array<{
    field: TextField;
    count: number;
    ratio: number;
    overCount: boolean;
    overRatio: boolean;
  }> = [];

  for (const [field, text] of presentTextFields(ad)) {
    const count = emojiCount(text);
    const total = text.length;
    const ratio = total ? count / total : 0;
    perField.push({
      field,
      count,
      ratio,
      overCount: count > max_count,
      overRatio: total >= min_chars && ratio > max_ratio,
    });
  }

  const findings: Finding[] = [];
  let flagged = false;
  for (const item of perField) {
    if (!item.overCount && !item.overRatio) continue;
    flagged = true;
    const label = fieldLabel(item.field);
    findings.push({
      rule: "emoji",
      severity: "warning",
      message: item.overCount
        ? `${label} has ${item.count} emojis (limit ${max_count}).`
        : `${label} emoji density is ${Math.round(item.ratio * 100)}% (keep under ${Math.round(max_ratio * 100)}%).`,
      field: item.field,
    });
  }

  const totalCount = perField.reduce((sum, item) => sum + item.count, 0);
  if (totalCount > max_count && !flagged && perField.length) {
    const worst = perField.reduce((a, b) => (a.count >= b.count ? a : b));
    findings.push({
      rule: "emoji",
      severity: "warning",
      message: `Ad copy has ${totalCount} emojis across fields (limit ${max_count}).`,
      field: worst.field,
    });
  }
  return findings;
}

export function runSpam(ad: AdCopyInput, config: RulesConfig): Finding[] {
  const phrases = config.spam.phrases.filter((p) => p.trim());
  const extremeAt = config.spam.extreme_at;
  if (!phrases.length) return [];

  const matched: Array<[string, string[]]> = [];
  const seen = new Set<string>();
  let unique = 0;

  for (const [field, text] of presentTextFields(ad)) {
    const hits = phrases.filter((phrase) => containsPhrase(text, phrase));
    if (!hits.length) continue;
    matched.push([field, hits]);
    for (const phrase of hits) {
      const key = phrase.toLowerCase();
      if (!seen.has(key)) {
        seen.add(key);
        unique += 1;
      }
    }
  }

  if (!matched.length) return [];

  const extreme = unique >= extremeAt;
  const severity = extreme ? "error" : "warning";
  const extra = extreme ? " Too many urgency phrases to ship." : "";

  return matched.map(([field, hits]) => ({
    rule: "spam_phrases",
    severity: severity as Finding["severity"],
    message: `Spam or urgency phrase${hits.length === 1 ? "" : "s"} in ${fieldLabel(field).toLowerCase()}: ${hits.map((h) => `"${h}"`).join(", ")}.${extra}`,
    field: field as Finding["field"],
  }));
}

export const RULE_RUNNERS = [
  runLimits,
  runCta,
  runClaims,
  runCaps,
  runEmoji,
  runSpam,
] as const;
