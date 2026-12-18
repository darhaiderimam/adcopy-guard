import { readFileSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";
import { checkAdCopy } from "@/lib/checker";

const examples = join(__dirname, "..", "examples");

describe("checkAdCopy", () => {
  it("passes clean Meta copy", () => {
    const sample = JSON.parse(
      readFileSync(join(examples, "meta_pass.json"), "utf8"),
    );
    const result = checkAdCopy(sample);
    expect(result.verdict).toBe("PASS");
    expect(result.findings).toHaveLength(0);
  });

  it("blocks banned claims and bad CTA", () => {
    const sample = JSON.parse(
      readFileSync(join(examples, "meta_block.json"), "utf8"),
    );
    const result = checkAdCopy(sample);
    expect(result.verdict).toBe("BLOCK");
    expect(result.summary.errors).toBeGreaterThan(0);
    expect(result.findings.some((f) => f.rule === "cta")).toBe(true);
    expect(result.findings.some((f) => f.rule === "claims")).toBe(true);
  });

  it("rejects unknown platform", () => {
    const result = checkAdCopy({
      platform: "linkedin",
      headline: "Hello",
    });
    expect(result.verdict).toBe("BLOCK");
    expect(result.findings[0]?.rule).toBe("platform");
  });

  it("warns on soft limit overflow", () => {
    const result = checkAdCopy({
      platform: "meta",
      primary_text: "x".repeat(130),
      headline: "Short headline",
      cta: "Shop Now",
    });
    expect(result.verdict).toBe("FIX");
    expect(result.findings.some((f) => f.rule === "limits")).toBe(true);
  });

  it("requires Google description", () => {
    const result = checkAdCopy({
      platform: "google",
      headline: "Buy shoes today",
    });
    expect(result.verdict).toBe("BLOCK");
    expect(
      result.findings.some(
        (f) => f.field === "description" && f.severity === "error",
      ),
    ).toBe(true);
  });
});
