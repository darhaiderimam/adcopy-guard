import type { AdCopyInput, FieldName, TextField } from "@/lib/types";

export const TEXT_FIELDS: TextField[] = [
  "primary_text",
  "headline",
  "description",
];

const PLATFORM_NAMES: Record<string, string> = {
  meta: "Meta",
  google: "Google",
  tiktok: "TikTok",
};

const FIELD_LABELS: Record<string, string> = {
  primary_text: "Primary text",
  headline: "Headline",
  description: "Description",
  cta: "CTA",
  platform: "Platform",
};

export function platformName(platform: string): string {
  return PLATFORM_NAMES[platform] ?? (platform || "this platform");
}

export function fieldLabel(field: FieldName | string): string {
  return (
    FIELD_LABELS[field] ??
    field.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase())
  );
}

export function optionalText(value: unknown): string | null {
  if (value == null) return null;
  const text = String(value);
  return text.trim() === "" ? null : text;
}

export function presentTextFields(ad: AdCopyInput): Array<[TextField, string]> {
  const found: Array<[TextField, string]> = [];
  for (const field of TEXT_FIELDS) {
    const value = ad[field] ?? "";
    if (value.trim()) found.push([field, value]);
  }
  return found;
}

export function normalizeCta(value: string): string {
  return value.trim().replace(/\s+/g, " ").toLowerCase();
}

export function containsPhrase(text: string, phrase: string): boolean {
  const needle = phrase.trim().toLowerCase();
  if (!needle) return false;
  const hay = text.toLowerCase();
  const parts = needle.split(/\s+/).map((p) => p.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"));
  const body = parts.join("\\s+");
  const pattern = /[0-9a-z]/.test(needle)
    ? new RegExp(`(?<![0-9a-z])${body}(?![0-9a-z])`, "i")
    : new RegExp(body, "i");
  return pattern.test(hay);
}

export function fieldCounts(ad: AdCopyInput): Record<string, number> {
  const counts: Record<string, number> = {};
  for (const field of TEXT_FIELDS) {
    const value = ad[field];
    if (value) counts[field] = value.length;
  }
  return counts;
}
