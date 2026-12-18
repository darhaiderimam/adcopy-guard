import { NextResponse } from "next/server";
import { getRulesConfig } from "@/lib/checker";

export async function GET() {
  return NextResponse.json(getRulesConfig());
}
