import { NextResponse } from "next/server";
import { checkAdCopy } from "@/lib/checker";

export async function POST(request: Request) {
  let body: unknown;
  try {
    body = await request.json();
  } catch {
    return NextResponse.json(
      { error: "Invalid JSON body" },
      { status: 400 },
    );
  }

  if (!body || typeof body !== "object" || Array.isArray(body)) {
    return NextResponse.json(
      { error: "Body must be a JSON object" },
      { status: 400 },
    );
  }

  const payload = body as Record<string, unknown>;
  const result = checkAdCopy({
    platform: String(payload.platform ?? ""),
    primary_text:
      payload.primary_text == null ? null : String(payload.primary_text),
    headline: payload.headline == null ? null : String(payload.headline),
    description:
      payload.description == null ? null : String(payload.description),
    cta: payload.cta == null ? null : String(payload.cta),
  });

  return NextResponse.json(result);
}
