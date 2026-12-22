"use client";
import { useState } from "react";
import Link from "next/link";
import { useStudent } from "./provider";
import { Button } from "@/components/ui/button";
import { diets, type Session } from "@/lib/student";
import { recall, resetLearning, feedbackFor } from "@/lib/memory";
import { Discover } from "./discovery";

export function Memory() {
  const { profile, update, data, now, message } = useStudent();
  const { memory, learned, recent } = recall(profile, now);
  const prefs = profile.memory;
  const [ingredient, set] = useState("");
  const cuisines = [
    ...new Set([
      ...data.foods.map((f) => f.dish.cuisine),
      ...Object.keys(memory.cuisines),
    ]),
  ].sort();
  function save(patch: Partial<Session["memory"]>) {
    update({ memory: { ...prefs, ...patch } });
  }
  function weight(name: string, value?: number) {
    const next = { ...prefs.cuisines };
    if (value === undefined) delete next[name];
    else next[name] = Math.max(0, Math.min(100, value));
    save({ cuisines: next });
  }
  return (
    <div className="stack">
      <section className="panel stack">
        <div className="between gap-3 flex-wrap">
          <h2>Food memory</h2>
          <Link href="/profile" className="action">
            Diet · {diets[profile.diet]} · Edit
          </Link>
        </div>
        <p className="muted">
          Preferences are saved in your account. Meal searches send taste
          scores, dislikes and dish IDs to the API. Your diet always applies.
          Dislikes are soft preferences and cannot verify allergies.
        </p>
        <label className="flex items-center gap-3">
          <input
            className="size-5 accent-orange-600"
            type="checkbox"
            checked={prefs.since !== null}
            onChange={(e) =>
              update(
                resetLearning(profile, e.target.checked ? Date.now() : null),
              )
            }
          />
          Learn from new delivered orders
        </label>
        <p className="muted">
          Uses the last 10 completed demo orders after you opt in. Turning
          learning off clears learned signals. Your spending history stays
          intact.
        </p>
        {prefs.since !== null && (
          <div>
            <h3>Recently delivered</h3>
            <p className="muted">
              {recent.map((d) => d.name).join(" · ") ||
                "No delivered meals since opt-in."}
            </p>
          </div>
        )}
      </section>
      <div className="grid md:grid-cols-2 gap-5">
        <section className="panel stack min-w-0">
          <h2>Favourite cuisines</h2>
          <p className="muted">
            Tap a cuisine to favourite it. Adjust its score from 0 to 100.
            Removing an edit restores its learned or neutral score.
          </p>
          <div className="flex flex-wrap gap-2">
            {cuisines.map((c) => (
              <button
                className="chip"
                key={c}
                aria-pressed={(prefs.cuisines[c] ?? 0) > 50}
                onClick={() =>
                  weight(c, (prefs.cuisines[c] ?? 0) > 50 ? undefined : 100)
                }
              >
                {c}
              </button>
            ))}
          </div>
          {Object.entries(memory.cuisines).map(([c, n]) => (
            <div key={c}>
              <div className="between">
                <label htmlFor={"weight-" + c}>
                  {c} · {n}
                  {prefs.cuisines[c] === undefined ? " learned" : ""}
                </label>
                {prefs.cuisines[c] !== undefined && (
                  <button
                    className="action"
                    aria-label={"Remove " + c}
                    onClick={() => weight(c)}
                  >
                    Remove
                  </button>
                )}
              </div>
              <input
                type="range"
                min={0}
                max={100}
                className="w-full h-9 accent-orange-600"
                id={"weight-" + c}
                value={n}
                onChange={(e) => weight(c, Number(e.target.value))}
              />
              {learned[c] !== undefined && prefs.cuisines[c] !== undefined && (
                <small>Learned score {learned[c]}</small>
              )}
            </div>
          ))}
        </section>
        <section className="panel stack min-w-0">
          <h2>Disliked ingredients</h2>
          <form
            className="flex items-end flex-wrap gap-2"
            onSubmit={(e) => {
              e.preventDefault();
              const name = ingredient.trim().toLowerCase();
              if (!name) return;
              if (prefs.disliked.length >= 20)
                return message("Remove an ingredient first.");
              save({ disliked: [...new Set([...prefs.disliked, name])] });
              set("");
            }}
          >
            <label className="flex-1 min-w-36">
              Ingredient
              <input
                className="field"
                placeholder="e.g. onion"
                required
                maxLength={60}
                value={ingredient}
                onChange={(e) => set(e.target.value)}
              />
            </label>
            <Button>Add dislike</Button>
          </form>
          <p className="muted">
            Matches listed names and personal mess ingredients only.
          </p>
          {prefs.disliked.map((d) => (
            <div className="between gap-2" key={d}>
              <span className="break-all">{d}</span>
              <button
                className="action"
                aria-label={"Remove " + d}
                onClick={() =>
                  save({ disliked: prefs.disliked.filter((x) => x !== d) })
                }
              >
                Remove
              </button>
            </div>
          ))}
          <h2>Recommendation feedback</h2>
          {!Object.keys(prefs.feedback).length && (
            <Link className="action" href="/assistant">
              Rate dishes in the assistant
            </Link>
          )}
          {Object.entries(prefs.feedback).map(([id, f]) => (
            <div className="between gap-3 flex-wrap" key={id}>
              <span>
                {f.name} · {f.vote === 1 ? "Liked" : "Less often"}
              </span>
              <div className="flex gap-3">
                <button
                  className="action"
                  onClick={() =>
                    update({
                      memory: feedbackFor(
                        profile,
                        id,
                        f.name,
                        f.vote === 1 ? -1 : 1,
                      ),
                    })
                  }
                >
                  Reverse
                </button>
                <button
                  className="action"
                  aria-label={"Remove feedback for " + f.name}
                  onClick={() =>
                    update({ memory: feedbackFor(profile, id, f.name, f.vote) })
                  }
                >
                  Remove
                </button>
              </div>
            </div>
          ))}
          <Button
            variant="outline"
            onClick={() => {
              if (
                confirm(
                  "Clear cuisine scores, dislikes, feedback and learned history? Your diet, saved dishes and receipts will stay.",
                )
              ) {
                update(resetLearning(profile, null, true));
                message("Food memory cleared");
              }
            }}
          >
            Clear food memory
          </Button>
        </section>
      </div>
      <h2>Saved dishes</h2>
      <Discover saved />
    </div>
  );
}
