import { randomBytes } from "node:crypto";
import { NextRequest, NextResponse } from "next/server";
import { z } from "zod";

async function proxy(req: NextRequest) {
  const action = req.nextUrl.searchParams.get("action");
  const id = req.nextUrl.searchParams.get("id");
  const target = new Map([
    ["create", ""],
    ["join", "/join"],
    ["preview", "/preview"],
    ["read", "/" + id],
    ["save", "/" + id + "/preferences"],
    ["solve", "/" + id + "/consensus"],
  ]).get(action ?? "");
  if (
    target === undefined ||
    (action === "read") !== (req.method === "GET") ||
    (["save", "solve", "read"].includes(action ?? "") &&
      !z.uuid().safeParse(id).success)
  )
    return new Response(null, { status: 422 });
  const origin = req.headers.get("origin");
  const allowed =
    process.env.WEB_ORIGIN ||
    (process.env.NEXT_PUBLIC_GUEST_DEMO === "1"
      ? "https:"
      : req.nextUrl.protocol) +
      "//" +
      req.headers.get("host");
  if (
    req.headers.get("x-wte-group") !== "1" ||
    (req.method !== "GET" && origin !== allowed)
  )
    return new Response(null, { status: 403 });
  const cookie = "wte_group_session";
  const existing = req.cookies.get(cookie)?.value;
  const token = existing ?? randomBytes(32).toString("hex");
  const body = req.method === "GET" ? undefined : await req.text();
  if (
    body !== undefined &&
    (body.length > 8192 ||
      !req.headers.get("content-type")?.startsWith("application/json"))
  )
    return new Response(null, { status: 422 });
  try {
    const result = await fetch(
      new URL(
        "/v1/groups" + target,
        process.env.API_BASE_URL || "http://127.0.0.1:8000",
      ),
      {
        method: action === "save" ? "PUT" : req.method,
        body,
        redirect: "error",
        cache: "no-store",
        signal: AbortSignal.timeout(12000),
        headers: {
          "Content-Type": "application/json",
          Authorization: "Bearer " + token,
        },
      },
    );
    if (!result.ok) return new Response(null, { status: result.status });
    const response = NextResponse.json((await result.json()).data, {
      headers: { "Cache-Control": "private, no-store" },
    });
    if (action === "create" || action === "join")
      response.cookies.set(cookie, token, {
        httpOnly: true,
        secure: origin?.startsWith("https://"),
        sameSite: "strict",
        path: "/api/groups",
        maxAge: 3600,
      });
    return response;
  } catch {
    return new Response(null, { status: 503 });
  }
}
export const GET = proxy;
export const POST = proxy;
