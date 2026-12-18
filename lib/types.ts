export type Platform = "meta" | "google" | "tiktok";
export type Verdict = "PASS" | "FIX" | "BLOCK";
export type Severity = "info" | "warning" | "error";
export type TextField = "primary_text" | "headline" | "description";
export type FieldName = TextField | "cta" | "platform";

export interface AdCopyInput {
  platform: string;
  primary_text?: string | null;
  headline?: string | null;
  description?: string | null;
  cta?: string | null;
}

export interface Finding {
  rule: string;
  severity: Severity;
  message: string;
  field?: FieldName | null;
}

export interface CheckResult {
  verdict: Verdict;
  platform: string;
  findings: Finding[];
  summary: { errors: number; warnings: number; info: number };
  meta: {
    counts: Record<string, number>;
    rules_run: number;
  };
}

export interface LimitSpec {
  soft?: number;
  hard?: number;
}

export interface RulesConfig {
  platforms: string[];
  limits: Record<string, Partial<Record<TextField, LimitSpec>>>;
  required_fields: Record<string, string[]>;
  ctas: Record<string, string[]>;
  banned_claims: string[];
  caps: { max_ratio: number; min_letters: number };
  emoji: { max_count: number; max_ratio: number; min_chars: number };
  spam: { extreme_at: number; phrases: string[] };
}
