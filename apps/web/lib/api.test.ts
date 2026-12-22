import { afterEach, expect, it, vi } from "vitest";
import { checkHealth } from "./api";
afterEach(() => {
  vi.unstubAllGlobals();
});
it("uses the local proxy and validates the demo response", async () => {
  const body = {
    request_id: crypto.randomUUID(),
    demo_data: true,
    simulated: true,
    data: { status: "ok" },
  };
  const request = vi.fn().mockResolvedValue(Response.json(body));
  vi.stubGlobal("fetch", request);
  expect(await checkHealth()).toEqual(body);
  expect(request).toHaveBeenCalledWith(
    "/api/health",
    expect.objectContaining({ cache: "no-store" }),
  );
});
it.each([200, 503])(
  "rejects an invalid health response (%i)",
  async (status) => {
    vi.stubGlobal(
      "fetch",
      vi
        .fn()
        .mockResolvedValue(Response.json({ detail: "private" }, { status })),
    );
    await expect(checkHealth()).rejects.toThrow();
  },
);
