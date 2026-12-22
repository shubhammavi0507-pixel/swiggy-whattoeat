import { backendHeaders } from "@/lib/backend-headers";
import { NextRequest, NextResponse } from "next/server";
const cookie = "wte_account";
const access = ["demo", "register", "login"];
async function bridge(req: NextRequest) {
  const read = req.method === "GET";
  const action = read ? "me" : (req.nextUrl.searchParams.get("action") ?? "");
  if (
    process.env.NEXT_PUBLIC_GUEST_DEMO === "1" &&
    (action === "login" || action === "register")
  )
    return new Response(null, { status: 403 });
  const origin =
    process.env.WEB_ORIGIN ||
    (process.env.NEXT_PUBLIC_GUEST_DEMO === "1"
      ? "https:"
      : req.nextUrl.protocol) +
      "//" +
      req.headers.get("host");
  if (
    req.headers.get("X-WTE") !== "1" ||
    (!read &&
      (req.headers.get("origin") !== origin ||
        !req.headers.get("content-type")?.startsWith("application/json")))
  )
    return new Response(null, { status: 403 });
  if (
    !read &&
    ![
      ...access,
      "event",
      "analytics",
      "logout",
      "save",
      "quote",
      "checkout",
      "feedback",
    ].includes(action)
  )
    return new Response(null, { status: 404 });
  const token = req.cookies.get(cookie)?.value;
  const headers = backendHeaders();
  if (token && !access.includes(action))
    headers.set("Authorization", "Bearer " + token);
  for (const name of ["X-Session", "Idempotency-Key"]) {
    const value = req.headers.get(name);
    if (value) headers.set(name, value);
  }
  const body = read ? undefined : await req.text();
  if (body && new TextEncoder().encode(body).length > 65536)
    return new Response(null, { status: 413 });
  try {
    const response = await fetch(
      new URL(
        "/v1/account/" + action,
        process.env.API_BASE_URL || "http://127.0.0.1:8000",
      ),
      {
        method: req.method,
        headers,
        body,
        cache: "no-store",
        redirect: "error",
        signal: AbortSignal.timeout(15000),
      },
    );
    const login = access.includes(action);
    if (!response.ok && !(response.status === 401 && action === "logout"))
      return new Response(null, { status: response.status });
    const value = await response.json();
    const result = NextResponse.json(
      login ? { verified: !!value.token } : action === "logout" ? null : value,
      { headers: { "Cache-Control": "private, no-store" } },
    );
    if ((login && value.token) || action === "logout") {
      const options = {
        httpOnly: true,
        sameSite: "strict" as const,
        secure: origin.startsWith("https:"),
        path: "/",
      };
      result.cookies.set(cookie, value?.token ?? "", {
        ...options,
        maxAge: action === "logout" ? 0 : value.lifetime,
      });
      result.cookies.set("wte_group_session", "", {
        ...options,
        maxAge: 0,
        path: "/api/groups",
      });
    }
    return result;
  } catch {
    return new Response(null, { status: 503 });
  }
}
export const GET = bridge;
export const POST = bridge;
