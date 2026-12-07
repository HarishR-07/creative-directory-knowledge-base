import { NextRequest, NextResponse } from "next/server";

const COOKIE_NAME = "creative_directory_admin";
const API_ORIGIN = process.env.BACKEND_API_URL ?? "http://127.0.0.1:8000";

export async function GET(request: NextRequest) {
  return NextResponse.json(
    { authenticated: Boolean(request.cookies.get(COOKIE_NAME)?.value) },
    { headers: { "Cache-Control": "no-store" } },
  );
}

export async function POST(request: NextRequest) {
  if (request.headers.get("origin") !== request.nextUrl.origin) {
    return NextResponse.json({ detail: "Cross-origin request rejected" }, { status: 403 });
  }
  if (Number(request.headers.get("content-length") ?? 0) > 4096) {
    return NextResponse.json({ detail: "Login request is too large" }, { status: 413 });
  }
  let body: unknown;
  try {
    const bytes = await request.arrayBuffer();
    if (bytes.byteLength > 4096) return NextResponse.json({ detail: "Login request is too large" }, { status: 413 });
    body = JSON.parse(new TextDecoder().decode(bytes));
  } catch {
    return NextResponse.json({ detail: "Invalid JSON login request" }, { status: 400 });
  }
  try {
    const response = await fetch(new URL("/api/v1/auth/token", API_ORIGIN), {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
      cache: "no-store",
      signal: AbortSignal.timeout(10_000),
    });
    const data = await response.json().catch(() => ({ detail: "Login service returned an invalid response" }));
    if (!response.ok || typeof data.access_token !== "string") {
      return NextResponse.json(data, { status: response.status || 502, headers: { "Cache-Control": "no-store" } });
    }
    const result = NextResponse.json({ authenticated: true }, { headers: { "Cache-Control": "no-store" } });
    result.cookies.set(COOKIE_NAME, data.access_token, {
      httpOnly: true,
      secure: process.env.NODE_ENV === "production",
      sameSite: "strict",
      path: "/api",
      maxAge: Math.min(Number(data.expires_in) || 1800, 3600),
    });
    return result;
  } catch {
    return NextResponse.json({ detail: "Cannot connect to the backend API" }, { status: 502 });
  }
}

export async function DELETE(request: NextRequest) {
  if (request.headers.get("origin") !== request.nextUrl.origin) {
    return NextResponse.json({ detail: "Cross-origin request rejected" }, { status: 403 });
  }
  const response = NextResponse.json({ authenticated: false }, { headers: { "Cache-Control": "no-store" } });
  response.cookies.set(COOKIE_NAME, "", {
    httpOnly: true,
    secure: process.env.NODE_ENV === "production",
    sameSite: "strict",
    path: "/api",
    maxAge: 0,
  });
  return response;
}
