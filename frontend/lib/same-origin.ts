import type { NextRequest } from "next/server";

export function isSameOrigin(request: NextRequest) {
  const origin = request.headers.get("origin");
  // Next normalizes the IPv4 loopback URL to localhost. Preserve the actual
  // browser origin and keep localhost and 127.0.0.1 distinct.
  const host = request.headers.get("host");
  if (host && /^(?:localhost|127\.0\.0\.1)(?::\d+)?$/.test(host) &&
      request.nextUrl.hostname === "localhost") {
    return origin === `${request.nextUrl.protocol}//${host}`;
  }
  return origin === request.nextUrl.origin;
}
