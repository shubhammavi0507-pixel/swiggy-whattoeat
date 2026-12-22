import { backendHeaders } from "@/lib/backend-headers";
import { z } from "zod";
import type { components } from "../../../../../packages/contracts/api";
type Schema = components["schemas"];

async function upstream<T>(path: string, body?: string): Promise<T> {
  const url = new URL(
    "/v1/" + path,
    process.env.API_BASE_URL || "http://127.0.0.1:8000",
  );
  const response = await fetch(url, {
    method: body ? "POST" : "GET",
    body,
    headers: backendHeaders(),
    redirect: "error",
    cache: "no-store",
    signal: AbortSignal.timeout(path === "intent" ? 18000 : 8000),
  });
  if (!response.ok)
    throw new Error(response.status === 422 ? "invalid" : "unavailable");
  const result = await response.json();
  if (result.demo_data !== true || !result.simulated || !result.data)
    throw new Error("unexpected");
  return result.data;
}
function failure(error: unknown) {
  return Response.json(
    { error: "Cannot load demo data" },
    {
      status: error instanceof Error && error.message === "invalid" ? 422 : 503,
    },
  );
}
export async function GET(request: Request) {
  try {
    const id = new URL(request.url).searchParams.get("campus");
    if (id && !z.uuid().safeParse(id).success)
      return new Response(null, { status: 422 });
    const campuses = await upstream<Schema["Campus"][]>("campuses");
    const campus =
      campuses.find((c) => c.id === id) ??
      campuses.find((c) => c.city === "Bengaluru") ??
      campuses[0];
    if (!campus) throw new Error("no campus");
    const query = "?campus_id=" + campus.id;
    const [foods, restaurants, menu] = await Promise.all([
      upstream<Schema["Page_Listing_"]>("foods" + query + "&limit=100"),
      upstream<Schema["Page_StoreInfo_"]>("restaurants" + query + "&limit=100"),
      upstream<Schema["Meal"][]>("mess/menu" + query),
    ]);
    return Response.json(
      {
        campuses,
        campus,
        foods: foods.items,
        restaurants: restaurants.items,
        menu,
        demo_data: true,
      },
      { headers: { "Cache-Control": "no-store" } },
    );
  } catch (e) {
    return failure(e);
  }
}
const paths = new Map([
  ["intent", "intent"],
  ["matches", "demo/matches"],
  ["quote", "demo/quote"],
  ["recommendations", "recommendations"],
  ["refine", "recommendations/refine"],
  ["optimize", "recommendations/optimize"],
  ["surprise", "recommendations/surprise"],
  ["compare", "recommendations/mess"],
]);
export async function POST(request: Request) {
  const method = new URL(request.url).searchParams.get("action");
  const path = paths.get(method ?? "");
  if (
    !path ||
    !request.headers.get("content-type")?.startsWith("application/json")
  )
    return new Response(null, { status: 422 });
  const body = await request.text();
  if (new TextEncoder().encode(body).length > 32768)
    return new Response(null, { status: 413 });
  if (
    method === "intent" &&
    !z
      .strictObject({ text: z.string().trim().min(1).max(500) })
      .safeParse(await new Response(body).json().catch(() => null)).success
  )
    return new Response(null, { status: 422 });
  try {
    return Response.json({
      demo_data: true,
      data: await upstream(path, body),
    });
  } catch (e) {
    return failure(e);
  }
}
