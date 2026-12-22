import { checkHealth } from "@/lib/api";
export async function GET() {
  try {
    const url = new URL(
      "/v1/health/live",
      process.env.API_BASE_URL || "http://127.0.0.1:8000",
    );
    return Response.json(await checkHealth(url.href), {
      headers: { "Cache-Control": "no-store" },
    });
  } catch {
    return Response.json(
      {
        request_id: crypto.randomUUID(),
        error: {
          code: "API_UNAVAILABLE",
          message: "Food service unavailable.",
        },
      },
      { status: 503 },
    );
  }
}
