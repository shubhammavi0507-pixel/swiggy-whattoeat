"use client";
import { useState, useEffect } from "react";
import { Check, Copy, Users, RefreshCw, Trash2 } from "lucide-react";
import type { components } from "../../../packages/contracts/api";
import { Button } from "@/components/ui/button";
import { Picture, Empty } from "@/components/food";
import { diets, blank, money, stricter, type Diet } from "@/lib/student";
import { useStudent } from "./provider";

type S = components["schemas"];
type Room = S["GroupView"];
type Need = S["Requirements"];
type Plan = S["Proposal"];
type Portion = S["Portion"];
type Action = "create" | "join" | "save" | "solve" | "read" | "preview";

async function send<T>(
  action: Action,
  body?: unknown,
  id?: string,
): Promise<T> {
  const response = await fetch(
    "/api/groups?action=" +
      action +
      (id ? "&id=" + encodeURIComponent(id) : ""),
    {
      method: action === "read" ? "GET" : "POST",
      headers: { "Content-Type": "application/json", "X-WTE-Group": "1" },
      body: JSON.stringify(body),
      cache: "no-store",
    },
  );
  if (!response.ok)
    throw Error(
      response.status === 404
        ? "Check your campus and invite code. This group may have expired."
        : response.status === 409
          ? "The group changed, is full or is waiting for confirmations. Refresh and try again."
          : response.status === 422
            ? "Check your budget and requirements."
            : "Couldn’t reach the group. Please retry.",
    );
  return response.json();
}
function problem(e: unknown) {
  return e instanceof Error ? e.message : "Try again.";
}
const tastes = [
  "spicy",
  "mild",
  "sweet",
  "tangy",
  "savoury",
  "creamy",
  "smoky",
] as const;
function Fields({
  value,
  edit,
  diet = "any",
  full = false,
}: {
  value: Need;
  edit: (p: Need) => void;
  diet?: Diet;
  full?: boolean;
}) {
  const selected = value.soft?.tastes ?? [];
  return (
    <div className="grid sm:grid-cols-3 gap-3">
      <label>
        Budget (₹)
        <input
          className="field"
          type="number"
          step=".01"
          min={0}
          max={100000}
          required
          value={Number.isFinite(value.budget) ? value.budget / 100 : ""}
          onChange={(e) =>
            edit({ ...value, budget: Math.round(e.target.valueAsNumber * 100) })
          }
        />
      </label>
      <label>
        Diet
        <select
          className="field"
          value={value.diet}
          onChange={(e) => edit({ ...value, diet: e.target.value as Diet })}
        >
          {(Object.keys(diets) as Diet[])
            .filter((k) => stricter(diet, k) === k)
            .map((k) => (
              <option key={k} value={k}>
                {diets[k]}
              </option>
            ))}
        </select>
      </label>
      <label>
        Hunger
        <select
          className="field"
          value={value.hunger}
          onChange={(e) =>
            edit({ ...value, hunger: e.target.value as Need["hunger"] })
          }
        >
          <option value="">Any portion</option>
          <option value="low">Light</option>
          <option value="medium">Regular</option>
          <option value="high">Filling</option>
        </select>
      </label>
      <fieldset className="sm:col-span-3 flex gap-2 flex-wrap min-w-0">
        <legend className="mb-2">Taste preferences</legend>
        {tastes.map((t) => (
          <button
            type="button"
            className="chip capitalize"
            key={t}
            aria-pressed={selected.includes(t)}
            onClick={() =>
              edit({
                ...value,
                soft: {
                  tastes: selected.includes(t)
                    ? selected.filter((x) => x !== t)
                    : [...selected, t],
                },
              })
            }
          >
            {t}
          </button>
        ))}
      </fieldset>
      {full && (
        <>
          <label>
            Required dish
            <input
              className="field"
              placeholder="Optional"
              maxLength={80}
              value={value.term}
              onChange={(e) => edit({ ...value, term: e.target.value })}
            />
          </label>
          <label>
            Max minutes
            <input
              className="field"
              placeholder="Optional"
              type="number"
              min={1}
              max={180}
              value={value.minutes ?? ""}
              onChange={(e) =>
                edit({
                  ...value,
                  minutes: e.target.value ? Number(e.target.value) : null,
                })
              }
            />
          </label>
          <label>
            Allergens
            <input
              className="field"
              maxLength={60}
              placeholder="e.g. peanuts"
              value={value.allergens?.join(",") ?? ""}
              onChange={(e) =>
                edit({ ...value, allergens: e.target.value.split(",") })
              }
            />
          </label>
          <p className="muted sm:col-span-3">
            Separate allergens with commas. Demo kitchens have no verified
            allergy data, so a declared allergy blocks a proposal.
          </p>
        </>
      )}
    </div>
  );
}
function Share({ item }: { item: Portion }) {
  return (
    <details className="mt-1 text-sm">
      <summary className="cursor-pointer py-2 font-bold text-orange-900">
        Share {money(item.total)} · {item.score}/100 match
      </summary>
      {Object.entries({
        Food: item.food,
        Packaging: item.packaging,
        Delivery: item.delivery,
        Platform: item.platform,
        Tax: item.tax,
        Coupon: -item.discount,
      }).map(([label, n]) => (
        <p className="between" key={label}>
          {label}
          <span>{money(n)}</span>
        </p>
      ))}
    </details>
  );
}
function Outcome({
  room,
  plan,
  names,
}: {
  room?: Room;
  plan?: Plan;
  names: string[];
}) {
  const result = room?.result ?? plan;
  if (!result)
    return (
      <Empty>
        No single restaurant fits everyone’s requirements and final budgets.
        Review dish requests or spending limits together. Dietary and allergy
        rules stay in place.
      </Empty>
    );
  const total = "quote" in result ? result.quote.total_paise : result.total;
  const delivery =
    "quote" in result ? result.quote.delivery_paise : result.delivery;
  return (
    <section className="panel stack" aria-live="polite">
      <div className="between flex-wrap gap-3">
        <div>
          <p className="demo">Group proposal · {result.eta_minutes} min</p>
          <h2>{result.restaurant}</h2>
        </div>
        <div className="rounded-2xl bg-green-50 p-3 text-green-900 font-semibold">
          {result.savings >= 0 ? "Estimated savings " : "Extra cost "}
          {money(Math.abs(result.savings))}
        </div>
      </div>
      <p>
        Lowest match {result.lowest}/100 · Average{" "}
        {Math.round(result.combined / names.length)}/100
      </p>
      <div className="grid sm:grid-cols-2 gap-3">
        {names.map((name, i) => {
          const portion =
            plan?.meals[i] ??
            (room?.position === i ? room.result?.own : undefined);
          const dish = portion?.dish ?? room?.members[i].dish;
          return (
            <div className="rounded-2xl bg-orange-50/70 p-3 min-w-0" key={i}>
              <div className="flex gap-3 items-center">
                <div className="rounded-xl overflow-hidden w-20 h-16 shrink-0">
                  <Picture name={dish ?? ""} />
                </div>
                <div className="min-w-0 break-words">
                  <p className="muted">
                    {name}
                    {i === room?.position ? " · You" : ""}
                  </p>
                  <strong>{dish}</strong>
                </div>
              </div>
              {portion && <Share item={portion} />}
            </div>
          );
        })}
      </div>
      <div className="between font-bold">
        <span>Group total</span>
        <span>{money(total)}</span>
      </div>
      <p className="muted">
        Separate orders for these meals would cost {money(result.separate)}. The{" "}
        {money(delivery)} delivery fee, platform fee and coupon are split
        equally. Spare paise go in joining order. Each person pays for their
        dish, packaging and tax.
      </p>
      <p className="demo">Simulation only · No order placed</p>
    </section>
  );
}

