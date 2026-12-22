"use client";
import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useState,
  useRef,
} from "react";
import { MotionConfig } from "motion/react";
import { Button } from "@/components/ui/button";
import { Navigation } from "@/components/navigation";
import {
  type Quote,
  session,
  compatible,
  indiaTime,
  type Session,
  type Catalogue,
  type Food,
} from "@/lib/student";
import {
  account,
  changed,
  switching,
  student,
  AccountError,
  type AccountState,
  type Signal,
  type Query,
} from "@/lib/account";
import { Login, Onboard } from "./auth";

function useStudentState(saved: AccountState) {
  const [profile, set] = useState(() => student(saved));
  const [onboarding, onboard] = useState(!saved.guest && !saved.version);
  const version = useRef(saved.version);
  const queue = useRef(Promise.resolve());
  const [signingOut, startLogout] = useState(false);
  const [failure, report] = useState("");
  const [saving, mark] = useState(0);
  const binding = saved.binding;
  const [data, load] = useState<Catalogue>();
  const [error, fail] = useState(false);
  const [attempt, retry] = useState(0);
  const [notice, tell] = useState("");
  const [prompt, ask] = useState<{
    text: string;
    prefs: import("@/lib/student").Pref;
    surprise: boolean;
  }>();
  const [now, tick] = useState(() => Date.now());
  const timer = useRef<ReturnType<typeof setTimeout>>(undefined);
  useEffect(() => {
    const id = setInterval(() => tick(Date.now()), 30000);
    return () => clearInterval(id);
  }, []);
  useEffect(() => {
    const abort = new AbortController();
    fetch("/api/catalogue?campus=" + encodeURIComponent(profile.campus), {
      signal: AbortSignal.any([abort.signal, AbortSignal.timeout(15000)]),
    })
      .then(async (res) => {
        if (!res.ok) throw Error();
        const result: Catalogue = await res.json();
        if (!abort.signal.aborted) load(result);
      })
      .catch(() => {
        if (!abort.signal.aborted) fail(true);
      });
    return () => abort.abort();
  }, [profile.campus, attempt]);
  const telemetry = useRef(Promise.resolve());
  const track = useCallback(
    (signal: Signal) => {
      telemetry.current = telemetry.current
        .then(async () => {
          await account("event", signal, binding);
        })
        .catch(() => {
          console.warn("Activity could not be recorded");
        });
    },
    [binding],
  );
  const analytics = useCallback(
    async (query: Query) => {
      await telemetry.current;
      await queue.current;
      return account("analytics", query, binding);
    },
    [binding],
  );
  function update(change: Partial<Session>, decision_id?: string) {
    const next = session.parse({
      ...profile,
      ...change,
      ...(change.cart ? { coupon: "" } : {}),
    });
    set(next);
    mark((n) => n + 1);
    queue.current = queue.current
      .then(async () => {
        if (decision_id) await telemetry.current;
        const value = await account(
          "save",
          {
            version: version.current,
            decision_id,
            profile: { ...next, orders: undefined },
          },
          binding,
        );
        version.current = value.version;
        onboard(false);
      })
      .catch((e) => {
        report(
          e instanceof AccountError && e.status === 401
            ? "Session expired. Sign in again."
            : "Changes couldn’t be saved. The cart or account may have changed.",
        );
        throw e;
      })
      .finally(() => mark((n) => n - 1));
    void queue.current.catch(() => {});
  }
  const quote = useCallback(
    async (coupon: string, checkout = false) => {
      await queue.current;
      return account(
        "quote",
        { version: version.current, coupon, checkout },
        binding,
      );
    },
    [binding],
  );
  async function checkout(quote: Quote, ack: boolean, key: string) {
    await queue.current;
    const { state } = await account(
      "checkout",
      { version: version.current, quote, acknowledge_weekly_overage: ack },
      binding,
      key,
    );
    version.current = state.version;
    set(student(state));
  }
  async function rate(order_id: string, rating: number) {
    await queue.current;
    const state = await account("feedback", { order_id, rating }, binding);
    version.current = state.version;
    set(student(state));
  }
  async function logout() {
    startLogout(true);
    try {
      await account("logout");
      changed("/login");
    } catch {
      startLogout(false);
      message("Couldn’t sign out. Please retry.");
    }
  }
  function message(text: string) {
    clearTimeout(timer.current);
    tell(text);
    timer.current = setTimeout(() => tell(""), 3500);
  }
  function campus(id: string) {
    if (!data?.campuses.some((c) => c.id === id) || id === data.campus.id)
      return;
    if (profile.cart.length && !confirm("Switch campus and clear your cart?"))
      return;
    ask(undefined);
    update({ campus: id, cart: [], cap: null });
    load(undefined);
  }
  function add(
    item: Food,
    cap: number | null = null,
    extras: Food[] = [],
    decisionId?: string,
  ) {
    const dish = item.dish;
    const items = [item, ...extras];
    if (
      items.some(
        (f) =>
          !compatible(profile.diet, f.dish.diet) ||
          f.dish.restaurant_id !== dish.restaurant_id,
      )
    )
      return message("Check your saved diet first.");
    const mixed = profile.cart.some(
      (l) =>
        data?.foods.find((f) => f.dish.id === l.id)?.dish.restaurant_id !==
        dish.restaurant_id,
    );
    if (
      mixed &&
      !confirm("This dish is from another restaurant. Start a new cart?")
    )
      return;
    const lines = mixed ? [] : profile.cart.map((l) => ({ ...l }));
    for (const { dish: d } of items) {
      const existing = lines.find((l) => l.id === d.id);
      if ((existing?.quantity ?? 0) >= Math.min(20, d.stock))
        return message("Maximum quantity reached.");
      if (existing) existing.quantity++;
      else lines.push({ id: d.id, quantity: 1 });
    }
    if (lines.length > 20) return message("Your cart is full.");
    const prev = mixed ? null : profile.cap;
    update(
      {
        cart: lines,
        cap: prev === null ? cap : cap === null ? prev : Math.min(cap, prev),
      },
      decisionId,
    );
    message(items.map((f) => f.dish.name).join(" + ") + " added to cart");
  }
  const clock = indiaTime(now);
  const recent = profile.orders.filter((o) => o.at >= clock.week);
  const spent = recent.reduce((n, o) => n + o.total, 0);
  return {
    prompt,
    ask,
    profile,
    data,
    onboarding,
    failure,
    saving,
    quote,
    checkout,
    rate,
    logout,
    signingOut,
    guest: saved.guest,
    track,
    analytics,
    analystCampuses: saved.analyst_campuses,
    reportingId: saved.reporting_id,
    notice,
    update,
    campus,
    add,
    message,
    clock,
    spent,
    recent,
    now,
    error,
    reload: () => {
      fail(false);
      retry((x) => x + 1);
    },
  };
}
type Student = ReturnType<typeof useStudentState>;
const Context = createContext<(Student & { data: Catalogue }) | null>(null);
export function useStudent() {
  const ctx = useContext(Context);
  if (!ctx) throw Error("Missing student data");
  return ctx;
}
export function Skeleton() {
  return (
    <div role="status" className="wrap py-10 motion-safe:animate-pulse">
      <span className="sr-only">Loading campus menu…</span>
      <div className="h-72 rounded-3xl bg-orange-100" />
      <div className="grid grid-cols-2 md:grid-cols-4 mt-8 gap-5">
        {[1, 2, 3, 4].map((i) => (
          <div key={i} className="h-60 rounded-2xl bg-stone-200" />
        ))}
      </div>
    </div>
  );
}
function Loaded({
  saved,
  children,
}: {
  saved: AccountState;
  children: React.ReactNode;
}) {
  const state = useStudentState(saved);
  if (state.failure)
    return (
      <main className="wrap py-20 stack">
        <p role="alert">{state.failure}</p>
        <Button onClick={() => location.reload()}>Reload account</Button>
      </main>
    );
  if (state.error)
    return (
      <main role="alert" className="wrap py-28 text-center">
        <h1>Campus menu unavailable</h1>
        <p className="my-5">Check your connection and try again.</p>
        <Button onClick={state.reload}>Retry menu</Button>
      </main>
    );
  if (!state.data) return <Skeleton />;
  return (
    <Context.Provider value={{ ...state, data: state.data }}>
      <MotionConfig reducedMotion="user">
        {state.onboarding ? (
          <Onboard />
        ) : (
          <>
            <Navigation />
            {state.saving > 0 && (
              <span role="status" className="sr-only">
                Saving changes
              </span>
            )}
            <main key={state.data.campus.id}>{children}</main>
          </>
        )}
        <div
          aria-live="polite"
          className="fixed z-40 bottom-22 lg:bottom-6 inset-x-0 mx-auto w-fit max-w-[94%] pointer-events-none"
        >
          {state.notice && (
            <p className="rounded-full bg-ink px-5 py-3 text-sm text-white shadow-xl">
              {state.notice}
            </p>
          )}
        </div>
      </MotionConfig>
    </Context.Provider>
  );
}
export function Provider({ children }: { children: React.ReactNode }) {
  const [value, init] = useState<Awaited<ReturnType<typeof account<"me">>>>();
  const [failed, fail] = useState(false);
  useEffect(() => {
    let active = true;
    let expiry: ReturnType<typeof setTimeout> | undefined;
    const channel = new BroadcastChannel("wte-auth");
    channel.onmessage = () => {
      if (!switching) location.reload();
    };
    function restore(e: PageTransitionEvent) {
      if (e.persisted) location.reload();
    }
    window.addEventListener("pageshow", restore);
    account("me")
      .then((v) => {
        if (active) {
          init(v);
          if (v.state)
            expiry = setTimeout(
              () => location.reload(),
              v.remaining_seconds * 1000,
            );
        }
      })
      .catch(async (e) => {
        if (!active) return;
        if (e instanceof AccountError && e.status === 401) {
          try {
            await account("logout");
            location.reload();
            return;
          } catch {}
        }
        fail(true);
      });
    return () => {
      active = false;
      clearTimeout(expiry);
      channel.close();
      window.removeEventListener("pageshow", restore);
    };
  }, []);
  if (failed)
    return (
      <main className="wrap py-16 stack">
        <p role="alert">Account unavailable</p>
        <Button onClick={() => location.reload()}>Retry</Button>
      </main>
    );
  if (!value) return <Skeleton />;
  if (!value.state) return <Login demo={value.demo} />;
  return <Loaded saved={value.state}>{children}</Loaded>;
}
