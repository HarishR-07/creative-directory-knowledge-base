import { NextRequest, NextResponse } from "next/server";
import { isSameOrigin } from "../../../../lib/same-origin";

const COOKIE_NAME = "creative_directory_admin";
const API_ORIGIN = process.env.BACKEND_API_URL ?? "http://127.0.0.1:8000";
const MAX_BODY_BYTES = 2_000_000;
type RouteContext = { params: Promise<{ path: string[] }> };

async function proxy(request: NextRequest, context: RouteContext) {
  const token = request.cookies.get(COOKIE_NAME)?.value;
  if (!token) return NextResponse.json({ detail: "Sign in required" }, { status: 401 });

  const { path } = await context.params;
  if (!path.length || path.some((part) => !/^[a-zA-Z0-9._-]+$/.test(part) || part === "..")) {
    return NextResponse.json({ detail: "Invalid API path" }, { status: 400 });
  }
  const method = request.method;
  if (!["GET", "POST", "PUT", "PATCH"].includes(method)) {
    return NextResponse.json({ detail: "Method not allowed" }, { status: 405 });
  }
  if (method !== "GET" && !isSameOrigin(request)) {
    return NextResponse.json({ detail: "Cross-origin request rejected" }, { status: 403 });
  }

  const headers = new Headers({ Authorization: `Bearer ${token}` });
  const contentType = request.headers.get("content-type");
  if (contentType) headers.set("Content-Type", contentType);
  const idempotencyKey = request.headers.get("idempotency-key");
  if (idempotencyKey) headers.set("Idempotency-Key", idempotencyKey);

  let body: Uint8Array<ArrayBuffer> | undefined;
  if (method !== "GET") {
    const declaredLength = Number(request.headers.get("content-length") ?? 0);
    if (declaredLength > MAX_BODY_BYTES) {
      return NextResponse.json({ detail: "Request body exceeds the 2 MB limit" }, { status: 413 });
    }
    const reader = request.body?.getReader();
    if (reader) {
      const chunks: Uint8Array[] = [];
      let total = 0;
      while (true) {
        const part = await reader.read();
        if (part.done) break;
        total += part.value.byteLength;
        if (total > MAX_BODY_BYTES) {
          await reader.cancel();
          return NextResponse.json({ detail: "Request body exceeds the 2 MB limit" }, { status: 413 });
        }
        chunks.push(part.value);
      }
      body = new Uint8Array(total);
      let offset = 0;
      for (const chunk of chunks) {
        body.set(chunk, offset);
        offset += chunk.byteLength;
      }
    }
  }

  try {
    const target = new URL(`/api/v1/${path.map(encodeURIComponent).join("/")}`, API_ORIGIN);
    target.search = request.nextUrl.search;
    const upstream = await fetch(target, {
      method,
      headers,
      body,
      cache: "no-store",
      signal: AbortSignal.timeout(30_000),
    });
    const outputHeaders = new Headers({ "Cache-Control": "no-store" });
    for (const key of ["content-type", "content-disposition"]) {
      const value = upstream.headers.get(key);
      if (value) outputHeaders.set(key, value);
    }
    const result = new NextResponse(upstream.body, { status: upstream.status, headers: outputHeaders });
    if (upstream.status === 401) {
      result.cookies.set(COOKIE_NAME, "", {
        httpOnly: true,
        secure: process.env.NODE_ENV === "production",
        sameSite: "strict",
        path: "/api",
        maxAge: 0,
      });
    }
    return result;
  } catch {
    return NextResponse.json({ detail: "Backend request failed" }, { status: 502 });
  }
}

export const GET = proxy;
export const POST = proxy;
export const PUT = proxy;
export const PATCH = proxy;