const profiles: [string, number, Diet, (typeof tastes)[number]][] = [
  ["Aarav", 110, "vegetarian", "spicy"],
  ["Meera", 100, "vegan", "mild"],
  ["Kabir", 150, "non-vegetarian", "savoury"],
  ["Nisha", 130, "any", "tangy"],
];
function Demo() {
  const { data } = useStudent();
  const [members, set] = useState(() =>
    profiles.map(([name, amount, diet, taste]) => ({
      name,
      need: {
        ...blank,
        budget: amount * 100,
        diet,
        soft: { tastes: [taste] },
      } as Need,
    })),
  );
  const [plan, show] = useState<Plan | null>();
  const [error, fail] = useState("");
  const [busy, wait] = useState(false);
  return (
    <section className="stack">
      <form
        className="panel stack"
        onSubmit={async (e) => {
          e.preventDefault();
          wait(true);
          fail("");
          try {
            show(
              await send<Plan | null>("preview", {
                campus_id: data.campus.id,
                people: members.map((m) => m.need),
              }),
            );
          } catch (e) {
            fail(problem(e));
          } finally {
            wait(false);
          }
        }}
      >
        <div>
          <p className="demo">Demo data · Shared screen</p>
          <h2>Try a group of four</h2>
          <p className="muted">
            Edit these fictional profiles. All demo shares are visible here.
          </p>
        </div>
        <fieldset disabled={busy} className="stack min-w-0">
          {members.map(({ name, need }, i) => (
            <div className="border-t border-stone-200 pt-3 space-y-2" key={i}>
              <div className="between">
                <strong>{name}</strong>
                {members.length > 2 && (
                  <button
                    className="p-3"
                    type="button"
                    aria-label={"Remove " + name}
                    onClick={() => {
                      show(undefined);
                      set(members.filter((_, j) => j !== i));
                    }}
                  >
                    <Trash2 size={17} />
                  </button>
                )}
              </div>
              <Fields
                value={need}
                edit={(next) => {
                  show(undefined);
                  set(
                    members.map((m, j) => (i === j ? { name, need: next } : m)),
                  );
                }}
              />
            </div>
          ))}
          <div className="between flex-wrap gap-3">
            {members.length < 6 && (
              <Button
                variant="outline"
                type="button"
                onClick={() => {
                  show(undefined);
                  set([
                    ...members,
                    {
                      name: "Friend " + (members.length + 1),
                      need: { ...blank, budget: 15000 },
                    },
                  ]);
                }}
              >
                Add friend
              </Button>
            )}
            <Button>{busy ? "Comparing meals…" : "Find group pick"}</Button>
          </div>
        </fieldset>
        {error && <p role="alert">{error}</p>}
      </form>
      {plan !== undefined && (
        <Outcome plan={plan ?? undefined} names={members.map((m) => m.name)} />
      )}
    </section>
  );
}

