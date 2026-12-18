import { CheckerForm } from "@/components/CheckerForm";

export default function HomePage() {
  return (
    <>
      <section className="hero">
        <h1 className="brand-hero">AdCopy Guard</h1>
        <p className="lede">
          Check Meta, Google, and TikTok ad copy before Ads Manager — character
          limits, CTA allow-lists, banned claims, and spam flags. Rule-based
          PASS / FIX / BLOCK.
        </p>
      </section>
      <CheckerForm />
    </>
  );
}
