// Only used by Next.js route handlers. Never forward caller-supplied API keys.
export function backendHeaders(authorization?: string) {
  const headers = new Headers({ "Content-Type": "application/json" });
  const key = process.env.WTE_PROXY_SECRET;
  if (key) {
    const url = new URL(process.env.API_BASE_URL ?? "");
    if (
      url.protocol !== "https:" &&
      !["localhost", "127.0.0.1"].includes(url.hostname)
    )
      throw new Error("The hosted API requires HTTPS");
    headers.set("X-WTE-Proxy", key);
  }
  if (authorization) headers.set("Authorization", authorization);
  return headers;
}
