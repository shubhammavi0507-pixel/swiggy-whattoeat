"use client";
import { useState, useEffect } from "react";
import { Sunrise, Sun, Moon, Check } from "lucide-react";
import { useStudent } from "./provider";
import { Campus } from "@/components/navigation";
import { Card, DietMark, Empty } from "@/components/food";
import { Button } from "@/components/ui/button";
import {
  blank,
  compatible,
  diets,
  entrySchema,
  indiaTime,
  money,
  paise,
  recommend,
  type Comparison,
  type Decision,
  type Entry,
  type Pref,
  type WindowMeal,
} from "@/lib/student";
import { recall } from "@/lib/memory";

const days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];
const time = (n: number) =>
  [Math.floor(n / 60), n % 60].map((x) => String(x).padStart(2, "0")).join(":");
function live({ window: w }: WindowMeal, clock: ReturnType<typeof indiaTime>) {
  return (
    clock.weekday === w.weekday &&
    clock.minutes >= w.start_minute &&
    clock.minutes < w.end_minute
  );
}
export function MessNote({
  check,
  decisionId,
}: {
  check: Comparison;
  decisionId?: string;
}) {
  const { data, clock, profile, update, message } = useStudent();
  const slot = data.menu.find((m) => m.window.id === check.window_id);
  const id = clock.week + "-" + check.window_id;
  const available = check.status === "mess" && slot && live(slot, clock);
  return (
    <div
      className={
        "panel stack " + (available ? "bg-green-50! border-green-200!" : "")
      }
      role="status"
    >
      <p className="demo">
        {check.personal ? "Personal menu" : "Campus mess"} ·{" "}
        {check.active ? "Serving window" : "Weekly plan"}
      </p>
      <h3 className="break-words">{check.dish}</h3>
      <p>{check.reason}</p>
      {!check.active && check.status !== "planned" && (
        <p className="muted">Outside serving hours. Availability is unknown.</p>
      )}
      {available && (
        <>
          <p className="text-green-900 font-bold">
            ₹0 extra for mess
            {check.additional_paise != null
              ? " · Ordering the first match adds " +
                money(check.additional_paise)
              : ""}
          </p>
          <Button
            className="self-start"
            aria-pressed={!!profile.choices[id]}
            onClick={() => {
              if (!live(slot, indiaTime(Date.now())))
                return message("This window has ended.");
              const choices = { ...profile.choices };
              if (choices[id]) delete choices[id];
              else choices[id] = check.dish ?? slot.window.meal;
              update({ choices }, decisionId);
              message(
                choices[id] ? "Mess chosen · ₹0 extra" : "Choice removed",
              );
            }}
          >
            {profile.choices[id] ? "Mess chosen · Undo" : "Choose mess"}
          </Button>
        </>
      )}
    </div>
  );
}

function Edit({
  slot,
  save,
  close,
}: {
  slot: WindowMeal;
  save: (entry?: Entry) => void;
  close: () => void;
}) {
  const { profile } = useStudent();
  const w = slot.window;
  const entry = profile.entries[w.id];
  const [error, fail] = useState("");
  return (
    <form
      className="panel stack"
      onSubmit={(e) => {
        e.preventDefault();
        const fields = new FormData(e.currentTarget);
        const text = (name: string) => String(fields.get(name) ?? "").trim();
        const parsed = entrySchema.safeParse({
          window_id: w.id,
          name: text("name"),
          diet: text("diet"),
          included: fields.has("included"),
          checked: fields.has("checked"),
          cuisine: text("cuisine") || null,
          taste: text("taste") || null,
          portion: text("portion") || null,
          ingredients: text("ingredients")
            .split(",")
            .map((v) => v.trim())
            .filter(Boolean),
        });
        if (!parsed.success)
          return fail(
            "Enter a main dish, a diet and at most 15 ingredients of up to 60 characters each.",
          );
        save(parsed.data);
      }}
    >
      <h2>
        {days[w.weekday - 1]} · {w.meal} entry
      </h2>
      <p className="muted">
        This recurring entry replaces this slot for your account only. Enter the
        details you know. Unconfirmed meals cannot be recommended as prepaid.
      </p>
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
        <label>
          Main dish
          <input
            name="name"
            className="field"
            required
            maxLength={60}
            defaultValue={entry?.name}
          />
        </label>
        <label>
          Dish diet
          <select
            className="field"
            name="diet"
            required
            defaultValue={entry?.diet ?? ""}
          >
            <option value="">Choose diet</option>
            {Object.entries(diets)
              .filter(([k]) => k !== "any")
              .map(([k, v]) => (
                <option key={k} value={k}>
                  {v}
                </option>
              ))}
          </select>
        </label>
        <label>
          Ingredients
          <input
            className="field"
            name="ingredients"
            placeholder="Comma separated"
            maxLength={915}
            defaultValue={entry?.ingredients.join(", ")}
          />
        </label>
        <label>
          Cuisine
          <input
            className="field"
            name="cuisine"
            maxLength={60}
            defaultValue={entry?.cuisine ?? ""}
          />
        </label>
        <label>
          Taste
          <select
            name="taste"
            className="field"
            defaultValue={entry?.taste ?? ""}
          >
            <option value="">Unknown</option>
            {entrySchema.shape.taste.unwrap().options.map((t) => (
              <option key={t}>{t}</option>
            ))}
          </select>
        </label>
        <label>
          Portion
          <select
            name="portion"
            className="field"
            defaultValue={entry?.portion ?? ""}
          >
            <option value="">Unknown</option>
            <option value="low">Light</option>
            <option value="medium">Regular</option>
            <option value="high">Filling</option>
          </select>
        </label>
      </div>
      <label>
        <input
          type="checkbox"
          name="included"
          defaultChecked={entry?.included}
        />{" "}
        Included in my prepaid plan
      </label>
      <label>
        <input type="checkbox" name="checked" defaultChecked={entry?.checked} />{" "}
        I checked this menu with the mess
      </label>
      {error && <p role="alert">{error}</p>}
      <div className="flex flex-wrap gap-3">
        <Button>Save menu entry</Button>
        <Button type="button" variant="outline" onClick={close}>
          Cancel
        </Button>
        {entry && (
          <button type="button" className="action" onClick={() => save()}>
            Delete entry
          </button>
        )}
      </div>
    </form>
  );
}

