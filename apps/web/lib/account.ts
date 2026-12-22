import type { components } from "../../../packages/contracts/api";
import { session } from "./student";
type S = components["schemas"];
export type AccountState = S["State"];
export type Signal = S["Signal"];
export type Report = S["Report"];
export type Query = S["Query"];
type Results = {
  event: null;
  analytics: Report;
  me: S["Account"];
  login: { verified: boolean };
  register: { verified: boolean };
  demo: { verified: boolean };
  save: AccountState;
  quote: S["Quote"];
  checkout: S["Confirmation"];
  feedback: AccountState;
  logout: null;
};
export function student(state: AccountState) {
  return session.parse({
    ...state.profile,
    orders: state.orders.map((o) => ({ ...o, dishes: o.dishes ?? undefined })),
  });
}
export class AccountError extends Error {
  constructor(public status: number) {
    super("Account request failed");
  }
}
export async function account<T extends keyof Results>(
  action: T,
  body: object = {},
  binding?: string,
  key?: string,
): Promise<Results[T]> {
  const read = action === "me";
  const response = await fetch("/api/account?action=" + action, {
    method: read ? "GET" : "POST",
    headers: {
      "Content-Type": "application/json",
      "X-WTE": "1",
      ...(binding ? { "X-Session": binding } : {}),
      ...(key ? { "Idempotency-Key": key } : {}),
    },
    cache: "no-store",
    keepalive: action === "save" || action === "event",
    body: read ? undefined : JSON.stringify(body),
    signal: AbortSignal.timeout(17000),
  });
  if (!response.ok) throw new AccountError(response.status);
  return response.json();
}
export let switching = false;
export function changed(path = "/") {
  switching = true;
  const channel = new BroadcastChannel("wte-auth");
  channel.postMessage("changed");
  channel.close();
  location.replace(path);
}
