"use client";
import { useState } from "react";
import { Soup } from "lucide-react";
import { Button } from "@/components/ui/button";
import { account, AccountError, changed } from "@/lib/account";
import { diets } from "@/lib/student";
import { useStudent } from "./provider";

export function Login({ demo }: { demo: boolean }) {
  const [register, toggle] = useState(false);
  const [pending, busy] = useState(false);
  const [error, report] = useState("");
  async function submit(action: "register" | "login" | "demo", body: object) {
    busy(true);
    report("");
    try {
      const result = await account(action, body);
      if (!result.verified) {
        toggle(false);
        report("Check your email to confirm your account, then sign in.");
      } else changed();
    } catch (e) {
      const code = e instanceof AccountError ? e.status : 0;
      report(
        code === 429
          ? "Too many attempts. Try again later."
          : code === 409
            ? "Account unavailable. Try signing in."
            : code === 401 || code === 422
              ? "Check your email and password."
              : "Couldn’t connect. Try again.",
      );
    } finally {
      busy(false);
    }
  }
  if (process.env.NEXT_PUBLIC_GUEST_DEMO === "1") {
    return (
      <main className="wrap py-10 md:py-20">
        <div className="max-w-md mx-auto stack panel">
          <p className="demo">WhatToEat · Campus demo</p>
          <h1>What’s for lunch?</h1>
          <p>
            Try a private guest session with synthetic menus and simulated
            orders. No payment or email needed.
          </p>
          <p className="muted">
            Use fictional details. Your demo data can reset when the server
            restarts.
          </p>
          {error && <p role="alert">{error}</p>}
          <Button disabled={pending} onClick={() => submit("demo", {})}>
            {pending ? "Connecting…" : "Try a private demo"}
          </Button>
        </div>
      </main>
    );
  }
  return (
    <main className="wrap py-10 md:py-20">
      <div className="max-w-md mx-auto stack panel">
        <div className="flex items-center gap-3 font-extrabold text-xl">
          <Soup className="bg-brand p-2 text-white rounded-xl" size={44} />
          WhatToEat
        </div>
        <h1>{register ? "Create your account" : "Welcome to campus"}</h1>
        <p className="muted">
          {demo
            ? "Local demo accounts · Use a test email and a unique demo password."
            : "Sign in with Supabase."}{" "}
          Synthetic menus and simulated orders only.
        </p>
        <form
          className="stack"
          onSubmit={(e) => {
            e.preventDefault();
            const fields = new FormData(e.currentTarget);
            void submit(
              register ? "register" : "login",
              Object.fromEntries(fields),
            );
          }}
        >
          <label>
            Email
            <input
              name="email"
              required
              type="email"
              maxLength={254}
              autoComplete="email"
              className="field"
            />
          </label>
          <label>
            Password
            <input
              name="password"
              placeholder="At least 8 characters"
              required
              minLength={8}
              maxLength={128}
              type="password"
              autoComplete={register ? "new-password" : "current-password"}
              className="field"
            />
          </label>
          {error && <p role="alert">{error}</p>}
          <Button disabled={pending}>
            {pending ? "Connecting…" : register ? "Register" : "Sign in"}
          </Button>
          <button
            className="action min-h-11"
            type="button"
            disabled={pending}
            onClick={() => {
              toggle(!register);
              report("");
            }}
          >
            {register ? "Back to sign in" : "Create account"}
          </button>
        </form>
        {demo && (
          <div className="border-t border-orange-100 pt-5 stack">
            <Button
              variant="outline"
              disabled={pending}
              onClick={() => submit("demo", {})}
            >
              Try a private demo
            </Button>
            <p className="muted">
              A fresh guest account for 24 hours. Signing out ends access to
              this session.
            </p>
          </div>
        )}
      </div>
    </main>
  );
}
export function Onboard() {
  const { profile, data, update, saving } = useStudent();
  return (
    <main className="wrap py-10">
      <form
        className="panel max-w-lg mx-auto stack"
        onSubmit={(e) => {
          e.preventDefault();
          const form = new FormData(e.currentTarget);
          update({
            name: String(form.get("name")).trim(),
            campus: String(form.get("campus")),
            diet: form.get("diet") as typeof profile.diet,
            target: Number(form.get("target")) * 100,
          });
        }}
      >
        <p className="demo">Your campus · Demo data</p>
        <h1>Make it yours</h1>
        <label>
          First name
          <input
            required
            pattern=".*\S.*"
            className="field"
            name="name"
            maxLength={32}
            autoComplete="given-name"
          />
        </label>
        <label>
          Campus
          <select className="field" name="campus" defaultValue={profile.campus}>
            {data.campuses.map((c) => (
              <option key={c.id} value={c.id}>
                {c.name} · {c.city}
              </option>
            ))}
          </select>
        </label>
        <label>
          Dietary preference
          <select className="field" name="diet">
            {Object.entries(diets).map(([k, v]) => (
              <option key={k} value={k}>
                {v}
              </option>
            ))}
          </select>
        </label>
        <label>
          Weekly target (₹)
          <input
            type="number"
            className="field"
            required
            name="target"
            defaultValue={1000}
            min={1}
            max={100000}
          />
        </label>
        <Button disabled={saving > 0}>
          {saving ? "Saving preferences…" : "Start exploring"}
        </Button>
      </form>
    </main>
  );
}