function Compare({
  slot,
  budget,
  mood,
  hunger,
}: {
  slot: WindowMeal;
  budget: number;
  mood: Entry["taste"];
  hunger: Pref["hunger"];
}) {
  const { profile, now, data, clock } = useStudent();
  const [result, set] = useState<Decision>();
  const [failed, fail] = useState(false);
  const [attempt, retry] = useState(0);
  const { memory, ids } = recall(profile, now);
  const active = live(slot, clock);
  const body = JSON.stringify({
    campus_id: data.campus.id,
    window_id: slot.window.id,
    entry: profile.entries[slot.window.id],
    memory,
    recent_ids: ids,
    mode: "auto",
    seed: 0,
    preferences: {
      ...blank,
      budget,
      soft: mood ? { tastes: [mood] } : null,
      hunger,
      diet: profile.diet,
    },
  });
  useEffect(() => {
    let valid = true;
    recommend("compare", JSON.parse(body))
      .then((d) => {
        if (valid) set(d);
      })
      .catch(() => {
        if (valid) fail(true);
      });
    return () => {
      valid = false;
    };
  }, [body, attempt, active]);
  if (failed)
    return (
      <Empty>
        Can’t compare meals.{" "}
        <button
          className="action"
          onClick={() => {
            fail(false);
            retry(attempt + 1);
          }}
        >
          Retry
        </button>
      </Empty>
    );
  if (!result)
    return <p role="status">Comparing prepaid and delivery options…</p>;
  return (
    <>
      {result.mess && <MessNote check={result.mess} />}
      <div>
        <h2>Affordable alternatives</h2>
        <p className="muted">
          Current delivery prices including fees, up to {money(budget)}. A
          prepaid meal adds ₹0 when available.
        </p>
      </div>
      {result.matches?.length ? (
        <div className="foodgrid">
          {result.matches.map((m) => {
            const food = data.foods.find((f) => f.dish.id === m.dish_id);
            return food &&
              m.dish_ids.every((id) =>
                data.foods.some((f) => f.dish.id === id),
              ) ? (
              <Card
                key={m.dish_ids.join()}
                food={{ ...food, quote: m.quote }}
                cap={budget}
                match={m}
              />
            ) : null;
          })}
        </div>
      ) : (
        <Empty>{result.limitation ?? "No affordable delivery matches."}</Empty>
      )}
    </>
  );
}

