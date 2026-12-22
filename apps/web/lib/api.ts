import { z } from "zod";
import type { components } from "../../../packages/contracts/api";

const health = z.object({
  data: z.object({ status: z.literal("ok") }),
  demo_data: z.literal(true),
  simulated: z.literal(true),
  request_id: z.uuid(),
});

export async function checkHealth(
  url = "/api/health",
): Promise<components["schemas"]["Health"]> {
  const response = await fetch(url, {
    cache: "no-store",
    redirect: "error",
    signal: AbortSignal.timeout(4000),
  });
  if (!response.ok) throw new Error("Service unavailable");
  return health.parse(await response.json());
}
