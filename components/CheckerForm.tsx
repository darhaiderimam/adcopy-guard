"use client";

import { useMemo, useState, useTransition } from "react";
import type { CheckResult, Platform } from "@/lib/types";
import { getRulesConfig } from "@/lib/checker";

const SAMPLES = {
  pass: {
    platform: "meta" as Platform,
    primary_text:
      "Spring jackets are back. Free shipping on orders over $50 this week.",
    headline: "New spring styles",
    description: "Shop the edit",
    cta: "Shop Now",
  },
  block: {
    platform: "meta" as Platform,
    primary_text:
      "Miracle results guaranteed. Doctors hate this 100% safe cure. Act now. Click here. Limited time.",
    headline: "The secret cure they hide",
    description: "Risk-free offer",
    cta: "Buy Immediately",
  },
};

type FormState = {
  platform: Platform;
  primary_text: string;
  headline: string;
  description: string;
  cta: string;
};

const INITIAL: FormState = {
  platform: "meta",
  primary_text: "",
  headline: "",
  description: "",
  cta: "",
};

export function CheckerForm() {
  const rules = useMemo(() => getRulesConfig(), []);
  const [form, setForm] = useState<FormState>(INITIAL);
  const [result, setResult] = useState<CheckResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [pending, startTransition] = useTransition();

  const limits = rules.limits[form.platform] ?? {};
  const ctas = rules.ctas[form.platform] ?? [];
  const required = new Set(rules.required_fields[form.platform] ?? []);

  function update<K extends keyof FormState>(key: K, value: FormState[K]) {
    setForm((prev) => ({ ...prev, [key]: value }));
  }

  function softHint(field: "primary_text" | "headline" | "description") {
    const spec = limits[field];
    if (!spec) return null;
    const soft = spec.soft ?? spec.hard;
    const hard = spec.hard;
    if (soft == null && hard == null) return null;
    return `soft ${soft ?? "—"} / hard ${hard ?? "—"}`;
  }

  function runCheck() {
    setError(null);
    startTransition(async () => {
      try {
        const res = await fetch("/api/check", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(form),
        });
        const data = (await res.json()) as CheckResult & { error?: string };
        if (!res.ok) {
          setError(data.error ?? "Check failed");
          setResult(null);
          return;
        }
        setResult(data);
      } catch {
        setError("Could not reach the checker API.");
        setResult(null);
      }
    });
  }

  return (
    <div className="panel">
      {error ? <div className="error-banner">{error}</div> : null}

      <div className="form-grid">
        <div className="row">
          <label>
            Platform
            <select
              value={form.platform}
              onChange={(e) => update("platform", e.target.value as Platform)}
            >
              <option value="meta">Meta</option>
              <option value="google">Google</option>
              <option value="tiktok">TikTok</option>
            </select>
          </label>
          <label>
            CTA {required.has("cta") ? "*" : ""}
            <select
              value={form.cta}
              onChange={(e) => update("cta", e.target.value)}
            >
              <option value="">Select CTA</option>
              {ctas.map((cta) => (
                <option key={cta} value={cta}>
                  {cta}
                </option>
              ))}
            </select>
          </label>
        </div>

        <label>
          <span>
            Primary text {required.has("primary_text") ? "*" : ""}
            {softHint("primary_text") ? (
              <span className="hint"> · {softHint("primary_text")}</span>
            ) : null}
          </span>
          <textarea
            value={form.primary_text}
            onChange={(e) => update("primary_text", e.target.value)}
            placeholder="Main ad body"
          />
        </label>

        <div className="row">
          <label>
            <span>
              Headline {required.has("headline") ? "*" : ""}
              {softHint("headline") ? (
                <span className="hint"> · {softHint("headline")}</span>
              ) : null}
            </span>
            <input
              type="text"
              value={form.headline}
              onChange={(e) => update("headline", e.target.value)}
            />
          </label>
          <label>
            <span>
              Description {required.has("description") ? "*" : ""}
              {softHint("description") ? (
                <span className="hint"> · {softHint("description")}</span>
              ) : null}
            </span>
            <input
              type="text"
              value={form.description}
              onChange={(e) => update("description", e.target.value)}
            />
          </label>
        </div>

        <div className="actions">
          <button
            type="button"
            className="btn btn-primary"
            onClick={runCheck}
            disabled={pending}
          >
            {pending ? "Checking…" : "Check copy"}
          </button>
          <button
            type="button"
            className="btn btn-ghost"
            onClick={() => {
              setForm(SAMPLES.pass);
              setResult(null);
              setError(null);
            }}
          >
            Load PASS sample
          </button>
          <button
            type="button"
            className="btn btn-ghost"
            onClick={() => {
              setForm(SAMPLES.block);
              setResult(null);
              setError(null);
            }}
          >
            Load BLOCK sample
          </button>
        </div>
      </div>

      {result ? (
        <div className="result">
          <div className={`result-head ${result.verdict}`}>
            <h2 className={`verdict ${result.verdict}`}>{result.verdict}</h2>
            <p className="summary">
              {result.summary.errors} errors · {result.summary.warnings} warnings
              · {result.platform}
            </p>
          </div>
          {result.findings.length === 0 ? (
            <p className="empty-findings">No findings — copy looks shippable.</p>
          ) : (
            <ul className="findings">
              {result.findings.map((finding, index) => (
                <li key={`${finding.rule}-${index}`}>
                  <span className={`rule sev-${finding.severity}`}>
                    {finding.severity} · {finding.rule}
                    {finding.field ? ` · ${finding.field}` : ""}
                  </span>
                  <span>{finding.message}</span>
                </li>
              ))}
            </ul>
          )}
        </div>
      ) : null}
    </div>
  );
}