export function Mess() {
  const { profile, data, clock, message, update } = useStudent();
  const [day, choose] = useState<number>();
  const selected = day ?? clock.weekday;
  const slots = data.menu.filter((m) => m.window.weekday === selected);
  const [focus, select] = useState("");
  const slot =
    slots.find((m) => m.window.id === focus) ??
    slots.find((m) => live(m, clock)) ??
    slots.find(
      (m) =>
        selected === clock.weekday && m.window.start_minute > clock.minutes,
    ) ??
    slots[0];
  const [edit, open] = useState(false);
  const [budget, limit] = useState("150");
  const [mood, want] = useState<Entry["taste"]>(null);
  const [hunger, size] = useState<Pref["hunger"]>("");
  const valid =
    /^\d{1,6}(\.\d{1,2})?$/.test(budget) && paise(budget) <= 10000000;
  return (
    <div className="stack">
      <div className="between flex-wrap">
        <Campus />
        <p className="muted">Weekly schedule · IST · Demo data</p>
      </div>
      <div className="flex flex-wrap gap-2">
        {days.map((name, i) => (
          <button
            className="chip"
            key={name}
            aria-pressed={selected === i + 1}
            onClick={() => {
              choose(i + 1);
              select("");
              open(false);
            }}
          >
            {name}
            {clock.weekday === i + 1 ? " · Today" : ""}
          </button>
        ))}
      </div>
      <div className="grid md:grid-cols-3 gap-4">
        {slots.map((meal) => {
          const w = meal.window;
          const item = profile.entries[w.id];
          const id = clock.week + "-" + w.id;
          const saved = profile.mess.includes(id);
          const main = item ?? meal.items.find((i) => i.id === meal.main_id);
          const eligible =
            main?.included &&
            (!item || item.checked) &&
            compatible(profile.diet, main.diet);
          const Icon = { breakfast: Sunrise, lunch: Sun, dinner: Moon }[w.meal];
          return (
            <section
              key={w.id}
              className={
                "panel stack min-w-0 " +
                (slot === meal ? "border-orange-400!" : "")
              }
            >
              <div className="between">
                <Icon className="text-orange-700" />
                <p className="demo">
                  {live(meal, clock)
                    ? "Serving window"
                    : item
                      ? "Personal entry"
                      : "Campus menu"}
                </p>
              </div>
              <h2 className="capitalize">{w.meal}</h2>
              <p>
                {time(w.start_minute)} – {time(w.end_minute)}
              </p>
              {(item ? [item] : meal.items).map((i, index) => (
                <div
                  className="flex gap-2 items-center break-words min-w-0"
                  key={index}
                >
                  <DietMark diet={i.diet} />
                  <span className="min-w-0">
                    {i.name} · {diets[i.diet]}
                    {!compatible(profile.diet, i.diet) && (
                      <small className="block text-red-800">
                        Outside your diet
                      </small>
                    )}
                  </span>
                </div>
              ))}
              {!item && !meal.items.length && <p>Menu unavailable</p>}
              <div className="mt-auto flex flex-wrap gap-3">
                <button
                  className="action"
                  aria-label={"Compare " + w.meal}
                  onClick={() => {
                    select(w.id);
                    open(false);
                  }}
                >
                  Compare
                </button>
                <button
                  className="action"
                  aria-label={"Edit " + w.meal}
                  onClick={() => {
                    select(w.id);
                    open(true);
                  }}
                >
                  Edit {w.meal}
                </button>
              </div>
              {(eligible || saved) && (
                <Button
                  variant={saved ? "primary" : "outline"}
                  aria-pressed={saved}
                  onClick={() => {
                    update({
                      mess: saved
                        ? profile.mess.filter((k) => k !== id)
                        : [...profile.mess, id],
                    });
                    message(
                      saved
                        ? "Plan removed"
                        : "Reminder saved. No booking made.",
                    );
                  }}
                >
                  {saved ? (
                    <>
                      <Check size={16} />
                      Planned
                    </>
                  ) : (
                    "Plan this meal"
                  )}
                </Button>
              )}
            </section>
          );
        })}
      </div>
      {!slot ? (
        <Empty>Menu unavailable</Empty>
      ) : edit ? (
        <Edit
          key={slot.window.id}
          slot={slot}
          close={() => open(false)}
          save={(entry) => {
            const entries = { ...profile.entries };
            const choices = { ...profile.choices };
            if (entry) entries[slot.window.id] = entry;
            else delete entries[slot.window.id];
            delete choices[clock.week + "-" + slot.window.id];
            update({
              entries,
              choices,
              mess: profile.mess.filter(
                (key) => key !== clock.week + "-" + slot.window.id,
              ),
            });
            open(false);
            message(
              entry ? "Menu saved to your account" : "Campus menu restored",
            );
          }}
        />
      ) : (
        <>
          <div className="panel stack">
            <h2>Compare {slot.window.meal} options</h2>
            <div className="grid sm:grid-cols-3 gap-3">
              <label>
                Delivery cap (₹)
                <input
                  type="number"
                  className="field"
                  min={0}
                  max={100000}
                  step=".01"
                  value={budget}
                  onChange={(e) => limit(e.target.value)}
                />
              </label>
              <label>
                Preferred taste
                <select
                  className="field"
                  value={mood ?? ""}
                  onChange={(e) =>
                    want((e.target.value || null) as Entry["taste"])
                  }
                >
                  <option value="">Any</option>
                  {entrySchema.shape.taste.unwrap().options.map((m) => (
                    <option key={m}>{m}</option>
                  ))}
                </select>
              </label>
              <label>
                Hunger
                <select
                  className="field"
                  value={hunger}
                  onChange={(e) => size(e.target.value as Pref["hunger"])}
                >
                  <option value="">Any portion</option>
                  <option value="low">Light</option>
                  <option value="medium">Regular</option>
                  <option value="high">Filling</option>
                </select>
              </label>
            </div>
          </div>
          {valid ? (
            <Compare
              key={[
                slot.window.id,
                budget,
                mood,
                hunger,
                live(slot, clock),
              ].join()}
              slot={slot}
              budget={paise(budget)}
              mood={mood}
              hunger={hunger}
            />
          ) : (
            <p role="alert">
              Enter a cap from ₹0 to ₹100,000 with at most two decimal places.
            </p>
          )}
        </>
      )}
    </div>
  );
}