function Personal({
  room,
  save,
  busy,
}: {
  room: Room;
  save: (need: Need) => void;
  busy: boolean;
}) {
  const { profile } = useStudent();
  const [need, edit] = useState<Need>(
    () => room.preferences ?? { ...blank, diet: profile.diet, budget: 15000 },
  );
  const diet = stricter(profile.diet, need.diet);
  return (
    <form
      className="panel stack"
      onSubmit={(e) => {
        e.preventDefault();
        if (diet)
          save({
            ...need,
            diet,
            allergens: need.allergens?.map((a) => a.trim()).filter(Boolean),
          });
      }}
    >
      <div>
        <h2>Your requirements</h2>
        <p className="muted">
          Only you can see your inputs and share. Everyone sees the chosen meals
          and group total.
        </p>
      </div>
      <fieldset disabled={busy} className="min-w-0">
        <Fields
          value={{ ...need, diet: diet ?? profile.diet }}
          edit={edit}
          diet={profile.diet}
          full
        />
      </fieldset>
      <Button disabled={busy}>
        {room.preferences ? "Update requirements" : "Confirm requirements"}
      </Button>
    </form>
  );
}

export function Group() {
  const { data } = useStudent();
  return <Session key={data.campus.id} />;
}
function Session() {
  const { data, profile } = useStudent();
  const key = "wte-group-" + data.campus.id;
  const [room, set] = useState<Room>();
  const [code, invite] = useState("");
  const [name, rename] = useState(profile.name);
  const [joining, enter] = useState("");
  const [error, fail] = useState("");
  const [busy, wait] = useState(true);
  const [copied, copy] = useState(false);
  const id = room?.id;
  const expires = room?.expires_at;
  const quoteExpires = room?.result?.expires_at;
  useEffect(() => {
    if (!expires) return;
    const end = setTimeout(
      () => {
        set(undefined);
        invite("");
        copy(false);
        fail("This group expired. Create a new group or join another one.");
        localStorage.removeItem(key);
      },
      Math.max(0, Date.parse(expires) - Date.now()),
    );
    const quoteEnd = quoteExpires
      ? setTimeout(
          () => {
            set((old) =>
              old?.result?.expires_at === quoteExpires
                ? { ...old, result: null }
                : old,
            );
          },
          Math.max(0, Date.parse(quoteExpires) - Date.now()),
        )
      : undefined;
    return () => {
      clearTimeout(end);
      clearTimeout(quoteEnd);
    };
  }, [key, expires, quoteExpires]);
  useEffect(() => {
    let active = true;
    async function restore() {
      try {
        const saved = localStorage.getItem(key);
        if (saved) {
          const current = await send<Room>("read", undefined, saved);
          if (active) set(current);
        }
      } catch (e) {
        if (active) fail(problem(e));
      } finally {
        if (active) wait(false);
      }
    }
    void restore();
    return () => {
      active = false;
    };
  }, [key]);
  useEffect(() => {
    if (!id || busy) return;
    let active = true;
    const timer = setInterval(async () => {
      try {
        const current = await send<Room>("read", undefined, id);
        if (active)
          set((old) =>
            old && current.revision >= old.revision ? current : old,
          );
      } catch (e) {
        if (active) fail(problem(e));
      }
    }, 5000);
    return () => {
      active = false;
      clearInterval(timer);
    };
  }, [id, busy]);

  async function run(action: Action, body?: unknown) {
    wait(true);
    fail("");
    try {
      const current = await send<Room>(action, body, id);
      set(current);
      if (current.code) invite(current.code);
      localStorage.setItem(key, current.id);
    } catch (e) {
      fail(problem(e));
    } finally {
      wait(false);
    }
  }
  const ready = room?.members.filter((m) => m.ready).length ?? 0;
  const start = { campus_id: data.campus.id, name: name.trim() };
  return (
    <div className="stack max-w-4xl mx-auto">
      {error && (
        <p role="alert" className="panel text-red-800">
          {error}
        </p>
      )}
      {busy && <p role="status">Updating group…</p>}
      {!room ? (
        <>
          <section className="panel stack">
            <div>
              <p className="demo">{data.campus.name} · 2–6 students</p>
              <h2>One restaurant, a meal for everyone</h2>
              <p className="muted">
                Share a 30-minute invite with friends on your campus. Use a
                separate browser or device for each person.
              </p>
            </div>
            <label>
              Your display name
              <input
                className="field"
                maxLength={32}
                value={name}
                onChange={(e) => rename(e.target.value)}
              />
            </label>
            <div className="flex flex-wrap items-end gap-3">
              <Button
                disabled={busy || !name.trim()}
                onClick={() => run("create", start)}
              >
                <Users size={18} /> Create group
              </Button>
              <form
                className="flex gap-2 flex-wrap items-end flex-1 min-w-0 basis-72"
                onSubmit={(e) => {
                  e.preventDefault();
                  void run("join", { ...start, code: joining });
                }}
              >
                <label className="flex-1 min-w-40">
                  Invitation code
                  <input
                    className="field uppercase"
                    required
                    maxLength={12}
                    pattern="[A-Za-z2-9]{12}"
                    value={joining}
                    onChange={(e) => enter(e.target.value.trim().toUpperCase())}
                  />
                </label>
                <Button variant="outline" disabled={busy || !name.trim()}>
                  Join group
                </Button>
              </form>
            </div>
          </section>
          <Demo />
        </>
      ) : (
        <>
          <section className="panel stack">
            <div className="between flex-wrap gap-3">
              <h2>
                {ready} of {room.members.length} ready
              </h2>
              <Button
                variant="outline"
                disabled={busy}
                onClick={() => run("read")}
              >
                <RefreshCw size={16} />
                Refresh
              </Button>
            </div>
            <p className="muted">
              Session ends at{" "}
              {new Date(room.expires_at).toLocaleTimeString("en-IN", {
                hour: "2-digit",
                minute: "2-digit",
                timeZone: "Asia/Kolkata",
              })}{" "}
              IST. Updates every 5 seconds.
            </p>
            {code && (
              <div className="flex flex-wrap items-center gap-3 bg-orange-50 p-4 rounded-2xl">
                <div>
                  <p className="muted">
                    Save the invitation code before refreshing this page
                  </p>
                  <code className="text-xl font-bold tracking-widest">
                    {code}
                  </code>
                </div>
                <Button
                  variant="outline"
                  onClick={async () => {
                    try {
                      await navigator.clipboard.writeText(code);
                      copy(true);
                    } catch {
                      fail("Select the invitation code and copy it manually.");
                    }
                  }}
                >
                  {copied ? <Check size={16} /> : <Copy size={16} />}
                  {copied ? "Copied" : "Copy code"}
                </Button>
              </div>
            )}
            <ul className="grid sm:grid-cols-2 gap-2">
              {room.members.map((m, i) => (
                <li
                  key={i}
                  className="between gap-2 border-b border-stone-200 py-2"
                >
                  <span className="break-all">
                    {m.name}
                    {i === 0 ? " · Host" : ""}
                    {i === room.position ? " · You" : ""}
                  </span>
                  <strong className={m.ready ? "text-green-800" : "muted"}>
                    {m.ready ? "Ready" : "Waiting"}
                  </strong>
                </li>
              ))}
            </ul>
            {room.position === 0 ? (
              <Button
                disabled={busy || ready < 2 || ready !== room.members.length}
                onClick={() => run("solve", { revision: room.revision })}
              >
                Find group pick
              </Button>
            ) : (
              <p className="muted">
                The host can compare meals once everyone confirms.
              </p>
            )}
          </section>
          {(room.result || room.conflict) && (
            <Outcome room={room} names={room.members.map((m) => m.name)} />
          )}
          <Personal
            key={JSON.stringify(room.preferences)}
            room={room}
            busy={busy}
            save={(preferences) =>
              run("save", { preferences, revision: room.revision })
            }
          />
          <button
            className="action"
            disabled={busy}
            onClick={() => {
              localStorage.removeItem(key);
              set(undefined);
              invite("");
              copy(false);
              fail("");
              enter("");
            }}
          >
            Close on this device
          </button>
        </>
      )}
    </div>
  );
}
