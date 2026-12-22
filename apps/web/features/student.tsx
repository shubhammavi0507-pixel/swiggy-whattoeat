"use client";
import { useState } from "react";
import Link from "next/link";
import { Wallet } from "lucide-react";
import { useStudent } from "./provider";
import { Button } from "@/components/ui/button";
import { Campus } from "@/components/navigation";
import { Empty, Breakdown } from "@/components/food";
import { diets, money, type Diet } from "@/lib/student";

export function Profile() {
  const {
    profile,
    update,
    message,
    ask,
    logout,
    signingOut,
    guest,
    saving,
    reportingId,
  } = useStudent();
  const [name, set] = useState(profile.name);
  const [diet, choose] = useState<Diet>(profile.diet);
  return (
    <div className="grid md:grid-cols-[1.6fr_1fr] gap-5">
      <form
        className="panel stack"
        onSubmit={(e) => {
          e.preventDefault();
          if (!name.trim()) return message("Enter a name.");
          if (
            diet !== profile.diet &&
            profile.cart.length &&
            !confirm("Changing diet clears your cart. Continue?")
          )
            return;
          update({
            name: name.trim(),
            diet,
            ...(diet !== profile.diet ? { cart: [], cap: null } : {}),
          });
          ask(undefined);
          message("Profile updated");
        }}
      >
        <h2>About you</h2>
        <label>
          First name
          <input
            required
            maxLength={32}
            className="field"
            value={name}
            onChange={(e) => set(e.target.value)}
          />
        </label>
        <label>
          Dietary preference
          <select
            className="field"
            value={diet}
            onChange={(e) => choose(e.target.value as Diet)}
          >
            {Object.entries(diets).map(([k, v]) => (
              <option key={k} value={k}>
                {k === "any" ? "All diets · clear restriction" : v}
              </option>
            ))}
          </select>
        </label>
        <p className="muted">
          Your diet applies across searches and orders. We can’t verify
          allergens.{" "}
          {guest && "Private guest demo · Sign out to register or sign in."}
        </p>
        <Button>Save profile</Button>
      </form>
      <div className="panel stack">
        <h2>My campus</h2>
        <Button
          variant="outline"
          disabled={saving > 0 || signingOut}
          onClick={logout}
        >
          {signingOut ? "Signing out…" : "Sign out"}
        </Button>
        <Campus />
        <Link href="/memory" className="action">
          Food memory and saved dishes ({profile.favorites.length})
        </Link>
        <Link href="/orders" className="action">
          Order history
        </Link>
        <Link href="/budget" className="action">
          Weekly budget
        </Link>
        <Link href="/analytics" className="action">
          Business analytics
        </Link>
        {!guest && (
          <details className="muted">
            <summary className="cursor-pointer">Analyst access ID</summary>
            <p>For campus access, give this ID to the demo administrator.</p>
            <code className="break-all">{reportingId}</code>
          </details>
        )}
      </div>
    </div>
  );
}
export function Budget() {
  const { profile, recent, spent, update, message } = useStudent();
  const [amount, set] = useState(String(profile.target / 100));
  return (
    <div className="grid gap-6 md:grid-cols-2">
      <div className="panel stack">
        <Wallet className="text-orange-700" size={36} />
        <h2>
          {money(Math.abs(profile.target - spent))}{" "}
          {profile.target >= spent ? "left this week" : "over target"}
        </h2>
        <progress
          aria-label="Budget spent"
          max={profile.target}
          value={Math.min(spent, profile.target)}
          className="accent-orange-600 w-full"
        />
        <p>
          {money(spent)} spent of {money(profile.target)}
        </p>
        <form
          className="stack"
          onSubmit={(e) => {
            e.preventDefault();
            update({ target: Number(amount) * 100 });
            message("Weekly target updated");
          }}
        >
          <label>
            Weekly target (₹)
            <input
              className="field"
              type="number"
              min="1"
              max="100000"
              value={amount}
              onChange={(e) => set(e.target.value)}
              required
            />
          </label>
          <Button>Update target</Button>
        </form>
        <p className="muted">
          Resets on Monday at midnight IST. Only simulated orders count.
        </p>
      </div>
      <div className="panel stack">
        <h2>This week</h2>
        <History orders={recent} />
      </div>
    </div>
  );
}
export function History({
  orders,
}: {
  orders?: ReturnType<typeof useStudent>["recent"];
}) {
  const { profile, rate, message } = useStudent();
  const [pending, wait] = useState(false);
  const list = orders ?? profile.orders;
  return (
    <div className="stack">
      {list.map((o) => (
        <div key={o.id} className="panel">
          <div className="between">
            <b>{o.items}</b>
            <strong>{money(o.total)}</strong>
          </div>
          <p className="muted mt-2">
            {o.campus} ·{" "}
            {new Date(o.at).toLocaleString("en-IN", {
              timeZone: "Asia/Kolkata",
            })}{" "}
            IST · Simulated delivery
          </p>
          {o.quote && (
            <details className="my-3">
              <summary className="action cursor-pointer">View bill</summary>
              <Breakdown quote={o.quote} />
            </details>
          )}
          <fieldset disabled={pending}>
            <legend className="text-sm font-bold">
              {o.rating
                ? "Your rating · " + o.rating + "/5"
                : "Rate this order"}
            </legend>
            <div className="flex flex-wrap">
              {[1, 2, 3, 4, 5].map((n) => (
                <button
                  key={n}
                  className="size-11 text-xl aria-pressed:text-orange-700"
                  aria-label={n + " stars"}
                  aria-pressed={o.rating === n}
                  onClick={async () => {
                    wait(true);
                    try {
                      await rate(o.id, n);
                      message("Rating saved");
                    } catch {
                      message("Rating couldn’t be saved. Retry.");
                    } finally {
                      wait(false);
                    }
                  }}
                >
                  {n <= (o.rating ?? 0) ? "★" : "☆"}
                </button>
              ))}
            </div>
          </fieldset>
        </div>
      ))}
      {!list.length && (
        <Empty>
          No simulated orders yet.{" "}
          <Link className="action" href="/discover">
            Explore meals
          </Link>
        </Empty>
      )}
    </div>
  );
}
