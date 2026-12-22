"use client";
import { useState, useRef, useEffect } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Minus, Plus, Trash2, CircleCheck } from "lucide-react";
import { Button } from "@/components/ui/button";
import { useStudent } from "./provider";
import { compatible, money, type Quote } from "@/lib/student";
import { Empty, Breakdown, Picture } from "@/components/food";
import { AccountError } from "@/lib/account";
import { History } from "./student";

export function Cart({ checkout = false }: { checkout?: boolean }) {
  const { profile } = useStudent();
  return !profile.cart.length ? (
    <Empty>
      Your cart is empty.{" "}
      <Link href="/discover" className="action">
        Discover food
      </Link>
    </Empty>
  ) : (
    <Basket
      key={JSON.stringify([profile.cart, profile.coupon])}
      checkout={checkout}
    />
  );
}
function Basket({ checkout }: { checkout: boolean }) {
  const {
    profile,
    data,
    update,
    spent,
    quote: review,
    checkout: submit,
  } = useStudent();
  const [code, enter] = useState(profile.coupon);
  const [hint, warn] = useState("");
  const key = useRef("");
  const [quote, set] = useState<Quote>();
  const [error, fail] = useState("");
  const [attempt, retry] = useState(0);
  const [ack, accept] = useState(false);
  const [pending, wait] = useState(false);
  const busy = useRef(false);
  const router = useRouter();
  useEffect(() => {
    let active = true;
    review(profile.coupon, checkout)
      .then((value) => {
        if (active) set(value);
      })
      .catch(() => {
        if (active)
          fail(
            "This basket couldn’t be priced. Retry or remove unavailable dishes.",
          );
      });
    return () => {
      active = false;
    };
  }, [review, profile.coupon, attempt, checkout]);
  const entries = profile.cart.map((l) => ({
    ...l,
    food: data.foods.find((f) => f.dish.id === l.id),
  }));
  const valid = entries.every(
    (e) => e.food && compatible(profile.diet, e.food.dish.diet),
  );
  function change(id: string, quantity: number) {
    const cart = profile.cart
      .map((l) => (l.id === id ? { id, quantity } : l))
      .filter((l) => l.quantity > 0);
    update({ cart, cap: cart.length ? profile.cap : null });
  }
  const over = quote && spent + quote.total_paise > profile.target;
  const blocked =
    quote && profile.cap !== null && quote.total_paise > profile.cap;
  async function placeOrder() {
    if (!quote || blocked || !valid || busy.current || (over && !ack)) return;
    busy.current = true;
    wait(true);
    key.current ||= crypto.randomUUID();
    try {
      await submit(quote, ack, key.current);
      router.replace("/receipt");
    } catch (e) {
      if (e instanceof AccountError && [409, 422].includes(e.status)) {
        key.current = "";
        accept(false);
        set(undefined);
        retry((n) => n + 1);
        fail(
          "Cart or price changed. Review the refreshed bill before confirming again. Reload if the cart changed elsewhere.",
        );
      } else
        fail(
          "Confirmation unavailable. Retry with the same order or check order history.",
        );
    } finally {
      busy.current = false;
      wait(false);
    }
  }
  const offers =
    data.restaurants.find(
      (r) => r.restaurant.id === entries[0].food?.dish.restaurant_id,
    )?.coupons ?? [];
  return (
    <div className="grid md:grid-cols-[1.4fr_1fr] items-start gap-6">
      <div className="stack panel">
        <h2>
          {data.restaurants.find(
            (r) => r.restaurant.id === entries[0].food?.dish.restaurant_id,
          )?.restaurant.name ?? "Your items"}
        </h2>
        {entries.map(({ food, id, quantity }) => (
          <div key={id} className="flex items-center gap-2 sm:gap-4">
            <div className="w-14 sm:w-24 rounded-2xl aspect-[1.5] overflow-hidden shrink-0">
              <Picture name={food?.dish.name ?? ""} />
            </div>
            <div className="flex-1 min-w-0 break-words">
              <strong>{food?.dish.name ?? "Unavailable"}</strong>
              <p className="muted">
                {quantity} × {money(food?.dish.price_paise ?? 0)}
              </p>
              {!checkout && (
                <div className="flex items-center gap-1 sm:gap-3 mt-1">
                  <button
                    className="round"
                    aria-label="Decrease quantity"
                    onClick={() => change(id, quantity - 1)}
                  >
                    <Minus size={16} />
                  </button>
                  {quantity}
                  <button
                    className="round"
                    disabled={quantity >= Math.min(20, food?.dish.stock ?? 0)}
                    aria-label="Increase quantity"
                    onClick={() => change(id, quantity + 1)}
                  >
                    <Plus size={16} />
                  </button>
                  <button
                    className="round"
                    aria-label="Remove item"
                    onClick={() => change(id, 0)}
                  >
                    <Trash2 size={16} />
                  </button>
                </div>
              )}
            </div>
          </div>
        ))}
        <Link href={checkout ? "/cart" : "/discover"} className="action">
          {checkout ? "Edit cart" : "Browse more food"}
        </Link>
      </div>
      <div className="panel stack">
        <h2>Bill summary</h2>
        {!checkout && (
          <form
            className="stack"
            onSubmit={async (e) => {
              e.preventDefault();
              wait(true);
              warn("");
              try {
                await review(code);
                update({ coupon: code });
              } catch (e) {
                warn(
                  e instanceof AccountError && e.status === 422
                    ? "This coupon is invalid or the minimum spend hasn’t been met."
                    : "Couldn’t verify coupon. Please retry.",
                );
              } finally {
                wait(false);
              }
            }}
          >
            <label>
              Coupon code
              <input
                className="field"
                value={code}
                maxLength={32}
                pattern="[A-Z0-9_\-]+"
                required
                placeholder="Best offer applied automatically"
                onChange={(e) => enter(e.target.value.trim().toUpperCase())}
              />
            </label>
            <p className="muted">
              {offers
                .map((c) => c.code + " from " + money(c.minimum_paise))
                .join(" · ")}
            </p>
            {hint && <p role="alert">{hint}</p>}
            <div className="flex gap-3 flex-wrap">
              <Button variant="outline" disabled={pending}>
                {pending ? "Checking coupon…" : "Apply coupon"}
              </Button>
              {profile.coupon && (
                <button
                  type="button"
                  className="action"
                  onClick={() => update({ coupon: "" })}
                >
                  Use best offer
                </button>
              )}
            </div>
          </form>
        )}
        {quote?.coupon_id && (
          <p className="text-green-800">
            {offers.find((c) => c.id === quote.coupon_id)?.code} applied · Saved{" "}
            {money(quote.discount_paise)}
          </p>
        )}
        {error && (
          <p role="alert">
            {error}{" "}
            {!quote && (
              <button
                className="action"
                onClick={() => {
                  fail("");
                  retry(attempt + 1);
                }}
              >
                Retry
              </button>
            )}
          </p>
        )}
        {!error && !quote && <p role="status">Calculating your total…</p>}
        {quote && (
          <>
            <Breakdown quote={quote} />
            {profile.cap !== null && (
              <p className="muted">Order limit {money(profile.cap)}</p>
            )}
            {blocked && (
              <p role="alert">
                Over the order limit. Reduce the quantity or change your
                selection.
              </p>
            )}
            {!valid && (
              <p role="alert">Remove unavailable or incompatible items.</p>
            )}
            {!blocked &&
              valid &&
              (checkout ? (
                <>
                  <p className="muted">
                    Simulated delivery to {data.campus.name}. No money will be
                    charged.
                  </p>
                  {over && (
                    <label className="flex items-center gap-3">
                      <input
                        className="size-5 shrink-0"
                        type="checkbox"
                        checked={ack}
                        onChange={(e) => accept(e.target.checked)}
                      />
                      I understand this exceeds my weekly target.
                    </label>
                  )}
                  <Button
                    disabled={pending || (!!over && !ack)}
                    onClick={placeOrder}
                  >
                    {pending ? "Verifying…" : "Place demo order"}
                  </Button>
                </>
              ) : (
                <Button asChild>
                  <Link href="/checkout">Checkout</Link>
                </Button>
              ))}
          </>
        )}
      </div>
    </div>
  );
}
export function Receipt() {
  const { profile, now } = useStudent();
  const order = profile.orders[0];
  if (!order) return <History />;
  const elapsed = (now - order.at) / 60000;
  return (
    <div className="max-w-lg text-center mx-auto stack">
      <CircleCheck size={55} className="mx-auto text-green-700" />
      <h2>Demo order confirmed</h2>
      <p>
        Simulated delivery ·{" "}
        {elapsed >= order.eta
          ? "Delivered"
          : elapsed >= order.eta / 2
            ? "On the way"
            : "Preparing"}{" "}
        · {order.eta} min estimate
      </p>
      <History orders={[order]} />
      <Button asChild>
        <Link href="/budget">Check weekly budget</Link>
      </Button>
    </div>
  );
}
